"""The daily backup of the closed trial (notice #184; docs/ops/trial-tunnel.md). Runs in the
"backup" service, whose database role and storage identity can only read.

    python job.py loop      every day at 03:33 UTC; at once if that was missed; hourly after a failure
    python job.py now       one backup now (exit 1 if it failed)
    python job.py status    the last result, as JSON
    python job.py list      the files in the folder, as JSON

A file gets its final name only after it was read back from the folder, opened and compared.
Files are kept 25 days at most, even the last one: people are told that what they delete is gone
within 30 days.
"""
from __future__ import annotations

import base64
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import BinaryIO

import archive
import sealed

MARKER = ".dolab-backup-folder"
NAME = re.compile(r"dolab-backup-\d{4}-\d{2}-\d{2}T\d{6}Z\.dolab")
PARTIAL = re.compile(r"\.dolab-backup-\d{4}-\d{2}-\d{2}T\d{6}Z\.partial")
HOUR, MINUTE = 3, 33  # UTC, away from the other jobs (scheduler.py)
RETRY = timedelta(hours=1)
KEEP_ALL = timedelta(days=7)
# Checked once a day, so a file has to go while it still has a day left of its 25.
KEEP_AT_MOST = timedelta(days=24)
KEPT_DATABASE = re.compile(r"dolab_before_restore_(\d{14})")
KEEP_DATABASE = timedelta(days=7)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def stamp(moment: datetime) -> str:
    return f"{moment:%Y-%m-%dT%H:%M:%SZ}"


