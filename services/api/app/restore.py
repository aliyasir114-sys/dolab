"""Re-apply the deletions the ledger holds to a restored database (notice #83, request R; plan
4.10.1أ steps 4 to 7; design docs/proposals/profile-deletion-ledger-v2.md, sections 5.2 and 6).

    python -m app.restore --restore-point 2026-12-01T09:30:00Z [--dry-run]

NOT SCHEDULED OR RUN ANYWHERE. It runs by hand, once, against a database restored from a backup,
before that database serves traffic. Tests run it only against throwaway databases.

--restore-point is T: the moment the backup's snapshot was taken (UTC). What it does, and nothing
more than this:
- reads the deletion ledger with the Ed25519 public keys only (list and get). It refuses to start
  if a signing key is in its environment. It reads no measurement: a ledger entry holds an entity
  id, its user id and a time, never what was deleted;
- connects to PostgreSQL as dolab_restorer: column reads of the intents and of a few identifiers,
  no write of its own, and three functions (apply_deletion, apply_profile_deletion,
  apply_restored_profile_deletion). It has no way to write to an application table directly.

Order of a run:
1. Take the run lock (own advisory lock). If held: exit 3.
2. Read the ledger. Window set: every valid entry (version 1 or 2) whose deleted_at is at or after
   T minus 15 minutes, through today. Intent set: for every row of deletion_intents in the
   restored database, of every type and however old, look for its entry on the day of the
   intent's created_at and the days before and after it. Any listing or read failure of the
   container stops the run before anything is changed (L12), exit 2.
3. An entry that fails the format, name, key or signature check is reported (entry id and rule
   only) and left out; the valid ones go on. An intent is resolved only by a verified entry whose
   entry id, entity type, entity id and user id all equal the intent's. Any other intent is
   unresolved.
4. Apply. Window entries: item, photo and user through apply_deletion; a profile through
   apply_restored_profile_deletion, which compares no version (a window entry is later than the
   backup, so the restored profile may be older than the deletion). Entries found through an
   intent only: the same, except a profile goes through apply_profile_deletion with the intent's
   version, so a profile written after the intent ('superseded') is kept. Photo files are not
   touched: apply_deletion queues their keys, and the queue job removes them.
5. Closure check: no entity with a valid entry may still exist, except a profile resolved through
   its intent as 'superseded' (the newer write replaced the whole profile).
6. Any unresolved intent, any apply error or any entity that still exists blocks the run: exit 5,
   and all of them are listed (entry ids). The restored database must not be opened.

--dry-run reads the ledger and the intents and reports what would be done; it calls no function
and changes nothing. It still reports unresolved intents (exit 5). A run is safe to repeat.

Logs carry entry ids, rule names and counts; never user or entity ids.

Exit codes: 0 done and closed; 1 done and closed, but invalid entries were reported; 2 the ledger
could not be listed or read (nothing changed); 3 another run is in progress; 4 refused to start
(configuration or future restore point); 5 blocked: unresolved intents, errors or entities that remain.
"""
import argparse
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Protocol

from . import ledger
from .jobs import reconcile as shared
from .jobs.reconcile import FUTURE_TOLERANCE, ListingFailed, LedgerReader, Refused, entry_time

log = logging.getLogger("dolab.restore")

ROLE = "dolab_restorer"
MARGIN = timedelta(minutes=15)
# pg_try_advisory_lock key for "a restore run is in progress" ("DOLABRR" in ASCII).
LOCK_KEY = 0x444F4C41425252
EXIT_OK, EXIT_INVALID, EXIT_READ_FAILED, EXIT_LOCKED, EXIT_REFUSED, EXIT_BLOCKED = 0, 1, 2, 3, 4, 5
APPLIED = ("deleted", "absent", "superseded")


@dataclass(frozen=True)
class Intent:
    entry_id: str
    entity_type: str
    entity_id: str
    user_id: str
    created_at: datetime
    profile_version: int | None


