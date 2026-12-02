"""The restore reader on PostgreSQL (notice #83, request R; proposal section 6: L3, L8, L9, L10, L12).

PostgreSQL only: connects as the real dolab_restorer role, and as the database owner to read state
and to hold locks. The ledger is an in-memory reader (the S3 reader is in test_restore_minio.py).
"""
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from tests.profiles import save_profile
from tests.test_pg_deleter_functions import APPLY, APPLY_PROFILE, RECONCILE, db_client, intent, wardrobe  # noqa: F401
from tests.test_pg_file_deletions import backend_pid, blocked_by, in_thread  # noqa: F401
from tests.test_pg_roles import ADMIN_URL, PRIVILEGES, _conninfo, connect, denied, rows, value
from tests.test_restore import FakeReader, KEYS, SIGNER, objects

pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="needs PostgreSQL (DOLAB_TEST_PG_ADMIN_URL)")

if ADMIN_URL:
    from app import ledger, restore as RS

RESTORED = "dolab.apply_restored_profile_deletion(uuid)"
ROLE = "dolab_restorer"
NOW = datetime.now(timezone.utc)
T = NOW - timedelta(hours=1)


def signed(entity_type, entity_id, user_id, at=None, entry_id=None, version=1):
    return ledger.make_entry(SIGNER, "test-1", entity_type, entity_id, user_id, at or NOW - timedelta(minutes=5),
                             entry_id, environment="test", version=version)


def restore(*entries, dry_run=False, reader=None, restore_point=T):
    db = RS.PgDatabase(_conninfo(ROLE).replace("postgresql://", "postgresql+psycopg://", 1))
    try:
        return RS.run(reader or FakeReader(objects(*entries)), db, KEYS, restore_point, dry_run=dry_run)
    finally:
        db.close()


def exists(sql, *params):
    with connect() as admin:
        return value(admin, sql, *params)


# ---------------------------------------------------------------- ACL negative tests

def test_the_restorer_has_no_write_right_on_any_table_and_no_membership():
    with connect() as admin:
        for (table,) in rows(admin, "SELECT tablename FROM pg_tables WHERE schemaname = 'dolab'"):
            for privilege in set(PRIVILEGES) - {"SELECT"}:
                assert value(admin, "SELECT has_table_privilege(%s, %s, %s)", ROLE, f"dolab.{table}", privilege) is False
            assert value(admin, "SELECT has_table_privilege(%s, %s, 'SELECT')", ROLE, f"dolab.{table}") is False
            for column_privilege in ("INSERT", "UPDATE", "REFERENCES"):
                assert value(admin, "SELECT has_any_column_privilege(%s, %s, %s)", ROLE, f"dolab.{table}",
                             column_privilege) is False
        assert rows(admin, "SELECT 1 FROM pg_auth_members WHERE member = %s::regrole", ROLE) == []
        attributes = rows(admin, "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolconnlimit "
                                 "FROM pg_roles WHERE rolname = %s", ROLE)[0]
        assert attributes == (True, False, False, False, False, 2)


def test_the_restorer_cannot_write_switch_or_create():
    with connect(ROLE) as conn:
        for statement in ("INSERT INTO dolab.users DEFAULT VALUES", "UPDATE dolab.users SET profile_version = 0",
                          "DELETE FROM dolab.profiles", "DELETE FROM dolab.deletion_intents",
                          "TRUNCATE dolab.items", "SELECT email FROM dolab.users",
                          "SELECT * FROM dolab.pending_file_deletions", "SELECT * FROM dolab.audit_log",
                          "SELECT * FROM dolab.profiles", "CREATE TABLE dolab.x (i int)"):
            assert denied(conn, statement), statement
        for role in ("dolab_deleter", "dolab_schema_owner", "dolab_app"):
            assert denied(conn, f"SET ROLE {role}")


def test_the_restorer_may_run_three_functions_only():
    with connect() as admin:
        for function in (APPLY, APPLY_PROFILE, RESTORED):
            assert value(admin, "SELECT has_function_privilege(%s, %s::regprocedure, 'EXECUTE')", ROLE, function) is True
        others = rows(admin, "SELECT p.oid::regprocedure::text FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
                             "WHERE n.nspname = 'dolab' AND p.prosecdef")
        allowed = {"dolab.apply_deletion(text,uuid,uuid)", "dolab.apply_profile_deletion(uuid,bigint)", RESTORED}
        for (function,) in others:
            granted = value(admin, "SELECT has_function_privilege(%s, %s::regprocedure, 'EXECUTE')", ROLE, function)
            assert granted == (function in allowed), function


