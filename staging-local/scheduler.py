"""The jobs' schedule on the local staging, in UTC (Ali, 2026-12-08: "جدولها"; item 8 on #97;
notice #131). Standard library only; runs in the API image as the "scheduler" service.

    file-deletions  python -m app.jobs.file_deletions       every 10 minutes (plan 4.10.3)
    reconcile       python -m app.jobs.reconcile            daily 01:13 UTC (plan 4.10.1ب),
                                                            after a clean dry run (below)
    verify          ops/deploy_gate.py verify               daily 01:43 UTC (docs/ops/deploy.md)
    tombstones      python -m app.jobs.tombstones           daily 02:13 UTC (plan 4.8.2; notice #133)
  and, in the separate "api-jobs" service (--set api):
    orphans         python -m app.jobs.orphans              daily 02:43 UTC (plan 4.6; notice #133)

At start-up, each set runs once in its order. The jobs that delete (reconcile, tombstones,
orphans) start with a DRY RUN and apply only once a dry run has finished cleanly (exit 0); the
mark is kept in SCHEDULER_STATE_DIR (a volume), so a restart does not repeat the gate. Until
then each scheduled run is a dry run again. Any non-zero exit is logged as an ALERT line.

The orphan job uses the API's database role and photo-storage identity. Its set runs in a separate
"api-jobs" container with only those settings; the child gets an explicit allowlist, not the
container's full environment.

Each job runs as its own process with only its own settings (JOBS below): the queue gets the file
cleaner's database role and storage identity, reconciliation the reconciler's role, the ledger
reader's identity and the PUBLIC key. This process never holds the API's JWT secret or the
ledger signing key; the jobs themselves refuse to start if either is present.

    python /scheduler/scheduler.py [--set api]     run the schedule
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
PUBLIC_KEYS_FILE = Path("/generated/ledger-public-keys")
REGISTER = "/ops/restore-generations.json"
# A trial restored on this computer has its own register (staging-local/backup.py; notice #184).
LOCAL_REGISTER = Path("/local/restore-generations.json")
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
    "tombstones": {
        "command": ["python", "-m", "app.jobs.tombstones"],
        "env": {**COMMON, "DOLAB_RECONCILER_DATABASE_URL": "RECONCILER_DATABASE_URL"},
    },
    "orphans": {
        "command": ["python", "-m", "app.jobs.orphans"],
        "env": {**COMMON,
                "DOLAB_PROCESS_ROLE": "DOLAB_PROCESS_ROLE",
                "DOLAB_DATABASE_URL": "DOLAB_DATABASE_URL",
                "DOLAB_RESTORE_GENERATION": "DOLAB_RESTORE_GENERATION",
                "DOLAB_STORAGE": "DOLAB_STORAGE",
                "DOLAB_S3_BUCKET": "DOLAB_S3_BUCKET",
                "DOLAB_S3_REGION": "DOLAB_S3_REGION",
                "DOLAB_S3_ENCRYPTION": "DOLAB_S3_ENCRYPTION",
                "AWS_ACCESS_KEY_ID": "AWS_ACCESS_KEY_ID",
                "AWS_SECRET_ACCESS_KEY": "AWS_SECRET_ACCESS_KEY"},
    },
    "verify": {
        "command": ["python", "/ops/deploy_gate.py", "verify", "--register", REGISTER,
                    "--health-url", "http://api:8000/health"],
        "env": {"TZ": "TZ", "PATH": "PATH", "HOME": "HOME"},
    },
}
# The schedules, in UTC: (job, every N minutes) or (job, "HH:MM" daily), in start-up order.
SETS = {
    "jobs": [("file-deletions", 10), ("reconcile", "01:13"), ("verify", "01:43"), ("tombstones", "02:13")],
    "api": [("orphans", "02:43")],
}
# Jobs that delete: a clean dry run first, then they apply.
GATED = ("reconcile", "tombstones", "orphans")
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
    if job == "verify" and LOCAL_REGISTER.is_file():
        command = [str(LOCAL_REGISTER) if part == REGISTER else part for part in command]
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


def passed(job: str) -> Path:
    return STATE / f"{job}-dry-run-passed"


def scheduled(job: str) -> int:
    """A job that deletes applies only after a clean dry run; until then it dry-runs (again)."""
    if job not in GATED or passed(job).exists():
        return run(job)
    code = run(job, dry_run=True)
    if code == 0:
        STATE.mkdir(parents=True, exist_ok=True)
        passed(job).write_text(f"{now():%Y-%m-%dT%H:%M:%SZ}\n", encoding="utf-8")
        say(f"{job} dry run clean: the scheduled run applies from now on")
    else:
        say(f"ALERT {job} stays in dry-run mode until a dry run is clean")
    return code


def due(entry, moment: datetime) -> bool:
    _job, when = entry
    if isinstance(when, int):
        return moment.minute % when == 0
    return f"{moment:%H:%M}" == when


def check_set(name: str) -> None:
    for secret in FORBIDDEN:
        if os.environ.get(secret):
            sys.exit(f"{secret} must not be in the scheduler's environment")


def start_up(name: str) -> None:
    schedule = SETS[name]
    applies = {job: passed(job).exists() for job, _ in schedule if job in GATED}
    say(f"schedule {name} (UTC): {schedule}; applies: {applies}")
    for job, _ in schedule:
        scheduled(job)


def loop(name: str) -> None:
    check_set(name)
    start_up(name)
    last = now().replace(second=0, microsecond=0)
    while True:
        time.sleep(max(1.0, 60 - now().second))
        minute = now().replace(second=0, microsecond=0)
        while last < minute:  # every minute once, even after a slow job
            last += timedelta(minutes=1)
            for entry in SETS[name]:
                if due(entry, last):
                    scheduled(entry[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", choices=sorted(SETS), default="jobs", help="which schedule (default: jobs)")
    parser.add_argument("--run", choices=sorted(JOBS), help="one run now (a deleting job applies only after a clean dry run)")
    parser.add_argument("--dry-run", action="store_true", help="with --run: the job's dry run")
    args = parser.parse_args()
    if args.run:
        if args.run not in [job for job, _ in SETS[args.set]] and args.run != "verify":
            sys.exit(f"{args.run} is not in the {args.set} set (use --set)")
        check_set(args.set)
        sys.exit(run(args.run, dry_run=True) if args.dry_run else scheduled(args.run))
    loop(args.set)


if __name__ == "__main__":
    main()