class Database(Protocol):
    def lock(self) -> bool: ...

    def intents(self) -> list[Intent]: ...

    def apply(self, entity_type: str, entity_id: str, user_id: str) -> str: ...

    def apply_profile(self, user_id: str, intent_version: int) -> str: ...

    def apply_restored_profile(self, user_id: str) -> str: ...

    def exists(self, entity_type: str, entity_id: str) -> bool: ...


def load_config(env: dict[str, str] | None = None) -> shared.Config:
    return shared.load_config(env, database_env="DOLAB_RESTORER_DATABASE_URL", role=ROLE, job="the restore command")


class PgDatabase:
    """dolab_restorer's connection."""

    _EXISTS = {
        "user": "SELECT EXISTS (SELECT 1 FROM dolab.users WHERE id = %s)",
        "item": "SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)",
        "photo": "SELECT EXISTS (SELECT 1 FROM dolab.item_photos WHERE id = %s)",
        "profile": "SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)",
    }

    def __init__(self, url: str) -> None:
        import psycopg

        url = url.replace("postgresql+psycopg://", "postgresql://", 1)
        self.conn = psycopg.connect(url, autocommit=True, application_name="dolab-restore")
        current, session = self.conn.execute("SELECT current_user, session_user").fetchone()
        if current != ROLE or session != ROLE:
            self.conn.close()
            raise Refused(f"the restore must connect as {ROLE}, not {session}")

    def lock(self) -> bool:
        return self.conn.execute("SELECT pg_try_advisory_lock(%s)", (LOCK_KEY,)).fetchone()[0]

    def intents(self) -> list[Intent]:
        rows = self.conn.execute(
            "SELECT entry_id, entity_type, entity_id, user_id, created_at, profile_version "
            "FROM dolab.deletion_intents ORDER BY created_at, entry_id").fetchall()
        return [Intent(str(r[0]), r[1], str(r[2]), str(r[3]), r[4], r[5]) for r in rows]

    def apply(self, entity_type: str, entity_id: str, user_id: str) -> str:
        from psycopg import errors

        try:
            # The photo file keys it returns are already queued by the function itself.
            self.conn.execute("SELECT dolab.apply_deletion(%s, %s::uuid, %s::uuid)",
                              (entity_type, entity_id, user_id)).fetchall()
        except errors.NoDataFound:
            return "absent"  # gone already, or not that user's: the closure check tells which
        return "deleted"

    def apply_profile(self, user_id: str, intent_version: int) -> str:
        return self.conn.execute("SELECT dolab.apply_profile_deletion(%s::uuid, %s)",
                                 (user_id, intent_version)).fetchone()[0]

    def apply_restored_profile(self, user_id: str) -> str:
        return self.conn.execute("SELECT dolab.apply_restored_profile_deletion(%s::uuid)", (user_id,)).fetchone()[0]

    def exists(self, entity_type: str, entity_id: str) -> bool:
        return self.conn.execute(self._EXISTS[entity_type], (entity_id,)).fetchone()[0]

    def close(self) -> None:
        self.conn.close()  # also releases the run lock


class ReadFailed(RuntimeError):
    """The ledger container could not be listed or read: nothing may be concluded from it."""


@dataclass
class Report:
    restore_point: datetime
    dry_run: bool = False
    read_failed: bool = False
    listed: int = 0
    window_entries: int = 0
    invalid: list[str] = field(default_factory=list)  # names refused, with the rule
    intents: int = 0
    resolved: int = 0
    unresolved: list[str] = field(default_factory=list)  # entry ids of intents no valid entry settles
    applied: dict[str, int] = field(default_factory=lambda: dict.fromkeys(APPLIED, 0))
    would_apply: int = 0
    errors: list[str] = field(default_factory=list)  # entry ids whose function call failed
    remaining: list[str] = field(default_factory=list)  # entry ids whose entity still exists

    @property
    def blocked(self) -> bool:
        return bool(self.unresolved or self.errors or self.remaining)

    def summary(self) -> str:
        applied = ", ".join(f"{k} {v}" for k, v in self.applied.items())
        return (f"{'dry run: ' if self.dry_run else ''}listed {self.listed}, window entries {self.window_entries}, "
                f"invalid {len(self.invalid)}, intents {self.intents} (resolved {self.resolved}, unresolved "
                f"{len(self.unresolved)}), {'would apply ' + str(self.would_apply) if self.dry_run else applied}, "
                f"errors {len(self.errors)}, still present {len(self.remaining)}"
                f"{'; LEDGER NOT READABLE' if self.read_failed else ''}"
                f"{'; BLOCKED: do not open this database' if self.blocked else ''}")