def test_the_restoration_function_is_a_locked_down_security_definer():
    with connect() as admin:
        owner, definer, config = rows(admin, "SELECT pg_get_userbyid(proowner), prosecdef, proconfig FROM pg_proc "
                                             "WHERE oid = %s::regprocedure", RESTORED)[0]
        assert owner == "dolab_deleter" and definer is True and config == ["search_path=pg_catalog, dolab"]
        for role in ("public", "dolab_app", "dolab_reconciler", "dolab_file_cleaner"):
            assert value(admin, "SELECT has_function_privilege(%s, %s::regprocedure, 'EXECUTE')", role, RESTORED) is False


def test_the_restorer_cannot_connect_as_another_role_and_the_check_refuses_it():
    with pytest.raises(Exception):
        RS.PgDatabase(_conninfo("dolab_app").replace("postgresql://", "postgresql+psycopg://", 1))


# ---------------------------------------------------------------- L8: the restore scenario

def test_l8_a_restored_database_gets_the_later_deletions_applied_and_closes(db_client, signup):
    client = db_client
    headers, user_id, item_id, photo_id = wardrobe(client, signup)
    other_headers = signup("kept@example.com")
    other_user = client.get("/me", headers=other_headers).json()["id"]
    save_profile(client, other_headers, {"height_cm": 170})
    old_item = None
    # The snapshot is "now": everything below happens as if after it. One deletion also has an old intent.
    from tests.test_photos import new_item
    old_item = new_item(client, other_headers)
    old_entry = signed("item", old_item, other_user, at=NOW - timedelta(days=40), version=1)
    with connect() as admin:
        admin.execute("INSERT INTO dolab.deletion_intents (entry_id, entity_type, entity_id, user_id, created_at) "
                      "VALUES (%s, 'item', %s, %s, %s)", (old_entry.entry_id, old_item, other_user, NOW - timedelta(days=40)))
        before = value(admin, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id)
    entries = [signed("photo", photo_id, user_id), signed("item", item_id, user_id), signed("profile", user_id, user_id, version=2),
               old_entry]
    report = restore(*entries)
    assert not report.blocked and sum(report.applied.values()) == 4 and RS.exit_code(report) == 0
    assert report.applied["superseded"] == 0 and report.applied["deleted"] >= 3  # a photo goes with its item, in either order
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.item_photos WHERE id = %s)", photo_id)
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)", item_id)
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)", old_item)
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)", user_id)
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)", other_user)
    assert exists("SELECT profile_version FROM dolab.users WHERE id = %s", user_id) == before + 1


def test_l10_a_second_run_changes_nothing_and_closes(db_client, signup):
    headers, user_id, item_id, _ = wardrobe(db_client, signup)
    entries = [signed("item", item_id, user_id), signed("profile", user_id, user_id, version=2)]
    first = restore(*entries)
    with connect() as admin:
        state = rows(admin, "SELECT id, profile_version FROM dolab.users ORDER BY id")
    second = restore(*entries)
    with connect() as admin:
        assert rows(admin, "SELECT id, profile_version FROM dolab.users ORDER BY id") == [
            (i, v + (1 if i == user_id else 0)) for i, v in state]  # only the profile call raises the counter
    assert first.applied["deleted"] == 2 and second.applied["deleted"] == 0 and second.applied["absent"] == 2
    assert not second.blocked


def test_the_profile_counter_rises_with_each_restoration_call(db_client, signup):
    headers, user_id, *_ = wardrobe(db_client, signup)
    with connect() as admin:
        before = value(admin, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id)
    with connect(ROLE) as conn:
        assert value(conn, f"SELECT {RESTORED.split('(')[0]}(%s::uuid)", user_id) == "deleted"
        assert value(conn, f"SELECT {RESTORED.split('(')[0]}(%s::uuid)", user_id) == "absent"
        assert value(conn, f"SELECT {RESTORED.split('(')[0]}(%s::uuid)", str(uuid.uuid4())) == "absent"
    assert exists("SELECT profile_version FROM dolab.users WHERE id = %s", user_id) == before + 2


