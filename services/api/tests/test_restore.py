"""The restore reader's logic (notice #83, request R) against a fake database and ledger.

The PostgreSQL side (role, function, concurrency) is in test_pg_restore.py; this file needs neither.
"""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app import ledger, restore as RS
from app.jobs import reconcile as R

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
T = datetime(2026, 12, 1, 9, 30, tzinfo=timezone.utc)
SIGNER = ledger.private_key_from_seed(ledger.TEST_SEEDS["test-1"])
KEYS = ledger.public_keys(",".join(f"{k}:{v}" for k, v in ledger.TEST_PUBLIC_KEYS.items()))


def entry(at, entity_type="item", version=ledger.WRITE_VERSION):
    user = str(uuid.uuid4())
    entity = user if entity_type == "profile" else str(uuid.uuid4())
    return ledger.make_entry(SIGNER, "test-1", entity_type, entity, user, at, environment="test", version=version)


def objects(*entries):
    return {e.object_name: e.to_json() for e in entries}


class FakeReader:
    def __init__(self, objs, fail_listing=False, fail_get=()):
        self.objects, self.fail_listing, self.fail_get = objs, fail_listing, set(fail_get)

    def list_names(self, prefix):
        if self.fail_listing:
            raise R.ListingFailed("unreachable")
        return sorted(n for n in self.objects if n.startswith(prefix))

    def get(self, name):
        if name in self.fail_get:
            raise ConnectionError("reset")
        return self.objects[name]


class FakeDb:
    """Holds the entities that exist; the three functions remove them like the real ones."""

    def __init__(self, *present, intents=(), profile_version=None):
        self.present = {(e.entity_type, e.entity_id) for e in present}
        self.intent_rows, self.calls = list(intents), []
        self.profile_version = profile_version  # the restored profile's version, for 'superseded'

    def lock(self):
        return True

    def intents(self):
        return self.intent_rows

    def _remove(self, kind, ident):
        self.calls.append((kind, ident))
        if (kind, ident) in self.present:
            self.present.discard((kind, ident))
            return "deleted"
        return "absent"

    def apply(self, entity_type, entity_id, user_id):
        return self._remove(entity_type, entity_id)

    def apply_profile(self, user_id, intent_version):
        if self.profile_version is not None and self.profile_version > intent_version:
            self.calls.append(("profile-versioned", user_id))
            return "superseded"
        self.calls.append(("profile-versioned", user_id))
        return "deleted" if self.present.discard(("profile", user_id)) is None else "absent"

    def apply_restored_profile(self, user_id):
        return self._remove("profile", user_id)

    def exists(self, entity_type, entity_id):
        return (entity_type, entity_id) in self.present


def intent_of(e, created_at, version=None):
    return RS.Intent(e.entry_id, e.entity_type, e.entity_id, e.user_id, created_at, version)


def go(objs, db, *, dry_run=False, reader=None):
    return RS.run(reader or FakeReader(objs), db, KEYS, T, dry_run=dry_run, now=lambda: NOW)


# ---------------------------------------------------------------- window and formats

def test_v1_and_v2_entries_in_the_window_are_applied_and_the_run_closes():
    item, photo, user = (entry(T + timedelta(hours=n), kind, version=1) for n, kind in enumerate(("item", "photo", "user")))
    profile = entry(T + timedelta(hours=5), "profile", version=2)
    db = FakeDb(item, photo, user, profile)
    report = go(objects(item, photo, user, profile), db)
    assert report.applied["deleted"] == 4 and not report.blocked and RS.exit_code(report) == 0
    assert db.present == set()


def test_l9_the_margin_is_15_minutes_before_the_restore_point():
    inside = entry(T - timedelta(minutes=15))
    outside = entry(T - timedelta(minutes=15, seconds=1))
    db = FakeDb(inside, outside)
    report = go(objects(inside, outside), db)
    assert report.window_entries == 1 and ("item", inside.entity_id) not in db.present
    assert ("item", outside.entity_id) in db.present  # no intent, so it is not this run's business


def test_a_restored_profile_is_deleted_without_a_version_comparison():
    profile = entry(T + timedelta(minutes=1), "profile", version=2)
    db = FakeDb(profile, profile_version=99)
    report = go(objects(profile), db)
    assert report.applied["deleted"] == 1 and db.calls == [("profile", profile.entity_id)]


def test_an_invalid_entry_is_reported_and_left_out_while_the_valid_ones_apply():
    good = entry(T + timedelta(hours=1))
    bad = entry(T + timedelta(hours=2))
    forged = bad.to_json().replace(bad.entity_id.encode(), str(uuid.uuid4()).encode())
    db = FakeDb(good, bad)
    report = go({**objects(good), bad.object_name: forged}, db)
    assert len(report.invalid) == 1 and report.applied["deleted"] == 1
    assert ("item", bad.entity_id) in db.present  # left alone, and has no intent so no block
    assert RS.exit_code(report) == 1