def parse(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def say(message: str) -> None:
    print(f"{stamp(utcnow())} {message}", flush=True)


@dataclass(frozen=True)
class Config:
    folder: Path
    folder_id: str
    state: Path
    public: bytes
    salt: bytes


def load_config() -> Config:
    env = os.environ
    return Config(folder=Path("/backups"), folder_id=env["BACKUP_FOLDER_ID"], state=Path("/state"),
                  public=base64.b64decode(env["BACKUP_PUBLIC_KEY"]), salt=base64.b64decode(env["BACKUP_SALT"]))


# ------------------------------------------------------------------ rules

def due(now: datetime, last_success: datetime | None, last_try: datetime | None) -> bool:
    slot = now.replace(hour=HOUR, minute=MINUTE, second=0, microsecond=0)
    if slot > now:
        slot -= timedelta(days=1)
    if last_success is not None and slot <= last_success <= now:
        return False
    # A time ahead of the clock says nothing: the clock was wrong then or is wrong now.
    if last_try is not None and last_try <= now and last_try != last_success:
        return now - last_try >= RETRY
    return True


def to_delete(files: dict[str, datetime], now: datetime) -> list[str]:
    """Everything too old, and in the older weeks all but the first of each week."""
    gone, weeks = [], set()
    for name, made in sorted(files.items(), key=lambda item: item[1]):
        age = now - made
        if age > KEEP_AT_MOST:
            gone.append(name)
        elif age >= KEEP_ALL:
            week = made.isocalendar()[:2]
            if week in weeks:
                gone.append(name)
            weeks.add(week)
    return gone


def expired_databases(names: list[str], now: datetime) -> list[str]:
    found = []
    for name in names:
        match = KEPT_DATABASE.fullmatch(name)
        if match and now - datetime.strptime(match[1], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc) > KEEP_DATABASE:
            found.append(name)
    return found


# ------------------------------------------------------------------ the folder

def check_folder(config: Config) -> None:
    try:
        found = (config.folder / MARKER).read_text(encoding="utf-8").strip()
    except OSError:
        found = ""
    if found != config.folder_id:
        raise archive.BackupError("the backup folder is not there (is the drive connected?)")


def our_files(folder: Path) -> dict[str, datetime]:
    """Our name AND our header; anything else in the folder is none of our business."""
    found = {}
    for path in folder.iterdir():
        if NAME.fullmatch(path.name) and path.is_file():
            try:
                with path.open("rb") as raw:
                    found[path.name] = parse(sealed.read_header(raw)["created"])
            except (OSError, ValueError, sealed.SealedError):
                continue
    return found


def verify(path: Path, file_key: bytes, manifest: dict) -> None:
    with path.open("rb") as raw:
        if archive.read(sealed.Reader(raw, file_key=file_key), None) != manifest:
            raise archive.BackupError("the file in the folder is not what was written")


def tidy(config: Config, now: datetime) -> None:
    for path in config.folder.iterdir():
        if PARTIAL.fullmatch(path.name):
            path.unlink()
    for name in to_delete(our_files(config.folder), now):
        (config.folder / name).unlink()
        say(f"deleted {name} (kept 25 days at most)")


# ------------------------------------------------------------------ one run

def read_status(state: Path) -> dict:
    try:
        return json.loads((state / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"last_success": None, "last_try": None, "error": None}


def write_status(state: Path, status: dict) -> None:
    temporary = state / "status.json.new"
    temporary.write_text(json.dumps(status), encoding="utf-8")
    temporary.replace(state / "status.json")


def _one(config: Config, make: Callable, moment: datetime) -> dict:
    check_folder(config)
    base = f"dolab-backup-{moment:%Y-%m-%dT%H%M%SZ}"
    partial = config.folder / f".{base}.partial"
    try:
        with partial.open("wb") as raw:
            writer = sealed.Writer(raw, config.public, config.salt, stamp(moment))
            manifest = make(writer, config, moment)
            writer.close()
            raw.flush()
            os.fsync(raw.fileno())
        verify(partial, writer.file_key, manifest)
        size = partial.stat().st_size
        partial.replace(config.folder / f"{base}.dolab")
    finally:
        try:
            partial.unlink(missing_ok=True)
        except OSError:
            pass  # the drive was pulled out; the next run removes it
    return {"file": f"{base}.dolab", "size": size, "photos": manifest["counts"]["photos"]}


def run(config: Config, *, make: Callable, now: Callable[[], datetime] = utcnow) -> bool:
    moment = now()
    status = {**read_status(config.state), "last_try": stamp(moment), "error": None}
    try:
        status.update(_one(config, make, moment), last_success=stamp(moment))
        say(f"backup done: {status['file']}, {status['size']} bytes, {status['photos']} photo files")
    except Exception as error:  # noqa: BLE001 - whatever it is, it is reported and tried again
        known = isinstance(error, (archive.BackupError, sealed.SealedError, OSError))
        status["error"] = str(error) if known else f"{type(error).__name__}: {error}"
        say(f"ALERT backup failed: {status['error']}")
    try:
        check_folder(config)
        tidy(config, moment)
    except (archive.BackupError, OSError) as error:
        say(f"ALERT old backups could not be tidied: {error}")
        status["error"] = status["error"] or f"old backups could not be deleted: {error}"
    write_status(config.state, status)
    return status["error"] is None


# ------------------------------------------------------------------ reading the trial

class Bucket:
    """The current objects of one bucket, read-only."""

    def __init__(self, client, bucket: str) -> None:
        self.client, self.bucket = client, bucket

    def names(self) -> list[str]:
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket)
        return sorted(entry["Key"] for page in pages for entry in page.get("Contents", []))

    def open(self, name: str) -> tuple[int, BinaryIO] | None:
        from botocore.exceptions import ClientError

        try:
            found = self.client.get_object(Bucket=self.bucket, Key=name)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in ("NoSuchKey", "404", "NotFound"):
                return None
            raise
        return found["ContentLength"], found["Body"]


def s3():
    import boto3
    from botocore.config import Config as BotoConfig

    return boto3.client("s3", endpoint_url=os.environ["DOLAB_S3_ENDPOINT_URL"], region_name="us-east-1",
                        config=BotoConfig(retries={"max_attempts": 3, "mode": "standard"}, connect_timeout=5,
                                          read_timeout=60, s3={"addressing_style": "path"}))


def make_archive(out: BinaryIO, config: Config, moment: datetime) -> dict:
    import psycopg

    with tempfile.TemporaryDirectory(prefix="dolab-backup-") as folder:
        dump = Path(folder) / "database.dump"
        # The connection comes from PGHOST, PGUSER, PGPASSWORD and PGDATABASE. The restore point is
        # the moment before the dump's snapshot, so no deletion can fall between the two.
        with psycopg.connect("", autocommit=True) as db:
            revision = db.execute("SELECT version_num FROM dolab.alembic_version").fetchone()[0]
            users = db.execute("SELECT count(*) FROM dolab.users").fetchone()[0]
            items = db.execute("SELECT count(*) FROM dolab.items").fetchone()[0]
        result = subprocess.run(["pg_dump", "--format=custom", "--no-password", f"--file={dump}"],
                                capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise archive.BackupError(f"the database could not be copied: {result.stderr.strip()[-300:]}")
        client = s3()
        return archive.create(
            out, dump=dump, env=Path("/trial/.env").read_bytes(),
            photos=Bucket(client, os.environ["DOLAB_S3_BUCKET"]), ledger=Bucket(client, os.environ["DOLAB_LEDGER_BUCKET"]),
            facts={"restore_point": stamp(moment), "revision": revision, "users": users, "items": items})


def drop_kept_databases() -> None:
    """The database a restore replaced is kept 7 days (load.py makes this role its owner)."""
    import psycopg
    from psycopg import sql

    with psycopg.connect("", autocommit=True) as db:
        names = [row[0] for row in db.execute(
            "SELECT datname FROM pg_database WHERE pg_get_userbyid(datdba) = current_user").fetchall()]
        for name in expired_databases(names, utcnow()):
            db.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            say(f"dropped {name} (kept 7 days after the restore)")


def locked_run(config: Config) -> bool:
    with (config.state / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        done = run(config, make=make_archive)
    try:
        drop_kept_databases()
    except Exception as error:  # noqa: BLE001 - tried again with the next backup
        say(f"ALERT an old database could not be dropped: {type(error).__name__}: {error}")
    return done


def loop(config: Config) -> None:
    say(f"backups daily at {HOUR:02}:{MINUTE:02} UTC")
    while True:
        status = read_status(config.state)
        success, tried = (parse(status[k]) if status.get(k) else None for k in ("last_success", "last_try"))
        if due(utcnow(), success, tried):
            locked_run(config)
        time.sleep(60)


def main() -> int:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in ("loop", "now", "status", "list"):
        print(__doc__)
        return 2
    config = load_config()
    if command == "status":
        print(json.dumps(read_status(config.state)))
    elif command == "list":
        check_folder(config)
        print(json.dumps([{"file": name, "created": stamp(made), "size": (config.folder / name).stat().st_size}
                          for name, made in sorted(our_files(config.folder).items())]))
    elif command == "now":
        return 0 if locked_run(config) else 1
    else:
        loop(config)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except archive.BackupError as problem:
        sys.exit(str(problem))
