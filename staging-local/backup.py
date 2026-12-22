"""Encrypted backups of the closed trial, and restoring one (notice #184; the guide is
docs/ops/trial-tunnel.md).

    python staging-local/backup.py setup             # once: the folder and the backup passphrase
    python staging-local/backup.py now               # a backup now
    python staging-local/backup.py list              # the backups in the folder
    python staging-local/backup.py check <file>      # open a backup and check it; restores nothing
    python staging-local/backup.py restore <file>    # put a backup back (also on a new computer)
    python staging-local/backup.py undo-restore      # within 7 days: back to the data before it
    python staging-local/backup.py cancel-restore    # give up a restore that stopped half-way

Once set up, a backup is made every day by itself while the computer is on (backup_job/job.py).
Standard library only; works on Windows, macOS and Linux with Docker running.

THE PASSPHRASE IS NOT STORED ANYWHERE. Without it no backup can be opened, by anyone.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import tunnel

HERE, ROOT, ENV_FILE = tunnel.HERE, tunnel.ROOT, tunnel.ENV_FILE
FILES = ["docker-compose.yml", "docker-compose.backup.yml"]
IMAGE, API_IMAGE = "dolab-backup:staging-local", "dolab-api:staging-local"
WORK = "dolab-restore-work"
LOCAL = HERE / "local"
UNFINISHED = LOCAL / "restore-in-progress"
REGISTER = LOCAL / "restore-generations.json"
MARKER = ".dolab-backup-folder"
SITE = ["api", "web", "scheduler", "api-jobs"]
RESTORING = "dolab_restoring"
EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)


# ------------------------------------------------------------------ helpers

def docker(*args: str, stdin: str | None = None, capture: bool = False, check: bool = True, env: dict | None = None):
    # Without this, docker would read the answers typed ahead for the questions below.
    source = {"stdin": subprocess.DEVNULL} if stdin is None else {"input": stdin}
    result = subprocess.run(["docker", *args], **source, text=True, encoding="utf-8", errors="replace",
                            stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None,
                            env=dict(os.environ, COMPOSE_IGNORE_ORPHANS="1", COMPOSE_PROGRESS="quiet", **(env or {})), check=False)
    if check and result.returncode != 0:
        message = (result.stderr or "").strip() if capture else ""
        sys.exit(message or f"failed: docker {' '.join(args[:6])} ...")
    return result


def compose(*args: str, **how):
    files = [part for name in FILES for part in ("-f", str(HERE / name))]
    return docker("compose", *files, *args, **how)


def tool(*args: str, mounts: tuple[str, ...] = (), stdin: str | None = None, check: bool = True, env=()) -> str:
    """The backup image on its own: no network, no secrets but the passphrase on stdin."""
    options = [part for mount in mounts for part in ("--mount", mount)] + [part for e in env for part in ("-e", e)]
    return docker("run", "--rm", "-i", "--network", "none", *options, IMAGE, "load.py", *args,
                  stdin=stdin or "", capture=True, check=check).stdout


def data_step(*args: str) -> str:
    return compose("run", "--rm", "-T", "restore-data", "load.py", *args, capture=True).stdout.strip()


def build() -> None:
    docker("build", "-q", "-t", API_IMAGE, str(ROOT / "services" / "api"), capture=True)
    docker("build", "-q", "-t", IMAGE, str(HERE / "backup_job"), capture=True)


def ask(question: str, hidden: bool = False) -> str:
    if sys.stdin.isatty():
        return (getpass.getpass(question + " (hidden as you type): ") if hidden else input(question + " ")).strip("\r\n")
    print(question)
    return sys.stdin.readline().rstrip("\r\n")


def bind(source: Path, target: str, readonly: bool = False) -> str:
    text = str(source)
    if "," in text or '"' in text or "'" in text or "$" in text:
        sys.exit("the folder's path has a comma, a quote or a $ in it: choose another folder")
    return f"type=bind,source={text},target={target}" + (",readonly" if readonly else "")


def configured(lines: list[str]) -> bool:
    return bool(tunnel.env_value(lines, "TRIAL_BACKUP_DIR"))


def need_setup() -> list[str]:
    lines = tunnel.read_env()
    if not configured(lines):
        sys.exit("backups are not set up: run  python staging-local/backup.py setup")
    return lines


def size(count: int) -> str:
    return f"{count / 1024 ** 2:.1f} MB" if count < 1024 ** 3 else f"{count / 1024 ** 3:.2f} GB"


def age_days(text: str) -> float:
    return (datetime.now(timezone.utc) - datetime.fromisoformat(text.replace("Z", "+00:00"))) / timedelta(days=1)


# ------------------------------------------------------------------ setup, now, list, check

ROLE_SQL = """
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'dolab_backup') THEN CREATE ROLE dolab_backup; END IF;
END $$;
ALTER ROLE dolab_backup LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 3
  PASSWORD '{password}';