def test_a_profile_intent_keeps_a_profile_written_after_it(db_client, signup):
    headers, user_id, *_ = wardrobe(db_client, signup)
    with connect() as admin:
        current = value(admin, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id)
        old = signed("profile", user_id, user_id, at=NOW - timedelta(days=30), version=2)
        admin.execute("INSERT INTO dolab.deletion_intents (entry_id, entity_type, entity_id, user_id, created_at, "
                      "profile_version) VALUES (%s, 'profile', %s, %s, %s, %s)",
                      (old.entry_id, user_id, user_id, NOW - timedelta(days=30), current - 1))
    report = restore(old)
    assert report.applied["superseded"] == 1 and not report.blocked
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)", user_id)


def test_l3_a_forged_entry_is_reported_and_excluded_while_the_good_one_applies(db_client, signup):
    headers, user_id, item_id, photo_id = wardrobe(db_client, signup)
    good = signed("photo", photo_id, user_id)
    forged = signed("item", item_id, user_id)
    objs = {**objects(good), forged.object_name: forged.to_json().replace(item_id.encode(), str(uuid.uuid4()).encode())}
    report = restore(reader=FakeReader(objs))
    assert len(report.invalid) == 1 and RS.exit_code(report) == 1
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)", item_id)
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.item_photos WHERE id = %s)", photo_id)


def test_an_unresolved_intent_blocks_the_run_and_changes_only_what_is_valid(db_client, signup):
    headers, user_id, item_id, photo_id = wardrobe(db_client, signup)
    orphan = intent("item", item_id, user_id, age=timedelta(days=9))
    report = restore(signed("photo", photo_id, user_id))
    assert report.unresolved == [orphan] and RS.exit_code(report) == 5
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)", item_id)


def test_l12_an_unreachable_ledger_changes_nothing(db_client, signup):
    headers, user_id, item_id, _ = wardrobe(db_client, signup)
    entry = signed("item", item_id, user_id)
    report = restore(entry, reader=FakeReader(objects(entry), fail_listing=True))
    assert report.read_failed and RS.exit_code(report) == 2
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.items WHERE id = %s)", item_id)


def test_a_dry_run_changes_nothing_on_the_database(db_client, signup):
    headers, user_id, item_id, _ = wardrobe(db_client, signup)
    with connect() as admin:
        before = rows(admin, "SELECT id, profile_version FROM dolab.users ORDER BY id")
        queued = value(admin, "SELECT count(*) FROM dolab.pending_file_deletions")
    report = restore(signed("item", item_id, user_id), signed("profile", user_id, user_id, version=2), dry_run=True)
    assert report.would_apply == 2
    with connect() as admin:
        assert rows(admin, "SELECT id, profile_version FROM dolab.users ORDER BY id") == before
        assert value(admin, "SELECT count(*) FROM dolab.pending_file_deletions") == queued
    assert exists("SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)", user_id)


def test_a_second_restore_run_cannot_start_while_one_holds_the_lock():
    first = RS.PgDatabase(_conninfo(ROLE).replace("postgresql://", "postgresql+psycopg://", 1))
    second = RS.PgDatabase(_conninfo(ROLE).replace("postgresql://", "postgresql+psycopg://", 1))
    try:
        assert first.lock() is True and second.lock() is False
    finally:
        first.close()
        second.close()


# ---------------------------------------------------------------- deterministic concurrency

def test_the_restoration_function_waits_for_the_user_row_lock_and_then_counts_right(db_client, signup):
    headers, user_id, *_ = wardrobe(db_client, signup)
    with connect() as admin:
        before = value(admin, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id)
    with connect(autocommit=False) as holder:
        holder.execute("SELECT id FROM dolab.users WHERE id = %s FOR UPDATE", (user_id,))
        holder_pid = value(holder, "SELECT pg_backend_pid()")

        def call():
            with connect(ROLE) as conn:
                return value(conn, "SELECT dolab.apply_restored_profile_deletion(%s::uuid)", user_id)

        thread, outcome = in_thread(call)
        assert blocked_by(holder_pid), "the function did not wait on the user row"
        assert thread.is_alive() and "value" not in outcome
        holder.execute("UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = %s", (user_id,))
        holder.commit()
    thread.join(10)
    assert outcome.get("value") == "deleted", outcome
    assert exists("SELECT profile_version FROM dolab.users WHERE id = %s", user_id) == before + 2
    assert not exists("SELECT EXISTS (SELECT 1 FROM dolab.profiles WHERE user_id = %s)", user_id)