def test_a_future_entry_is_invalid():
    future = entry(NOW + R.FUTURE_TOLERANCE + timedelta(minutes=1))
    report = go(objects(future), FakeDb(future))
    assert len(report.invalid) == 1 and report.applied["deleted"] == 0


@pytest.mark.parametrize("offset", [timedelta(microseconds=1), timedelta(days=2)])
@pytest.mark.parametrize("dry_run", [False, True])
def test_future_restore_point_is_refused_before_any_access(offset, dry_run):
    class NoAccess:
        def __getattr__(self, name):
            pytest.fail(f"unexpected access to {name}")

    with pytest.raises(R.Refused, match="restore point.*future"):
        RS.run(NoAccess(), NoAccess(), KEYS, NOW + offset, dry_run=dry_run, now=lambda: NOW)


def test_restore_point_equal_to_now_is_accepted():
    point = NOW.astimezone(timezone(timedelta(hours=2)))
    report = RS.run(FakeReader({}), FakeDb(), KEYS, point, now=lambda: NOW)
    assert RS.exit_code(report) == RS.EXIT_OK
    assert report.restore_point == NOW


def test_cli_refuses_future_restore_point_before_configuration_or_connection(monkeypatch, caplog):
    def unexpected():
        pytest.fail("configuration must not be read")

    monkeypatch.setattr(RS, "load_config", unexpected)
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert RS.main(["--restore-point", future]) == RS.EXIT_REFUSED
    assert "restore point cannot be in the future" in caplog.text


# ---------------------------------------------------------------- intents of every type and age

@pytest.mark.parametrize("kind", ["item", "photo", "user", "profile"])
def test_an_old_intent_is_resolved_through_its_entry_whatever_the_type(kind):
    old = entry(T - timedelta(days=20), kind, version=2 if kind == "profile" else 1)
    db = FakeDb(old, intents=[intent_of(old, T - timedelta(days=20), 3)])
    report = go(objects(old), db)
    assert report.resolved == 1 and report.window_entries == 0
    assert report.applied["deleted"] == 1 and not report.blocked
    assert db.present == set()


def test_an_old_profile_intent_keeps_a_newer_profile_but_does_not_block():
    old = entry(T - timedelta(days=3), "profile", version=2)
    db = FakeDb(old, intents=[intent_of(old, T - timedelta(days=3), 3)], profile_version=5)
    report = go(objects(old), db)
    assert report.applied["superseded"] == 1 and not report.blocked and ("profile", old.entity_id) in db.present


def test_the_entry_is_searched_on_the_adjacent_days_of_created_at():
    e = entry(T - timedelta(days=10) + timedelta(hours=23, minutes=59))
    created = e.object_name and datetime(2026, 11, 22, 0, 1, tzinfo=timezone.utc)  # the next day, after a clock skew
    report = go(objects(e), FakeDb(e, intents=[intent_of(e, created)]))
    assert report.resolved == 1


@pytest.mark.parametrize("day_offset", [-1, 0, 1])
def test_local_reader_resolves_old_intent_on_each_candidate_day(tmp_path, day_offset):
    created = T - timedelta(days=20)
    e = entry(created + timedelta(days=day_offset))
    path = tmp_path.joinpath(*e.object_name.split("/"))
    path.parent.mkdir(parents=True)
    path.write_bytes(e.to_json())
    # A same-prefix filename must not be read or treated as the requested object.
    path.with_name(path.name + ".extra").write_bytes(b"not an entry")
    db = FakeDb(e, intents=[intent_of(e, created)])
    report = go({}, db, reader=R.LocalLedgerReader(str(tmp_path)))
    assert report.resolved == 1 and report.invalid == []
    assert report.applied["deleted"] == 1 and RS.exit_code(report) == RS.EXIT_OK


def test_local_reader_does_not_resolve_an_intent_from_a_similar_filename(tmp_path):
    created = T - timedelta(days=20)
    e = entry(created)
    path = tmp_path.joinpath(*e.object_name.split("/"))
    path.parent.mkdir(parents=True)
    path.with_name(path.name + ".extra").write_bytes(e.to_json())
    db = FakeDb(e, intents=[intent_of(e, created)])
    report = go({}, db, reader=R.LocalLedgerReader(str(tmp_path)))
    assert report.unresolved == [e.entry_id] and report.invalid == []
    assert db.calls == [] and RS.exit_code(report) == RS.EXIT_BLOCKED


@pytest.mark.parametrize("damage", ["missing", "other_user", "other_entity", "other_type", "bad_signature"])
def test_an_intent_with_no_matching_valid_entry_blocks_and_is_listed(damage):
    e = entry(T - timedelta(days=5))
    intent = intent_of(e, T - timedelta(days=5))
    objs = objects(e)
    if damage == "missing":
        objs = {}
    elif damage == "other_user":
        intent = RS.Intent(e.entry_id, "item", e.entity_id, str(uuid.uuid4()), intent.created_at, None)
    elif damage == "other_entity":
        intent = RS.Intent(e.entry_id, "item", str(uuid.uuid4()), e.user_id, intent.created_at, None)
    elif damage == "other_type":
        intent = RS.Intent(e.entry_id, "photo", e.entity_id, e.user_id, intent.created_at, None)
    else:
        objs = {e.object_name: e.to_json().replace(b"item", b"user")}
    good = entry(T + timedelta(hours=1))
    db = FakeDb(good, e, intents=[intent])
    report = go({**objs, **objects(good)}, db)
    assert report.unresolved == [e.entry_id] and report.blocked and RS.exit_code(report) == 5
    assert report.applied["deleted"] == 1  # the valid entry is still applied