def exit_code(report: Report) -> int:
    if report.read_failed:
        return EXIT_READ_FAILED
    if report.blocked:
        return EXIT_BLOCKED
    return EXIT_INVALID if report.invalid else EXIT_OK


# ------------------------------------------------------------------ reading

class _Ledger:
    """List and get with each verified entry kept, so one object is never fetched twice."""

    def __init__(self, reader: LedgerReader, keys: dict, report: Report, newest: datetime) -> None:
        self.reader, self.keys, self.report, self.newest = reader, keys, report, newest
        self._seen: dict[str, ledger.Entry | None] = {}

    def names(self, prefix: str) -> list[str]:
        try:
            return self.reader.list_names(prefix)
        except ListingFailed as error:
            raise ReadFailed(str(error)) from error

    def entry(self, name: str) -> ledger.Entry | None:
        """The verified entry, or None (reported once) if it is invalid."""
        if name in self._seen:
            return self._seen[name]
        try:
            raw = self.reader.get(name)
        except Exception as error:  # noqa: BLE001 - an unreadable object is an unreadable container
            raise ReadFailed(f"{name}: {type(error).__name__}") from error
        try:
            entry = ledger.verify_entry(raw, name, self.keys)
            if entry_time(entry) > self.newest:
                raise ledger.LedgerError("future", "deleted_at is in the future")
        except ledger.LedgerError as error:
            log.error("ALERT invalid ledger entry, left out: %s (%s)", name, error.code)
            self.report.invalid.append(f"{name} ({error.code})")
            entry = None
        self._seen[name] = entry
        return entry


def _days(first: datetime, last: datetime) -> list[str]:
    start = first.date()
    return [(start + timedelta(days=n)).strftime("%Y/%m/%d/") for n in range((last.date() - start).days + 1)]


def _matches(entry: ledger.Entry, intent: Intent) -> bool:
    return (entry.entry_id, entry.entity_type, entry.entity_id, entry.user_id) == (
        intent.entry_id, intent.entity_type, intent.entity_id, intent.user_id)


def _validate_restore_point(restore_point: datetime, current: datetime) -> None:
    if restore_point.tzinfo is None or restore_point.utcoffset() is None:
        raise Refused("the restore point needs a time zone")
    if restore_point > current:
        raise Refused("the restore point cannot be in the future")


@dataclass
class _Work:
    entry: ledger.Entry
    intent_version: int | None  # set when the entry was found through a profile intent only


