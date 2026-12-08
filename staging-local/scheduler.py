"""The jobs' schedule on the local staging, in UTC (Ali, 2026-12-08: "جدولها"; item 8 on #97;
notice #131). Standard library only; runs in the API image as the "scheduler" service.

    file-deletions  python -m app.jobs.file_deletions       every 10 minutes (plan 4.10.3)
    reconcile       python -m app.jobs.reconcile            daily 01:13 UTC (plan 4.10.1ب),
                                                            after a clean dry run (below)
    verify          ops/deploy_gate.py verify               daily 01:43 UTC (docs/ops/deploy.md)

At start-up, in the approved order: the file queue, then a reconciliation DRY RUN, then the
check. The daily reconciliation applies only once a dry run has finished cleanly (exit 0); the
mark is kept in SCHEDULER_STATE_DIR (a volume), so a restart does not repeat the gate. Until then the daily run is a dry
run again. Any non-zero exit is logged as an ALERT line.

Each job runs as its own process with only its own settings (JOBS below): the queue gets the file
cleaner's database role and storage identity, reconciliation the reconciler's role, the ledger
reader's identity and the PUBLIC key. This process never holds the API's JWT secret or the
ledger signing key; the jobs themselves refuse to start if either is present.

    python /scheduler/scheduler.py                 run the schedule
    python /scheduler/scheduler.py --run <job>     one run now, e.g. --run reconcile (applies)
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATE = Path(os.environ.get("SCHEDULER_STATE_DIR", "/state"))
DRY_RUN_PASSED = STATE / "reconcile-dry-run-passed"
PUBLIC_KEYS_FILE = Path("/generated/ledger-public-keys")
JOB_TIMEOUT = 30 * 60

# Each job's settings: the name the job reads, and the scheduler's variable that holds it.
COMMON = {"TZ": "TZ", "PATH": "PATH", "HOME": "HOME", "DOLAB_ENV": "DOLAB_ENV",
          "AWS_CA_BUNDLE": "AWS_CA_BUNDLE", "DOLAB_S3_ENDPOINT_URL": "DOLAB_S3_ENDPOINT_URL"}
JOBS = {
    "file-deletions": {
        "command": ["python", "-m", "app.jobs.file_deletions"],
        "env": {**COMMON,
                "DOLAB_FILE_CLEANER_DATABASE_URL": "FILE_CLEANER_DATABASE_URL",
                "DOLAB_STORAGE": "DOLAB_STORAGE",
                "DOLAB_S3_BUCKET": "DOLAB_S3_BUCKET",
                "DOLAB_S3_ENCRYPTION": "DOLAB_S3_ENCRYPTION",
                "AWS_ACCESS_KEY_ID": "FILE_CLEANER_ACCESS_KEY_ID",
                "AWS_SECRET_ACCESS_KEY": "FILE_CLEANER_SECRET_ACCESS_KEY"},
    },
    "reconcile": {
        "command": ["python", "-m", "app.jobs.reconcile"],
        "env": {**COMMON,
                "DOLAB_RECONCILER_DATABASE_URL": "RECONCILER_DATABASE_URL",
                "DOLAB_LEDGER_STORAGE": "DOLAB_LEDGER_STORAGE",
                "DOLAB_LEDGER_BUCKET": "DOLAB_LEDGER_BUCKET",
                "AWS_ACCESS_KEY_ID": "LEDGER_READER_ACCESS_KEY_ID",
                "AWS_SECRET_ACCESS_KEY": "LEDGER_READER_SECRET_ACCESS_KEY"},
    },
    "verify": {
        "command": ["python", "/ops/deploy_gate.py", "verify", "--register", "/ops/restore-generations.json",
                    "--health-url", "http://api:8000/health"],
        "env": {"TZ": "TZ", "PATH": "PATH", "HOME": "HOME"},
    },
}
# The schedule, in UTC: (job, every N minutes) or (job, "HH:MM" daily).
SCHEDULE = [("file-deletions", 10), ("reconcile", "01:13"), ("verify", "01:43")]
FORBIDDEN = ("DOLAB_JWT_SECRET", "DOLAB_LEDGER_SIGNING_KEY")


def now() -> datetime:
    return datetime.now(timezone.utc)


def say(message: str) -> None:
    print(f"{now():%Y-%m-%dT%H:%M:%SZ} {message}", flush=True)


def job_env(job: str) -> dict[str, str]:
    env = {name: os.environ[source] for name, source in JOBS[job]["env"].items() if source in os.environ}
    if job == "reconcile":
        env["DOLAB_LEDGER_PUBLIC_KEYS"] = PUBLIC_KEYS_FILE.read_text(encoding="utf-8").strip()
    return env


def run(job: str, dry_run: bool = False) -> int:
    command = JOBS[job]["command"] + (["--dry-run"] if dry_run else [])
    label = job + (" --dry-run" if dry_run else "")
    say(f"start {label}")
    try:
        code = subprocess.run(command, env=job_env(job), timeout=JOB_TIMEOUT, check=False).returncode
    except subprocess.TimeoutExpired:
        code = 124
    except OSError as error:
        say(f"ALERT {label} could not start: {type(error).__name__}")
        return 127
    say(f"{'ALERT ' if code else ''}{label} exit {code}")
    return code


def reconcile() -> int:
    """Apply only after a clean dry run; otherwise dry run (again)."""
    if DRY_RUN_PASSED.exists():
        return run("reconcile")
    code = run("reconcile", dry_run=True)
    if code == 0:
        STATE.mkdir(parents=True, exist_ok=True)
        DRY_RUN_PASSED.write_text(f"{now():%Y-%m-%dT%H:%M:%SZ}\n", encoding="utf-8")
        say("reconcile dry run clean: the daily run applies from now on")
    else:
        say("ALERT reconcile stays in dry-run mode until a dry run is clean")
    return code


def due(entry, moment: datetime) -> bool:
    _job, when = entry
    if isinstance(when, int):
        return moment.minute % when == 0
    return f"{moment:%H:%M}" == when


def start_up() -> None:
    for name in FORBIDDEN:
        if os.environ.get(name):
            sys.exit(f"{name} must not be in the scheduler's environment")
    say(f"schedule (UTC): {SCHEDULE}; reconcile applies: {DRY_RUN_PASSED.exists()}")
    run("file-deletions")
    reconcile()
    run("verify")


def loop() -> None:
    start_up()
    last = now().replace(second=0, microsecond=0)
    while True:
        time.sleep(max(1.0, 60 - now().second))
        minute = now().replace(second=0, microsecond=0)
        while last < minute:  # every minute once, even after a slow job
            last += timedelta(minutes=1)
            for entry in SCHEDULE:
                if due(entry, last):
                    reconcile() if entry[0] == "reconcile" else run(entry[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", choices=sorted(JOBS), help="one run now (reconcile applies only after a clean dry run)")
    parser.add_argument("--dry-run", action="store_true", help="with --run: the job's dry run")
    args = parser.parse_args()
    if args.run:
        sys.exit(reconcile() if args.run == "reconcile" and not args.dry_run else run(args.run, args.dry_run))
    loop()


if __name__ == "__main__":
    main()
