"""Purge the sync's deletion records older than 90 days (plan 4.8.2, decision 15; step D2b).

    python -m app.jobs.tombstones [--dry-run]

Scheduled on the local staging only (staging-local/scheduler.py: daily 02:13 UTC, applying only
after a clean dry run; Ali, 2026-12-08, notice #133); on no server yet. The plan asks for a daily run.

It connects to PostgreSQL as dolab_reconciler (DOLAB_RECONCILER_DATABASE_URL), which may run
dolab.purge_tombstones and has no privilege on any table. The function does all the work in one
transaction: the age (90 days) is fixed there, the users' rows are locked before their records,
each user's tombstone_floor is raised to the highest number it deleted (a device whose cursor is
below it then syncs from scratch), and one audit row records the count. SQLite has no such
function; there is nothing to purge in development.

Exit codes: 0 done (prints the count), 2 refused (configuration), 5 database unavailable.
"""
import argparse
import logging
import os
import sys

import psycopg

ROLE = "dolab_reconciler"
CONNECT_TIMEOUT = 10

log = logging.getLogger("dolab.jobs.tombstones")


class Refused(RuntimeError):
    pass


def database_url(env: dict[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    url = env.get("DOLAB_RECONCILER_DATABASE_URL", "")
    if not url.startswith("postgresql"):
        raise Refused("DOLAB_RECONCILER_DATABASE_URL must name the PostgreSQL database (dolab_reconciler)")
    if env.get("DOLAB_LEDGER_SIGNING_KEY") or env.get("DOLAB_JWT_SECRET"):
        raise Refused("the purge must not run with the API's secrets in its environment")
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def purge(url: str, dry_run: bool) -> int:
    with psycopg.connect(url, autocommit=True, application_name="dolab-tombstones",
                         connect_timeout=CONNECT_TIMEOUT) as conn:
        current, session = conn.execute("SELECT current_user, session_user").fetchone()
        if current != ROLE or session != ROLE:
            raise Refused(f"the job must connect as {ROLE}, not {session}")
        return conn.execute("SELECT dolab.purge_tombstones(%s)", (dry_run,)).fetchone()[0]


def main(argv: list[str] | None = None, env: dict[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.jobs.tombstones", description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="change nothing; count what would be purged")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        count = purge(database_url(env), args.dry_run)
    except Refused as error:
        log.error("refused: %s", error)
        return 2
    except psycopg.OperationalError as error:
        log.error("database unavailable: %s", type(error).__name__)
        return 5
    log.info("%s %d deletion records older than 90 days", "would purge" if args.dry_run else "purged", count)
    print(count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