def run(reader: LedgerReader, db: Database, public_keys: dict, restore_point: datetime, *, dry_run: bool = False,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> Report:
    current = now()
    _validate_restore_point(restore_point, current)
    restore_point = restore_point.astimezone(timezone.utc)
    report = Report(restore_point=restore_point, dry_run=dry_run)
    source = _Ledger(reader, public_keys, report, current + FUTURE_TOLERANCE)
    since = restore_point - MARGIN
    work: dict[str, _Work] = {}
    try:
        # Window set.
        names: list[str] = []
        for prefix in _days(since, current + FUTURE_TOLERANCE):
            names.extend(source.names(prefix))
        report.listed = len(names)
        for name in names:
            entry = source.entry(name)
            if entry is None or entry_time(entry) < since:
                continue
            report.window_entries += 1
            work[entry.entry_id] = _Work(entry, None)
        # Intent set: every intent, of every type and age, has to be settled by an entry.
        report.intents = len(intents := db.intents())
        for intent in intents:
            created = intent.created_at.astimezone(timezone.utc)
            found = None
            for day in _days(created - timedelta(days=1), created + timedelta(days=1)):
                expected_name = f"{day}{intent.entry_id}.json"
                for name in source.names(day):
                    if name != expected_name:
                        continue
                    entry = source.entry(name)
                    if entry is not None and entry.entry_id == intent.entry_id:
                        found = entry
            if found is None or not _matches(found, intent):
                log.error("ALERT intent %s has no valid matching ledger entry", intent.entry_id)
                report.unresolved.append(intent.entry_id)
                continue
            report.resolved += 1
            if found.entry_id not in work:  # a window entry is applied without a version
                work[found.entry_id] = _Work(found, intent.profile_version if found.entity_type == "profile" else None)
    except ReadFailed as error:
        log.error("ALERT the ledger could not be read, nothing changed: %s", error)
        report.read_failed = True
        return _done(report)
    if dry_run:
        report.would_apply = len(work)
        return _done(report)
    superseded: set[str] = set()
    for entry_id, item in work.items():
        entry = item.entry
        try:
            if entry.entity_type != "profile":
                outcome = db.apply(entry.entity_type, entry.entity_id, entry.user_id)
            elif item.intent_version is not None:
                outcome = db.apply_profile(entry.user_id, item.intent_version)
            else:
                outcome = db.apply_restored_profile(entry.user_id)
        except Exception as error:  # noqa: BLE001 - one failure must not stop the others
            log.error("applying entry %s failed (%s)", entry_id, type(error).__name__)
            report.errors.append(entry_id)
            continue
        if outcome not in APPLIED:
            log.error("unknown outcome for entry %s", entry_id)
            report.errors.append(entry_id)
            continue
        report.applied[outcome] += 1
        if outcome == "superseded":
            superseded.add(entry_id)
    # Closure: nothing a valid entry names may exist now.
    for entry_id, item in work.items():
        if entry_id in superseded or entry_id in report.errors:
            continue
        try:
            if db.exists(item.entry.entity_type, item.entry.entity_id):
                log.error("ALERT the entity of entry %s still exists", entry_id)
                report.remaining.append(entry_id)
        except Exception as error:  # noqa: BLE001
            log.error("closure check of entry %s failed (%s)", entry_id, type(error).__name__)
            report.errors.append(entry_id)
    return _done(report)


def _done(report: Report) -> Report:
    log.info(report.summary())
    return report


def parse_restore_point(text: str) -> datetime:
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise argparse.ArgumentTypeError("use an ISO 8601 UTC time, e.g. 2026-12-01T09:30:00Z") from None
    if moment.tzinfo is None:
        raise argparse.ArgumentTypeError("the restore point needs a time zone (Z for UTC)")
    return moment.astimezone(timezone.utc)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.restore", description=__doc__.split("\n\n")[0])
    parser.add_argument("--restore-point", required=True, type=parse_restore_point,
                        help="T: when the backup's snapshot was taken (ISO 8601, UTC)")
    parser.add_argument("--dry-run", action="store_true", help="change nothing; report what would be done")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        _validate_restore_point(args.restore_point, datetime.now(timezone.utc))
        config = load_config()
        db = PgDatabase(config.database_url)
    except Refused as error:
        log.error("refused to start: %s", error)
        return EXIT_REFUSED
    try:
        if not db.lock():
            log.warning("another restore run is in progress; nothing done")
            return EXIT_LOCKED
        report = run(shared.build_reader(config), db, config.public_keys, args.restore_point, dry_run=args.dry_run)
        for item in report.unresolved:
            log.error("UNRESOLVED intent: %s", item)
        for item in report.invalid:
            log.error("INVALID entry: %s", item)
        for item in report.remaining:
            log.error("STILL PRESENT: entry %s", item)
        for item in report.errors:
            log.error("ERROR applying entry %s", item)
        return exit_code(report)
    except Refused as error:
        log.error("refused to start: %s", error)
        return EXIT_REFUSED
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