GRANT pg_read_all_data TO dolab_backup;
GRANT CONNECT ON DATABASE dolab TO dolab_backup;
"""


def identities() -> None:
    """The read-only database role and storage identity; safe to repeat."""
    lines = tunnel.read_env()
    missing = {name: secrets.token_hex(24) for name in ("PG_BACKUP_PASSWORD", "S3_BACKUP_SECRET")
               if not tunnel.env_value(lines, name)}
    if missing:
        tunnel.set_env(missing)
    password = tunnel.env_value(tunnel.read_env(), "PG_BACKUP_PASSWORD")
    if not re.fullmatch(r"[0-9a-f]{48}", password or ""):
        sys.exit("PG_BACKUP_PASSWORD in .env is not what setup wrote: delete that line and run setup again")
    compose("up", "-d", "--wait", "postgres", capture=True)
    compose("exec", "-T", "postgres", "psql", "-U", "postgres", "-d", "dolab", "-q", "-v", "ON_ERROR_STOP=1",
            stdin=ROLE_SQL.format(password=password), capture=True)
    compose("run", "--rm", "-T", "storage-init", capture=True)


def cmd_setup(args: argparse.Namespace) -> None:
    tunnel.read_env()
    text = args.folder or ask("The folder for the backups (another drive, or a synced folder kept on this computer):")
    folder = Path(text.strip().strip("'\"")).expanduser()
    if not text.strip() or not folder.is_dir():
        sys.exit(f"there is no folder {str(folder)!r}: make it first, then run setup again")
    folder = folder.resolve()
    if folder == ROOT or ROOT in folder.parents:
        sys.exit("choose a folder outside the dolab folder")
    if folder.stat().st_dev == ROOT.stat().st_dev:
        print("WARNING: this folder is on the same drive as the trial. If that drive fails, the backups go with it,")
        print("         unless the folder is copied elsewhere by itself (Google Drive, OneDrive).")
    print()
    print("Choose the backup passphrase: 12 characters or more. It is not stored on this computer.")
    print("WITHOUT IT NO BACKUP CAN BE OPENED, BY ANYONE. Write it down and keep it away from this computer.")
    passphrase = ask("Backup passphrase", hidden=True)
    if ask("Again", hidden=True) != passphrase:
        sys.exit("the two differ; nothing was changed")
    if len(passphrase) < 12:
        sys.exit("use 12 characters or more; nothing was changed")
    if ask("Have you written it down, away from this computer? Type yes:").strip().lower() != "yes":
        sys.exit("write it down first; nothing was changed")
    print("preparing...")
    build()
    made = json.loads(tool("key", stdin=passphrase + "\n"))
    marker = folder / MARKER
    folder_id = marker.read_text(encoding="utf-8").strip() if marker.is_file() else ""
    if not re.fullmatch(r"[0-9a-f]{32}", folder_id):
        folder_id = secrets.token_hex(16)
        marker.write_text(folder_id + "\n", encoding="utf-8")
    problem = docker("run", "--rm", "--network", "none", "--mount", bind(folder, "/backups"),
                     "-e", f"BACKUP_FOLDER_ID={folder_id}", IMAGE, "load.py", "probe", capture=True, check=False)
    if problem.returncode != 0:
        sys.exit(f"this folder cannot be used: {problem.stderr.strip()}\n"
                 "Use a folder that is really on this computer or on a connected drive (docs/ops/trial-tunnel.md).")
    identities()
    tunnel.set_env({"TRIAL_BACKUP_DIR": f"'{folder.as_posix()}'", "TRIAL_BACKUP_FOLDER_ID": folder_id,
                    "TRIAL_BACKUP_PUBLIC_KEY": made["public"], "TRIAL_BACKUP_SALT": made["salt"]})
    print("the folder and the passphrase are set. Making the first backup...")
    make_one()
    print("From now on one is made every day by itself, while this computer is on.")
    print("Check now that you can open it:  python staging-local/backup.py check <file>")


def make_one() -> None:
    result = compose("run", "--rm", "-T", "backup", "job.py", "now", check=False)
    # Created again, so a drive that was reconnected is seen.
    compose("up", "-d", "--force-recreate", "backup", capture=True)
    if result.returncode != 0:
        sys.exit("NO BACKUP WAS MADE (the reason is above). It is tried again every hour.")


def cmd_now(_: argparse.Namespace) -> None:
    need_setup()
    build()
    make_one()


def cmd_list(_: argparse.Namespace) -> None:
    lines = need_setup()
    found = json.loads(compose("run", "--rm", "-T", "backup", "job.py", "list", capture=True).stdout)
    print(tunnel.env_value(lines, "TRIAL_BACKUP_DIR"))
    for entry in found:
        print(f"  {entry['file']}   {size(entry['size']):>10}   {age_days(entry['created']):.0f} days old")
    if not found:
        print("  no backup yet")


def find_file(text: str) -> Path:
    path = Path(text.strip("'\"")).expanduser()
    if not path.is_file() and ENV_FILE.exists():
        folder = tunnel.env_value(tunnel.read_env(), "TRIAL_BACKUP_DIR")
        if folder and (Path(folder) / text).is_file():
            path = Path(folder) / text
    if not path.is_file():
        sys.exit(f"there is no file {text!r}")
    return path.resolve()


def describe(facts: dict) -> str:
    return (f"made {facts['created']}: {facts['users']} accounts, {facts['items']} items, "
            f"{facts['counts']['photos']} photo files")


def cmd_check(args: argparse.Namespace) -> None:
    path = find_file(args.file)
    build()
    passphrase = ask("Backup passphrase", hidden=True)
    facts = json.loads(tool("open", path.name, "--check", mounts=(bind(path.parent, "/in", True),), stdin=passphrase + "\n"))
    print(f"the backup opens and is complete: {describe(facts)}")


# ------------------------------------------------------------------ restore

def new_generation(lines: list[str], backup_id: str) -> None:
    """Every restore gets a generation no earlier one had, so a version a phone or a page got
    before it is not taken for a current one (plan 4.10.1a, step 6a). Minutes since 2026: it never
    repeats, even if this register is lost with the computer."""
    now = datetime.now(timezone.utc)
    current = int(tunnel.env_value(lines, "DOLAB_RESTORE_GENERATION") or 0)
    generation = max(current + 1, int((now - EPOCH) / timedelta(minutes=1)))
    entries = json.loads(REGISTER.read_text(encoding="utf-8")) if REGISTER.exists() else []
    entries.append({"date": f"{now:%Y-%m-%d}", "backup_id": backup_id, "generation": generation})
    REGISTER.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    tunnel.set_env({"DOLAB_RESTORE_GENERATION": str(generation)})


def switch_to(database: str, restore_point: str, backup_id: str) -> None:
    """The restored (or kept) database becomes the live one, only once no deletion is left open."""
    how = {"RESTORE_DATABASE": database, "RESTORE_POINT": restore_point}
    print("bringing the database to this version...")
    compose("run", "--rm", "-T", "restore-migrate", env=how, capture=True)
    print("applying the deletions people made...")
    result = compose("run", "--rm", "-T", "restore-deletions", env=how, capture=True, check=False)
    if result.returncode not in (0, 1):
        print(result.stdout + result.stderr)
        sys.exit("STOPPED: a deletion could not be applied (above). The site stays closed and the data from before is\n"
                 "untouched. Ask for help with the lines above, or go back to the data from before with:\n"
                 "  python staging-local/backup.py cancel-restore")
    if result.returncode == 1:
        print("WARNING: some entries of the deletion record are not valid and were left out:")
        print("\n".join(line for line in (result.stdout + result.stderr).splitlines() if "INVALID" in line))
    new_generation(tunnel.read_env(), backup_id)
    kept = data_step("finish", database)
    UNFINISHED.unlink()
    print("the data is back." + (f" What was there before is kept for 7 days ({kept})." if kept else ""))


def begin(what: str) -> None:
    LOCAL.mkdir(exist_ok=True)
    UNFINISHED.write_text(what + "\n", encoding="utf-8")
    compose("stop", *SITE, "backup", capture=True)


def open_site(args: argparse.Namespace) -> None:
    print("Everyone has to sign in again.")
    if args.no_start:
        return
    if not tunnel.env_value(tunnel.read_env(), "TRIAL_USER"):
        print("Start the site:  python staging-local/tunnel.py password   then   python staging-local/tunnel.py")
        return
    tunnel.cmd_start(argparse.Namespace(new=False))


def cmd_restore(args: argparse.Namespace) -> None:
    path = find_file(args.file)
    print("preparing...")
    build()
    passphrase = ask("Backup passphrase", hidden=True)
    print("checking the whole backup before anything is touched...")
    docker("volume", "rm", "-f", WORK, capture=True)
    try:
        _restore(args, path, passphrase)
    finally:  # it holds the backup's contents in the clear
        docker("volume", "rm", "-f", WORK, capture=True, check=False)


def _restore(args: argparse.Namespace, path: Path, passphrase: str) -> None:
    work = f"type=volume,source={WORK},target=/work"
    facts = json.loads(tool("open", path.name, mounts=(bind(path.parent, "/in", True), work), stdin=passphrase + "\n"))
    print(f"the backup is complete: {describe(facts)}")
    known = docker("run", "--rm", "--network", "none", API_IMAGE, "alembic", "show", facts["revision"],
                   capture=True, check=False)
    if known.returncode != 0:
        sys.exit("this backup is from a newer DOLAB than the one here: run  git pull  and restore again. Nothing was changed.")
    saved = tool("env", mounts=(work + ",readonly",)).splitlines()
    fresh = not ENV_FILE.exists()
    if fresh:
        # A new computer: the trial's secrets come back too. Its folder and address are the old one's.
        gone = ("TRIAL_BACKUP_DIR=", "TRIAL_BACKUP_FOLDER_ID=", "TRIAL_DOMAIN=")
        fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(line for line in saved if not line.startswith(gone)) + "\n")
    elif tunnel.env_value(tunnel.read_env(), "DOLAB_LEDGER_SIGNING_KEY") != tunnel.env_value(saved, "DOLAB_LEDGER_SIGNING_KEY"):
        sys.exit(f"{ENV_FILE} on this computer belongs to another trial (was setup.py run here?). Nothing was changed.\n"
                 "If nothing on this computer is needed, remove that trial and its file, then restore again:\n"
                 "  docker compose -f staging-local/docker-compose.yml down -v\n"
                 "  and move staging-local/.env somewhere else")
    try:
        compose("up", "-d", "--wait", "postgres", capture=True)
        live = json.loads(data_step("live"))
        if live["users"] or live["items"]:
            print(f"This computer has a trial now: {live['users']} accounts, {live['items']} items. The backup replaces it;")
            print("what was added after the backup was made disappears from the site. The data that is here now is kept")
            print("for 7 days, and undo-restore brings it back.")
            if ask("Type RESTORE to go on:") != "RESTORE":
                sys.exit("nothing was changed")
    except SystemExit:
        if fresh:
            ENV_FILE.unlink()
        raise
    begin(f"restore {path.name}")
    print("putting the data and the photos back...")
    compose("run", "--rm", "-T", "storage-init", capture=True)
    print("  " + data_step("load"))
    switch_to(RESTORING, facts["restore_point"], path.name)
    if fresh:
        print("Backups are not set up on this computer yet:  python staging-local/backup.py setup")
    open_site(args)


def cmd_undo(args: argparse.Namespace) -> None:
    tunnel.read_env()
    build()
    compose("up", "-d", "--wait", "postgres", capture=True)
    kept = json.loads(data_step("live"))["kept"]
    if not kept:
        sys.exit("there is no data from before a restore (it is kept for 7 days)")
    database = kept[-1]
    when = datetime.strptime(database.rsplit("_", 1)[1], "%Y%m%d%H%M%S")
    print(f"This goes back to the data as it was at {when:%Y-%m-%d %H:%M} UTC, before the restore. What was added since")
    print("disappears from the site. What people deleted since stays deleted.")
    if ask("Type UNDO to go on:") != "UNDO":
        sys.exit("nothing was changed")
    begin("undo-restore")
    compose("run", "--rm", "-T", "storage-init", capture=True)
    since = f"{when:%Y-%m-%dT%H:%M:%SZ}"
    print("  " + data_step("undelete", since))
    switch_to(database, since, database)
    open_site(args)


def cmd_cancel(_: argparse.Namespace) -> None:
    if not UNFINISHED.exists():
        sys.exit("no restore is unfinished")
    build()
    compose("up", "-d", "--wait", "postgres", capture=True)
    data_step("cancel")
    docker("volume", "rm", "-f", WORK, capture=True, check=False)
    UNFINISHED.unlink()
    print("the restore was given up; the data on this computer is as it was. Start:  python staging-local/tunnel.py")


# ------------------------------------------------------------------ for tunnel.py

def refuse_if_unfinished() -> None:
    if UNFINISHED.exists():
        sys.exit("a restore did not finish, so the site stays closed. Run the restore again, or give it up with:\n"
                 "  python staging-local/backup.py cancel-restore")


def start_with_trial() -> list[str]:
    """Start the daily backup; return what Ali should know. Never stops the trial."""
    if not configured(tunnel.read_env()):
        return ["NO BACKUPS: if this computer's drive fails, everything is lost.",
                "Set them up:  python staging-local/backup.py setup"]
    try:
        build()
        compose("up", "-d", "--force-recreate", "backup", capture=True)
        status = json.loads(compose("run", "--rm", "-T", "backup", "job.py", "status", capture=True).stdout)
    except (SystemExit, OSError, ValueError) as problem:
        return [f"BACKUPS DID NOT START: {problem}", "Is the drive connected? Then:  python staging-local/backup.py now"]
    last = status.get("last_success")
    if status.get("error"):
        return [f"THE LAST BACKUP FAILED: {status['error']}", f"The last good one: {last or 'none'}. Try:  "
                "python staging-local/backup.py now"]
    if last is None or age_days(last) > 2:
        return [f"NO BACKUP FOR 2 DAYS (the last: {last or 'none'}). One is being made now; look with:",
                "python staging-local/backup.py list"]
    return [f"The last backup: {last}"]


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # a folder name the Windows console cannot show must not stop us
        stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {"setup": cmd_setup, "now": cmd_now, "list": cmd_list, "check": cmd_check, "restore": cmd_restore,
                "undo-restore": cmd_undo, "cancel-restore": cmd_cancel}
    for name in commands:
        command = sub.add_parser(name)
        if name == "setup":
            command.add_argument("--folder", help="the folder, instead of being asked")
        if name in ("check", "restore"):
            command.add_argument("file", help="the backup file (a name is looked for in the backup folder)")
        if name in ("restore", "undo-restore"):
            command.add_argument("--no-start", action="store_true", help="do not start the site afterwards")
    args = parser.parse_args()
    commands[args.command](args)


if __name__ == "__main__":
    main()