def test_every_unresolved_intent_is_listed_not_only_the_first():
    a, b = entry(T - timedelta(days=5)), entry(T - timedelta(days=6), "photo")
    db = FakeDb(intents=[intent_of(a, T - timedelta(days=5)), intent_of(b, T - timedelta(days=6))])
    assert sorted(go({}, db).unresolved) == sorted([a.entry_id, b.entry_id])


# ---------------------------------------------------------------- L12, closure, idempotence, dry run

def test_l12_an_unreachable_container_stops_everything_before_a_change():
    e = entry(T + timedelta(hours=1))
    db = FakeDb(e)
    report = go(objects(e), db, reader=FakeReader(objects(e), fail_listing=True))
    assert report.read_failed and RS.exit_code(report) == 2 and db.calls == [] and ("item", e.entity_id) in db.present


def test_l12_an_unreadable_object_stops_everything_before_a_change():
    e = entry(T + timedelta(hours=1))
    db = FakeDb(e)
    report = go(objects(e), db, reader=FakeReader(objects(e), fail_get=[e.object_name]))
    assert report.read_failed and db.calls == []


def test_the_closure_check_blocks_an_entity_that_is_still_there():
    e = entry(T + timedelta(hours=1))
    db = FakeDb(e)
    db.apply = lambda *args: "deleted"  # a function that claims success and removes nothing
    report = go(objects(e), db)
    assert report.remaining == [e.entry_id] and RS.exit_code(report) == 5


def test_a_failing_function_blocks_and_the_others_still_run():
    a, b = entry(T + timedelta(hours=1)), entry(T + timedelta(hours=2))
    db = FakeDb(a, b)
    original = db.apply

    def apply(kind, entity, user):
        if entity == a.entity_id:
            raise RuntimeError("timeout")
        return original(kind, entity, user)

    db.apply = apply
    report = go(objects(a, b), db)
    assert report.errors == [a.entry_id] and ("item", b.entity_id) not in db.present and RS.exit_code(report) == 5


def test_a_second_run_changes_nothing_and_closes():
    e, p = entry(T + timedelta(hours=1)), entry(T + timedelta(hours=2), "profile", version=2)
    db = FakeDb(e, p)
    first = go(objects(e, p), db)
    second = go(objects(e, p), db)
    assert first.applied["deleted"] == 2
    assert second.applied == {"deleted": 0, "absent": 2, "superseded": 0} and not second.blocked


def test_a_dry_run_calls_no_function_and_changes_nothing():
    e = entry(T + timedelta(hours=1))
    old = entry(T - timedelta(days=4), "photo")
    db = FakeDb(e, old, intents=[intent_of(old, T - timedelta(days=4))])
    report = go(objects(e, old), db, dry_run=True)
    assert db.calls == [] and report.would_apply == 2 and db.present == {("item", e.entity_id), ("photo", old.entity_id)}


def test_a_dry_run_still_reports_unresolved_intents():
    e = entry(T - timedelta(days=4))
    assert go({}, FakeDb(intents=[intent_of(e, T - timedelta(days=4))]), dry_run=True).unresolved == [e.entry_id]


def test_the_summary_has_no_user_or_entity_ids():
    e = entry(T + timedelta(hours=1))
    assert e.entity_id not in go(objects(e), FakeDb(e)).summary() and e.user_id not in go(objects(e), FakeDb(e)).summary()


# ---------------------------------------------------------------- configuration

URL = "postgresql+psycopg://dolab_restorer@db.example/dolab"


def test_the_signing_key_must_not_reach_the_restore():
    with pytest.raises(R.Refused, match="SIGNING_KEY"):
        RS.load_config({"DOLAB_ENV": "test", "DOLAB_RESTORER_DATABASE_URL": URL,
                        "DOLAB_LEDGER_SIGNING_KEY": ledger.TEST_SEEDS["test-1"]})


@pytest.mark.parametrize("url", [None, "sqlite:///x.db"])
def test_the_restore_needs_the_restorer_database_url(url):
    values = {"DOLAB_ENV": "test"}
    if url:
        values["DOLAB_RESTORER_DATABASE_URL"] = url
    with pytest.raises(R.Refused):
        RS.load_config(values)


def test_the_restore_point_needs_a_time_zone():
    assert RS.parse_restore_point("2026-12-01T09:30:00Z") == T
    with pytest.raises(Exception):
        RS.parse_restore_point("2026-12-01T09:30:00")
