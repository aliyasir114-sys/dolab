"""The steps of a restore that need the backup's contents or the administrators (notice #184).
staging-local/backup.py runs them in order, each in its own container; not for running by hand.

    key                     a new salt and public key for the passphrase on stdin
    probe                   the folder: read the marker, write, read and delete a test file
    open <file> [--check]   check /in/<file> whole; without --check also write it to /work
    env                     print /work/env
    live                    what the live database holds, and the databases kept by earlier restores
    load                    /work into a new database (dolab_restoring) and into storage
    undelete <since>        bring back photo files deleted since (undo-restore)
    finish <database>       end every session in it, then make it the live one; keep the old one,
                            and print its name, unless it was empty (a new computer)
    cancel                  drop dolab_restoring
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import archive
import job
import sealed

WORK = Path("/work")
RESTORING = "dolab_restoring"
SOURCE = re.compile(r"dolab_restoring|dolab_before_restore_\d{14}")
KEEPER = "dolab_backup"  # may drop the kept database after its 7 days


def passphrase() -> str:
    return sys.stdin.readline().rstrip("\r\n")


def key() -> None:
    salt = os.urandom(16)
    public = sealed.public_key(passphrase(), salt)
    print(json.dumps({"salt": base64.b64encode(salt).decode(), "public": base64.b64encode(public).decode()}))


def probe() -> None:
    folder = Path("/backups")
    marker = (folder / job.MARKER)
    if not marker.is_file() or marker.read_text(encoding="utf-8").strip() != os.environ["BACKUP_FOLDER_ID"]:
        raise archive.BackupError("Docker does not see this folder's contents")
    test, data = folder / ".dolab-backup-test", os.urandom(1024 * 1024)
    try:
        test.write_bytes(data)
        if test.read_bytes() != data:
            raise archive.BackupError("the folder does not give back what is written to it")
    finally:
        test.unlink(missing_ok=True)


def open_file(name: str, check: bool) -> None:
    with (Path("/in") / name).open("rb") as raw:
        reader = sealed.Reader(raw, passphrase=passphrase())
        manifest = archive.read(reader, None if check else WORK)
    print(json.dumps({k: v for k, v in manifest.items() if k != "files"} | {"created": reader.created}))


# ------------------------------------------------------------------ the database

def admin(database: str = "postgres"):
    import psycopg

    return psycopg.connect(dbname=database, autocommit=True)  # PGHOST, PGUSER, PGPASSWORD


def run(*command: str) -> None:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise archive.BackupError(f"{command[0]} failed: {result.stderr.strip()[-600:]}")


def databases(db) -> list[str]:
    return [row[0] for row in db.execute("SELECT datname FROM pg_database ORDER BY datname").fetchall()]


def live_counts() -> dict[str, int]:
    counts = {"users": 0, "items": 0}
    with admin("dolab") as db:
        for table in counts:
            if db.execute("SELECT to_regclass(%s)", (f"dolab.{table}",)).fetchone()[0]:
                counts[table] = db.execute(f"SELECT count(*) FROM dolab.{table}").fetchone()[0]  # noqa: S608
    return counts


def live() -> None:
    with admin() as db:
        kept = [name for name in databases(db) if job.KEPT_DATABASE.fullmatch(name)]
    print(json.dumps({**live_counts(), "kept": kept}))


def drop_restoring() -> None:
    with admin() as db:
        db.execute(f"DROP DATABASE IF EXISTS {RESTORING} WITH (FORCE)")


def load() -> None:
    drop_restoring()  # left by a restore that did not finish
    with admin() as db:
        db.execute(f"CREATE DATABASE {RESTORING} TEMPLATE template0")
        db.execute(f"ALTER DATABASE {RESTORING} SET timezone TO 'UTC'")
    run("pg_restore", "--exit-on-error", "--no-password", f"--dbname={RESTORING}", str(WORK / "database.dump"))
    # The roles' settings and rights on the database itself are not in a dump.
    run("psql", "-v", "ON_ERROR_STOP=1", "-q", "-d", RESTORING, "-f", "/bootstrap.sql")
    client = job.s3()
    photos, ledger = os.environ["DOLAB_S3_BUCKET"], os.environ["DOLAB_LEDGER_BUCKET"]
    added = {"photos": put_missing(client, photos, WORK / "photos"),
             "ledger": put_missing(client, ledger, WORK / "ledger", ContentType="application/json")}
    print(f"database restored; added {added['photos']} photo files and {added['ledger']} ledger entries")


def put_missing(client, bucket: str, folder: Path, **extra) -> int:
    """What is there already stays as it is: on the same computer it is the same or newer."""
    present, added = set(job.Bucket(client, bucket).names()), 0
    for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
        name = path.relative_to(folder).as_posix()
        if path.is_file() and name not in present:
            client.put_object(Bucket=bucket, Key=name, Body=path.read_bytes(), ServerSideEncryption="AES256", **extra)
            added += 1
    return added


def undelete(since: str) -> None:
    moment, client, bucket = job.parse(since), job.s3(), os.environ["DOLAB_S3_BUCKET"]
    count = 0
    for page in client.get_paginator("list_object_versions").paginate(Bucket=bucket):
        for marker in page.get("DeleteMarkers", []):
            if marker["IsLatest"] and marker["LastModified"] >= moment:
                client.delete_object(Bucket=bucket, Key=marker["Key"], VersionId=marker["VersionId"])
                count += 1
    # Files no item uses are removed again by the orphan job.
    print(f"brought back {count} photo files")


def finish(source: str) -> None:
    if not SOURCE.fullmatch(source):
        raise archive.BackupError("unexpected database name")
    with admin(source) as db:
        # A session or a reset code that was cancelled after the backup must not work again.
        db.execute("DELETE FROM dolab.refresh_tokens")
        db.execute("DELETE FROM dolab.password_reset_tokens")
    empty = not any(live_counts().values())
    kept = f"dolab_before_restore_{datetime.now(timezone.utc):%Y%m%d%H%M%S}"
    with admin() as db:
        keeper = db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (KEEPER,)).fetchone()
        db.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname IN ('dolab', %s)", (source,))
        with db.transaction():  # both names change, or neither
            db.execute(f"ALTER DATABASE dolab RENAME TO {kept}")
            db.execute(f"ALTER DATABASE {source} RENAME TO dolab")
            db.execute("ALTER DATABASE dolab OWNER TO postgres")
            if keeper:
                db.execute(f"ALTER DATABASE {kept} OWNER TO {KEEPER}")
                # Rights on the database itself are not in a dump: without this the daily backup stops.
                db.execute(f"GRANT CONNECT ON DATABASE dolab TO {KEEPER}")
        if empty:
            db.execute(f"DROP DATABASE {kept} WITH (FORCE)")
    print("" if empty else kept)


def main(args: list[str]) -> None:
    command, rest = (args[0], args[1:]) if args else ("", [])
    simple = {"key": key, "probe": probe, "live": live, "load": load, "cancel": drop_restoring}
    if command in simple and not rest:
        simple[command]()
    elif command == "open" and rest and rest[1:] in ([], ["--check"]):
        open_file(rest[0], check=len(rest) == 2)
    elif command == "env" and not rest:
        sys.stdout.write((WORK / "env").read_text(encoding="utf-8"))
    elif command == "undelete" and len(rest) == 1:
        undelete(rest[0])
    elif command == "finish" and len(rest) == 1:
        finish(rest[0])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (archive.BackupError, sealed.SealedError, OSError) as problem:
        sys.exit(f"refused: {problem}")
