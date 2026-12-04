"""A profile write that waits on the user's row lock is checked again on the committed row
(READ COMMITTED; docs/proposals/profile-deletion-ledger-v2.md, section 3). Deterministic: one
request pauses while it holds the user's row, the other is started, PostgreSQL shows it waiting on
that backend (pg_blocking_pids), then the first goes on."""
import logging
import threading
import uuid
from datetime import datetime, timedelta, timezone

import psycopg
import pytest

from app import profile_version
from tests.profiles import save_profile
from tests.test_pg_deleter_functions import db_client  # noqa: F401 (fixture)
from tests.test_pg_file_deletions import backend_pid, blocked_by, in_thread
from tests.test_pg_roles import ADMIN_URL, connect, scratch_db, value  # noqa: F401 (scratch_db: fixture)

pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="needs PostgreSQL (DOLAB_TEST_PG_ADMIN_URL)")

FULL = {"height_cm": 175.0, "weight_kg": 70.0, "usual_size": "L", "body_shape": "rectangle", "face_shape": "oval"}


_PAUSED: list[threading.Event] = []


@pytest.fixture(autouse=True)
def _release_paused_requests():
    """A test that fails while a request is paused must not leave it paused: its thread would
    keep the user's row and its connection, and the run would hang (PR #87's PostgreSQL job)."""
    yield
    while _PAUSED:
        _PAUSED.pop().set()


def pause_after(monkeypatch, name: str, module=profile_version):
    """Pause a request right after <module>.<name> returns (by default a profile_version step,
    which holds the user's row then). Released at the latest when the test ends."""
    real = getattr(module, name)
    holding, go_on, pids = threading.Event(), threading.Event(), []
    _PAUSED.append(go_on)

    def paused(*args):
        result = real(*args)
        if args and hasattr(args[0], "execute"):
            pids.append(backend_pid(args[0]))
        holding.set()
        assert go_on.wait(20)
        return result

    monkeypatch.setattr(module, name, paused)
    return holding, go_on, pids


def test_a_write_from_before_a_deletion_waits_for_it_then_is_refused(db_client, signup, monkeypatch):  # noqa: F811
    # Request C: DELETE /me/profile first raises the version and records its intent, in a
    # transaction of its own. A write based on the version from before waits for that
    # transaction, then is refused on the committed counter.
    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    before = save_profile(db_client, headers, FULL)["version"]  # "0.1", held by another tab
    holding, go_on, pids = pause_after(monkeypatch, "raise_version")
    deleting, gone = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)  # the intent transaction holds the user's row, not committed yet
    monkeypatch.undo()  # the write below is not paused
    writing, put = in_thread(lambda: db_client.put("/me/profile", json={**FULL, "base_version": before},
                                                   headers=headers))
    assert blocked_by(pids[-1])  # the write waits on the deletion's lock
    go_on.set()
    deleting.join(30)
    writing.join(30)
    assert gone["value"].status_code == 204, gone
    assert put["value"].status_code == 409, put  # re-checked on the committed row: refused
    detail = put["value"].json()["detail"]
    assert detail["code"] == "profile_version_conflict" and detail["version"] in ("0.2", "0.3")
    with connect() as admin:  # no profile came back after the deletion
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0


def test_a_write_on_the_latest_version_is_refused_while_the_deletion_is_pending(db_client, signup, monkeypatch):  # noqa: F811
    # Design, section 3: once the intent is confirmed, even a write based on the newest version
    # is refused with 409 profile_deletion_pending until the deletion is complete.
    from app import deletion

    headers = signup()
    save_profile(db_client, headers, FULL)
    holding, go_on, _ = pause_after(monkeypatch, "_confirm_intent", module=deletion)
    deleting, gone = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)  # intent confirmed; the profile is not deleted yet
    monkeypatch.undo()
    latest = db_client.get("/me/profile", headers=headers).json()
    assert latest["version"] == "0.2" and latest["height_cm"] == 175.0
    refused = db_client.put("/me/profile", json={**FULL, "base_version": latest["version"]}, headers=headers)
    assert refused.status_code == 409, refused.text
    assert refused.json()["detail"] == {"code": "profile_deletion_pending"}
    go_on.set()
    deleting.join(30)
    assert gone["value"].status_code == 204, gone
    after = db_client.get("/me/profile", headers=headers).json()
    assert after["height_cm"] is None
    saved = db_client.put("/me/profile", json={**FULL, "base_version": after["version"]}, headers=headers)
    assert saved.status_code == 200, saved.text  # complete: a new profile is accepted


def test_of_two_writes_on_the_same_version_one_wins_and_the_other_is_refused(db_client, signup, monkeypatch):  # noqa: F811
    headers = signup()
    base = save_profile(db_client, headers, FULL)["version"]
    holding, go_on, pids = pause_after(monkeypatch, "take_if_unchanged")
    first, one = in_thread(lambda: db_client.put("/me/profile", json={"height_cm": 160, "base_version": base},
                                                 headers=headers))
    assert holding.wait(20)
    monkeypatch.undo()
    second, two = in_thread(lambda: db_client.put("/me/profile", json={"height_cm": 150, "base_version": base},
                                                  headers=headers))
    assert blocked_by(pids[-1])
    go_on.set()
    first.join(30)
    second.join(30)
    assert one["value"].status_code == 200 and one["value"].json()["version"] == "0.2"
    assert two["value"].status_code == 409, two
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] == 160.0


def test_a_read_never_pairs_old_fields_with_a_newer_version(db_client, signup):  # noqa: F811
    # Review of #81: the fields and the version were read in two statements, so a write between
    # them paired old fields with the new version; saving those fields back would then overwrite
    # that write without a conflict. Here a write is made right after the read's statement ran
    # (its results are already fetched on PostgreSQL); the read must stay consistent.
    from sqlalchemy import event

    from app.db import engine

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # height 175 at "0.1"
    fired: list[str] = []

    def write_in_between(conn, cursor, statement, parameters, context, executemany):
        if fired or "dolab.profiles" not in statement or not statement.lstrip().upper().startswith("SELECT"):
            return
        fired.append(statement)
        with connect() as admin:  # another request's accepted write
            admin.execute("UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = %s", (user_id,))
            admin.execute("UPDATE dolab.profiles SET height_cm = 150, version = 2 WHERE user_id = %s", (user_id,))

    event.listen(engine, "after_cursor_execute", write_in_between)
    try:
        got = db_client.get("/me/profile", headers=headers).json()
    finally:
        event.remove(engine, "after_cursor_execute", write_in_between)
    assert fired
    assert (got["height_cm"], got["version"]) == (175.0, "0.1")  # one snapshot: before the write
    # Saving those fields back is refused, so the later write is not overwritten.
    stale = db_client.put("/me/profile", json={**FULL, "base_version": got["version"]}, headers=headers)
    assert stale.status_code == 409
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] == 150.0


def test_the_downgrade_refuses_while_versions_are_in_use(scratch_db, monkeypatch):
    # Review of #81: dropping the counters would hand the same versions out again after an upgrade.
    from alembic import command

    from tests.test_pg_roles import _alembic

    config = _alembic(scratch_db, monkeypatch)
    command.upgrade(config, "head")
    command.downgrade(config, "0007_file_deletion_queue")  # no account yet: allowed
    command.upgrade(config, "head")
    with connect(database=scratch_db) as admin:
        # An account at "0.0" (handed out by a GET, nothing written) is enough to refuse: after a
        # downgrade an older server could write its profile, and an upgrade would make "0.0" match
        # that different profile (second review of #81).
        admin.execute("INSERT INTO dolab.users (id, email, password_hash, locale, timezone, account_type, token_version, "
                      "profile_version, created_at, updated_at) VALUES (gen_random_uuid()::text, 'v@example.com', 'x', "
                      "'ar', 'UTC', 'individual', 0, 0, now(), now())")
    with pytest.raises(Exception, match="refusing to downgrade 0008: 1 accounts may hold profile versions"):
        command.downgrade(config, "0007_file_deletion_queue")
    with connect(database=scratch_db) as admin:
        assert value(admin, "SELECT version_num FROM dolab.alembic_version") == "0010_profile_deletion_ledger"
        assert value(admin, "SELECT profile_version FROM dolab.users") == 0
        assert value(admin, "SELECT count(*) FROM pg_trigger WHERE tgname = 'profiles_require_version'") == 1


# ------------------------------------------------------------------ an older API instance (rolling deploy)

def old_instance(sql: str, *params):
    """A write as an API instance from before migration 0008 makes it: as dolab_app, with no
    base_version and without touching any version column."""
    from tests.test_pg_roles import E

    with connect(E.APP) as app:
        app.execute(sql, params)


OLD_WRITES = {
    "update": "UPDATE dolab.profiles SET height_cm = 150 WHERE user_id = %s",
    "insert": "INSERT INTO dolab.profiles (user_id, height_cm, updated_at) VALUES (%s, 150, now())",
    "delete": "DELETE FROM dolab.profiles WHERE user_id = %s",
}


@pytest.mark.parametrize("kind", sorted(OLD_WRITES))
def test_an_older_api_instance_cannot_write_unseen(db_client, signup, kind):  # noqa: F811
    # Reviews of #81: during a rolling deploy an older instance writes profiles without the
    # version. The trigger refuses that write, so nothing changes under a new client's version.
    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    if kind != "insert":
        save_profile(db_client, headers, FULL)
    seen = db_client.get("/me/profile", headers=headers).json()
    with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState, match="without a version"):
        old_instance(OLD_WRITES[kind], user_id)
    assert db_client.get("/me/profile", headers=headers).json() == seen
    saved = db_client.put("/me/profile", json={**FULL, "base_version": seen["version"]}, headers=headers)
    assert saved.status_code == 200, saved.text


COPYING_WRITES = {
    # Fourth review of #81: stamp the counter's current value, nothing else.
    "copy only": [],
    # Fifth review: write another column of the user's row first (xmin would have passed).
    "after another column": ["UPDATE dolab.users SET updated_at = now() WHERE id = %(u)s"],
    # Or set the stamp itself: the trigger on users overwrites it.
    "forged stamp": ["UPDATE dolab.users SET profile_version_raised_in = pg_current_xact_id() WHERE id = %(u)s"],
}


@pytest.mark.parametrize("before", sorted(COPYING_WRITES))
def test_a_direct_write_that_does_not_raise_the_counter_is_refused(db_client, signup, before):  # noqa: F811
    # The counter is ahead of the row (here raised by hand, as a deletion request or a restore can
    # leave it). A writer that stamps the row with the counter's current value without raising it
    # in its transaction would change the profile under a version already handed out ("0.2").
    from tests.test_pg_roles import E

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # row and counter at 1
    with connect() as admin:
        admin.execute("UPDATE dolab.users SET profile_version = 2 WHERE id = %s", (user_id,))
    seen = db_client.get("/me/profile", headers=headers).json()
    assert seen["version"] == "0.2"
    with connect(E.APP, autocommit=False) as app:
        for statement in COPYING_WRITES[before]:
            app.execute(statement, {"u": user_id})
        assert value(app, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id) == 2
        with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState, match="not raised in this transaction"):
            app.execute("UPDATE dolab.profiles SET height_cm = 150, version = 2 WHERE user_id = %s", (user_id,))
        app.rollback()
    with connect(E.APP) as app, pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState, match="without a version"):
        app.execute("UPDATE dolab.profiles SET height_cm = 150, version = 1 WHERE user_id = %s", (user_id,))
    assert db_client.get("/me/profile", headers=headers).json() == seen
    saved = db_client.put("/me/profile", json={**FULL, "base_version": seen["version"]}, headers=headers)
    assert saved.status_code == 200, saved.text  # "0.2" was still the version: nothing changed under it


@pytest.mark.parametrize("savepoint", [False, True])
def test_a_direct_write_that_raises_the_counter_in_its_transaction_is_seen(db_client, signup, savepoint):  # noqa: F811
    # The guarantee the trigger gives (comment in migration 0008): a write it accepts raised the
    # counter next to it, so a version handed out before it gets 409.
    from tests.test_pg_roles import E

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    seen = db_client.get("/me/profile", headers=headers).json()["version"]
    with connect(E.APP, autocommit=False) as app:
        if savepoint:
            app.execute("SAVEPOINT profile_write")
        version = value(app, "UPDATE dolab.users SET profile_version = profile_version + 1 WHERE id = %s "
                             "RETURNING profile_version", user_id)
        if savepoint:
            app.execute("RELEASE SAVEPOINT profile_write")
        app.execute("UPDATE dolab.users SET profile_version = profile_version, updated_at = now() WHERE id = %s",
                    (user_id,))
        app.execute("UPDATE dolab.profiles SET height_cm = 150, version = %s WHERE user_id = %s", (version, user_id))
        app.commit()
    stale = db_client.put("/me/profile", json={**FULL, "base_version": seen}, headers=headers)
    assert stale.status_code == 409, stale.text


@pytest.mark.parametrize("role", ["app", "deleter"])
@pytest.mark.parametrize("has_profile", [False, True])
def test_an_operating_role_cannot_raise_then_lower_the_counter(db_client, signup, role, has_profile):  # noqa: F811
    from tests.test_pg_roles import E

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    if has_profile:
        save_profile(db_client, headers, FULL)  # row version 1
    with connect() as admin:
        admin.execute("UPDATE dolab.users SET profile_version = 2 WHERE id = %s", (user_id,))
    seen = db_client.get("/me/profile", headers=headers).json()
    assert seen["version"] == "0.2"

    login = E.APP if role == "app" else E.DEPLOY
    with connect(login, autocommit=False) as writer:
        if role == "deleter":
            writer.execute(f"SET ROLE {E.DELETER}")
        writer.execute("UPDATE dolab.users SET profile_version = 3 WHERE id = %s", (user_id,))
        with pytest.raises(psycopg.errors.CheckViolation, match="profile version cannot decrease"):
            writer.execute("UPDATE dolab.users SET profile_version = 2 WHERE id = %s", (user_id,))
        writer.rollback()
        if role == "deleter":
            writer.execute(f"SET ROLE {E.DELETER}")
        with pytest.raises(psycopg.errors.CheckViolation, match="profile version cannot decrease"):
            writer.execute("UPDATE dolab.users SET profile_version = 1 WHERE id = %s", (user_id,))
        writer.rollback()

    assert db_client.get("/me/profile", headers=headers).json() == seen
    saved = db_client.put("/me/profile", json={**FULL, "base_version": seen["version"]}, headers=headers)
    assert saved.status_code == 200 and saved.json()["version"] == "0.3"


def test_the_schema_owner_can_restore_an_older_counter(db_client, signup):  # noqa: F811
    from tests.test_pg_roles import E

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    with connect() as admin:
        admin.execute("UPDATE dolab.users SET profile_version = 2 WHERE id = %s", (user_id,))
    with connect(E.DEPLOY, autocommit=False) as restore:
        restore.execute(f"SET ROLE {E.OWNER}")
        restore.execute("UPDATE dolab.users SET profile_version = 1 WHERE id = %s", (user_id,))
        restore.commit()
    with connect() as admin:
        assert value(admin, "SELECT profile_version FROM dolab.users WHERE id = %s", user_id) == 1


def test_an_older_write_does_not_wait_for_a_save_holding_the_users_row(db_client, signup, monkeypatch):  # noqa: F811
    # Third review of #81: when the trigger raised the counter for an older write, that write
    # locked the profile row, then waited for the user's row, which a current PUT holds while it
    # waits for the profile row: a deadlock. The trigger now only reads the counter, so the older
    # write fails at once while the PUT holds the user's row, and the PUT then completes.
    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    base = db_client.get("/me/profile", headers=headers).json()["version"]
    real = profile_version.take_if_unchanged
    holding, go_on, pids = threading.Event(), threading.Event(), []
    _PAUSED.append(go_on)

    def take_then_pause(db, *args):
        taken = real(db, *args)
        pids.append(backend_pid(db))
        holding.set()  # the user's row is locked by the conditional UPDATE, not committed yet
        assert go_on.wait(20)
        return taken

    monkeypatch.setattr(profile_version, "take_if_unchanged", take_then_pause)
    saving, saved = in_thread(lambda: db_client.put("/me/profile", json={**FULL, "height_cm": 180,
                                                                         "base_version": base}, headers=headers))
    assert holding.wait(20)
    from tests.test_pg_roles import E

    with connect(E.APP) as app:
        app.execute("SET lock_timeout = '10s'")  # a wait would end in LockNotAvailable, not this
        with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState):
            app.execute(OLD_WRITES["update"], (user_id,))
    go_on.set()
    saving.join(30)
    assert saved["value"].status_code == 200, saved
    assert saved["value"].json()["height_cm"] == 180.0


def test_the_current_apis_own_writes_raise_the_version_once(db_client, signup):  # noqa: F811
    # The trigger leaves alone a write that took the version itself.
    headers = signup()
    assert save_profile(db_client, headers, FULL)["version"] == "0.1"
    assert save_profile(db_client, headers, {"height_cm": 160})["version"] == "0.2"
    assert db_client.delete("/me/profile", headers=headers).status_code == 204
    assert db_client.get("/me/profile", headers=headers).json()["version"] == "0.4"  # request + deletion


def test_a_profile_deletion_waiting_on_an_account_deletion_gets_404(db_client, signup, monkeypatch):  # noqa: F811
    # Second review of #81: the account deletion holds the user's row; the profile deletion waits,
    # then finds no account: 404, not 500.
    from app import deletion

    headers = signup()
    save_profile(db_client, headers, FULL)
    real = deletion.apply_deletion
    holding, go_on, pids = threading.Event(), threading.Event(), []
    _PAUSED.append(go_on)

    def apply_then_pause(db, *args):
        keys = real(db, *args)
        pids.append(backend_pid(db))
        holding.set()  # the account deletion holds the user's row FOR UPDATE, not committed yet
        assert go_on.wait(20)
        return keys

    monkeypatch.setattr(deletion, "apply_deletion", apply_then_pause)
    gone_thread, gone = in_thread(lambda: db_client.delete("/me", headers=headers))
    assert holding.wait(20)
    monkeypatch.undo()
    clearing, cleared = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert blocked_by(pids[-1])
    go_on.set()
    gone_thread.join(30)
    clearing.join(30)
    assert gone["value"].status_code == 204, gone
    assert cleared["value"].status_code == 404, cleared


# ------------------------------------------------------------------ request C: the deletion through the ledger

def _intents(user_id: str) -> list[tuple]:
    with connect() as admin:
        return admin.execute("SELECT entry_id, profile_version, confirmed_at IS NOT NULL FROM dolab.deletion_intents "
                             "WHERE user_id = %s AND entity_type = 'profile' ORDER BY created_at",
                             (user_id,)).fetchall()


def test_two_deletions_at_once_both_complete_and_leave_nothing(db_client, signup, monkeypatch, caplog):  # noqa: F811
    caplog.set_level(logging.INFO, logger="dolab")
    # Design, section 6: two concurrent deletions; the later-bound one deletes, the earlier one
    # then finds nothing left ('absent'). Both answer 204 and no intent remains.
    from app import deletion

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # 0.1
    holding, go_on, _ = pause_after(monkeypatch, "_confirm_intent", module=deletion)
    first, one = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)  # bound to 2, confirmed, profile still there
    monkeypatch.undo()
    assert db_client.delete("/me/profile", headers=headers).status_code == 204  # bound to 3: deletes
    go_on.set()
    first.join(30)
    assert one["value"].status_code == 204, one
    assert _intents(user_id) == []
    with connect() as admin:
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0
    outcomes = [r.getMessage().rsplit(": ", 1)[1] for r in caplog.records
                if r.getMessage().startswith("profile deletion ") and " bound to version " in r.getMessage()]
    assert outcomes == ["deleted", "absent"]  # never 'superseded'


def test_a_second_deletion_that_fails_in_the_ledger_does_not_keep_the_profile(db_client, signup, monkeypatch):  # noqa: F811
    from app import deletion, ledger_store
    from tests.test_deletion_ledger import Down

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    holding, go_on, _ = pause_after(monkeypatch, "_confirm_intent", module=deletion)
    first, one = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)
    monkeypatch.undo()
    real_writer = ledger_store.writer
    monkeypatch.setattr(ledger_store, "writer", Down())
    assert db_client.delete("/me/profile", headers=headers).status_code == 503
    monkeypatch.setattr(ledger_store, "writer", real_writer)
    go_on.set()
    first.join(30)
    assert one["value"].status_code == 204, one  # the first deletion still completes
    assert _intents(user_id) == []
    with connect() as admin:
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0


def test_an_account_deletion_waits_for_a_profile_deletion_then_completes(db_client, signup, monkeypatch):  # noqa: F811
    # The reverse of test_a_profile_deletion_waiting_on_an_account_deletion_gets_404: the profile
    # deletion holds the user's row in its last step; the account deletion waits, no deadlock.
    headers = signup()
    save_profile(db_client, headers, FULL)
    holding, go_on, pids = pause_after(monkeypatch, "delete_profile")
    clearing, cleared = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)
    monkeypatch.undo()
    leaving, gone = in_thread(lambda: db_client.delete("/me", headers=headers))
    assert blocked_by(pids[-1])
    go_on.set()
    clearing.join(30)
    leaving.join(30)
    assert cleared["value"].status_code == 204, cleared
    assert gone["value"].status_code == 204, gone


def test_the_residual_case_a_write_after_the_minute_is_kept_and_the_entry_is_superseded(db_client, signup, monkeypatch):  # noqa: F811
    # Design, section 3, the known residual case: the server dies after the ledger confirmed the
    # entry and before it confirmed the intent. A write is refused for a minute, accepted after,
    # and the reconciliation then leaves that write alone ('superseded').
    from app import clock, deletion
    from tests.test_pg_deleter_functions import reconcile

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # 0.1

    def dies(_entry_id):
        raise RuntimeError("server died after the ledger confirmed")

    monkeypatch.setattr(deletion, "_confirm_intent", dies)
    with pytest.raises(RuntimeError):
        db_client.delete("/me/profile", headers=headers)
    monkeypatch.undo()
    [(entry_id, bound_to, confirmed)] = _intents(user_id)
    assert (bound_to, confirmed) == (2, False)
    body = {"height_cm": 150, "base_version": "0.2"}
    refused = db_client.put("/me/profile", json=body, headers=headers)
    assert refused.status_code == 409 and refused.json()["detail"] == {"code": "profile_deletion_pending"}
    later = clock.now() + timedelta(minutes=1, seconds=1)
    monkeypatch.setattr(clock, "now", lambda: later)
    assert db_client.put("/me/profile", json=body, headers=headers).status_code == 200  # the row is at 3
    assert reconcile(entry_id, "profile", user_id, user_id) == "superseded"
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] == 150.0
    assert _intents(user_id) == []


@pytest.mark.parametrize("age, outcome", [(timedelta(days=30) - timedelta(minutes=1), "deleted"),
                                          (timedelta(days=30) + timedelta(minutes=1), "no_intent")])
def test_the_30_day_window_for_a_profile_intent(db_client, signup, age, outcome):  # noqa: F811
    from tests.test_pg_deleter_functions import intent, reconcile

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # row and counter at 1
    with connect() as admin:  # what the intent's transaction did: the counter at 2
        admin.execute("UPDATE dolab.users SET profile_version = 2 WHERE id = %s", (user_id,))
    entry = intent("profile", user_id, user_id, age=age, profile_version=2)
    assert reconcile(entry, "profile", user_id, user_id) == outcome


def test_the_api_role_may_change_confirmed_at_and_no_other_column_of_an_intent(db_client, signup):  # noqa: F811
    # Migration 0010: UPDATE (confirmed_at) for dolab_app, approved by Ali; no wider right.
    from tests.test_pg_deleter_functions import intent
    from tests.test_pg_roles import E

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    entry = intent("profile", user_id, user_id, profile_version=1)
    with connect(E.APP) as app:
        app.execute("UPDATE dolab.deletion_intents SET confirmed_at = now() WHERE entry_id = %s", (entry,))
    for column, new in (("created_at", "now()"), ("profile_version", "5"), ("entity_id", "entity_id"),
                        ("user_id", "user_id"), ("entity_type", "'item'"), ("entry_id", "entry_id")):
        with connect(E.APP) as app, pytest.raises(psycopg.errors.InsufficientPrivilege):
            app.execute(f"UPDATE dolab.deletion_intents SET {column} = {new} WHERE entry_id = %s", (entry,))
    assert _intents(user_id)[0][1:] == (1, True)


def test_reconcile_compares_the_row_version_not_the_users_counter(db_client, signup):  # noqa: F811
    # Independent review: a counter above the intent's version (a later raise, e.g. a second
    # request) must not turn the deletion into 'superseded'; only a profile ROW written after the
    # intent may. Row 1 <= intent 2 < counter 3: deleted, also in the dry run.
    from tests.test_pg_deleter_functions import intent, reconcile

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # row and counter at 1
    with connect() as admin:
        admin.execute("UPDATE dolab.users SET profile_version = 3 WHERE id = %s", (user_id,))
    entry = intent("profile", user_id, user_id, profile_version=2)
    assert reconcile(entry, "profile", user_id, user_id, dry_run=True) == "would_delete"
    assert reconcile(entry, "profile", user_id, user_id) == "deleted"
    with connect() as admin:
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0


# ------------------------------------------------------------------ second review of #90 (Ali's decisions)

def _stuck_confirmed_intent(db_client, headers, monkeypatch) -> None:
    """A profile deletion whose last step failed: its intent is confirmed, the profile remains."""
    from app import profile_version as pv

    def fails(db, *args):
        raise RuntimeError("connection lost in step 4")

    monkeypatch.setattr(pv, "delete_profile", fails)
    with pytest.raises(RuntimeError):
        db_client.delete("/me/profile", headers=headers)
    monkeypatch.undo()


def test_a_later_deletion_clears_an_earlier_stuck_intent_of_the_same_user_only(db_client, signup, monkeypatch):  # noqa: F811
    stuck, other = signup("stuck@example.com"), signup("other@example.com")
    stuck_id = db_client.get("/me", headers=stuck).json()["id"]
    other_id = db_client.get("/me", headers=other).json()["id"]
    save_profile(db_client, stuck, FULL)
    save_profile(db_client, other, FULL)
    _stuck_confirmed_intent(db_client, stuck, monkeypatch)
    _stuck_confirmed_intent(db_client, other, monkeypatch)
    # Confirmed in the ledger and in the database; only the last step failed.
    assert [row[1:] for row in _intents(stuck_id)] == [(2, True)]
    latest = db_client.get("/me/profile", headers=stuck).json()
    blocked = db_client.put("/me/profile", json={**FULL, "base_version": latest["version"]}, headers=stuck)
    assert blocked.status_code == 409 and blocked.json()["detail"] == {"code": "profile_deletion_pending"}

    assert db_client.delete("/me/profile", headers=stuck).status_code == 204  # bound to 3: covers 2
    assert _intents(stuck_id) == []
    after = db_client.get("/me/profile", headers=stuck).json()
    assert after["height_cm"] is None
    assert db_client.put("/me/profile", json={**FULL, "base_version": after["version"]},
                         headers=stuck).status_code == 200  # no longer refused
    # Isolation: the other user's stuck intent and profile are untouched.
    assert [row[1:] for row in _intents(other_id)] == [(2, True)]
    assert db_client.get("/me/profile", headers=other).json()["height_cm"] == 175.0


def test_a_deletion_does_not_clear_a_later_intent_bound_above_it(db_client, signup, monkeypatch):  # noqa: F811
    # While deletion A (bound to 2) waits after confirming, deletion B (bound to 3) records its
    # intent and pauses after confirming. A completes: it removes intents bound to 2 or lower only;
    # B's stays until B completes.
    from app import deletion

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    a_holding, a_go, _ = pause_after(monkeypatch, "_confirm_intent", module=deletion)
    a_thread, a = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert a_holding.wait(20)
    monkeypatch.undo()
    b_holding, b_go, _ = pause_after(monkeypatch, "_confirm_intent", module=deletion)
    b_thread, b = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert b_holding.wait(20)
    monkeypatch.undo()
    assert sorted(row[1] for row in _intents(user_id)) == [2, 3]
    a_go.set()
    a_thread.join(30)
    assert a["value"].status_code == 204, a
    assert [row[1:] for row in _intents(user_id)] == [(3, True)]  # B's intent stays
    b_go.set()
    b_thread.join(30)
    assert b["value"].status_code == 204, b
    assert _intents(user_id) == []


def test_a_confirmation_that_keeps_failing_answers_503_and_deletes_nothing(db_client, signup, monkeypatch):  # noqa: F811
    from sqlalchemy.exc import OperationalError

    from app import deletion

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    calls = []

    def flaky(entry_id):
        calls.append(entry_id)
        raise OperationalError("UPDATE", {}, Exception("connection reset"))

    monkeypatch.setattr(deletion, "_confirm_intent_once", flaky)
    monkeypatch.setattr(deletion, "CONFIRM_BACKOFF_SECONDS", 0)
    gone = db_client.delete("/me/profile", headers=headers)
    assert gone.status_code == 503 and gone.headers["retry-after"] == "30"
    assert len(calls) == deletion.CONFIRM_TRIES
    [(entry_id, bound_to, confirmed)] = _intents(user_id)  # kept, unconfirmed: the entry stands
    assert (bound_to, confirmed) == (2, False)
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] == 175.0  # nothing deleted
    monkeypatch.undo()
    assert db_client.delete("/me/profile", headers=headers).status_code == 204  # a retry covers it
    assert _intents(user_id) == []


def test_a_confirmation_that_fails_once_is_retried_and_the_deletion_completes(db_client, signup, monkeypatch):  # noqa: F811
    from sqlalchemy.exc import OperationalError

    from app import deletion

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    real, calls = deletion._confirm_intent_once, []

    def once_then_works(entry_id):
        calls.append(entry_id)
        if len(calls) == 1:
            raise OperationalError("UPDATE", {}, Exception("connection reset"))
        return real(entry_id)

    monkeypatch.setattr(deletion, "_confirm_intent_once", once_then_works)
    monkeypatch.setattr(deletion, "CONFIRM_BACKOFF_SECONDS", 0)
    assert db_client.delete("/me/profile", headers=headers).status_code == 204
    assert len(calls) == 2 and _intents(user_id) == []
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] is None


def test_the_0010_downgrade_refuses_while_a_profile_deletion_is_pending(scratch_db, monkeypatch):
    from alembic import command

    from tests.test_pg_roles import _alembic

    def grants(admin) -> set:
        """Column privileges of the API and deleter roles on the two columns 0010 grants on."""
        return {tuple(r) for r in admin.execute(
            "SELECT x.grantee::regrole::text, x.privilege_type, a.attname FROM pg_attribute a, aclexplode(a.attacl) x "
            "WHERE a.attrelid = 'dolab.deletion_intents'::regclass AND a.attname IN ('confirmed_at', 'profile_version') "
            "AND x.grantee::regrole::text IN ('dolab_app', 'dolab_deleter')").fetchall()}

    def refused(match: str, intents: int, version: int) -> None:  # noqa: E306
        with pytest.raises(Exception, match=match):
            command.downgrade(config, "0009_restorer")
        with connect(database=scratch_db) as admin:  # nothing changed: fix forward
            assert value(admin, "SELECT version_num FROM dolab.alembic_version") == "0010_profile_deletion_ledger"
            assert grants(admin) == approved
            assert value(admin, "SELECT count(*) FROM dolab.deletion_intents") == intents
            assert value(admin, "SELECT profile_version FROM dolab.users") == version

    approved = {("dolab_app", "UPDATE", "confirmed_at"), ("dolab_deleter", "SELECT", "profile_version")}
    insert = ("INSERT INTO dolab.deletion_intents (entry_id, entity_type, entity_id, user_id, created_at, "
              "profile_version, confirmed_at) VALUES (gen_random_uuid(), %s, %s, %s, now(), %s, %s)")
    config = _alembic(scratch_db, monkeypatch)
    command.upgrade(config, "head")
    with connect(database=scratch_db) as admin:
        # Intents of other types do not refuse.
        user = value(admin, "INSERT INTO dolab.users (id, email, password_hash, locale, timezone, account_type, "
                            "token_version, profile_version, created_at, updated_at) VALUES (gen_random_uuid()::text, "
                            "'d@example.com', 'x', 'ar', 'UTC', 'individual', 0, 0, now(), now()) RETURNING id")
        admin.execute(insert, ("item", str(uuid.uuid4()), user, None, datetime.now(timezone.utc)))
        admin.execute(insert, ("photo", str(uuid.uuid4()), user, None, None))
        assert grants(admin) == approved
    command.downgrade(config, "0009_restorer")  # allowed
    with connect(database=scratch_db) as admin:
        assert grants(admin) == set()  # both 0010 privileges revoked
        assert value(admin, "SELECT count(*) FROM dolab.deletion_intents") == 2  # nothing removed
    command.upgrade(config, "head")
    # Profile versions alone do not refuse (Ali, option A): an account that saved or deleted a
    # profile, with no profile intent left.
    with connect(database=scratch_db) as admin:
        admin.execute("UPDATE dolab.users SET profile_version = 2")
    command.downgrade(config, "0009_restorer")
    with connect(database=scratch_db) as admin:
        assert grants(admin) == set() and value(admin, "SELECT profile_version FROM dolab.users") == 2
    command.upgrade(config, "head")
    # A pending profile deletion, unconfirmed then confirmed (Copilot's review of 7d2bd0e).
    for confirmed, count in ((None, 1), (datetime.now(timezone.utc), 2)):
        with connect(database=scratch_db) as admin:
            admin.execute(insert, ("profile", user, user, 2, confirmed))
        refused(f"refusing to downgrade 0010: {count} profile deletions are not complete", 2 + count, 2)

def test_a_deletion_settled_before_its_confirmation_stops_there(db_client, signup, monkeypatch):  # noqa: F811
    # Ali's decision on #86 (Copilot's review of #90): the confirmation updates one row, or the
    # intent was settled elsewhere. Here the reconciliation completes the deletion from the entry
    # between the ledger write and the confirmation: the confirmation finds no row, puts nothing
    # back, and the request stops (204) without a second deletion.
    from app import deletion, ledger_store
    from tests.test_pg_deleter_functions import reconcile

    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)
    real_write, written = ledger_store.write_entry, []

    def write_then_reconcile(writer, entry):
        real_write(writer, entry)
        written.append(entry.entry_id)
        assert reconcile(entry.entry_id, "profile", user_id, user_id) == "deleted"

    monkeypatch.setattr(ledger_store, "write_entry", write_then_reconcile)
    calls = []
    real_delete = profile_version.delete_profile
    monkeypatch.setattr(profile_version, "delete_profile", lambda *a: calls.append(a) or real_delete(*a))
    assert db_client.delete("/me/profile", headers=headers).status_code == 204
    assert calls == []  # step 4 skipped
    assert _intents(user_id) == []  # not put back
    assert db_client.get("/me/profile", headers=headers).json()["height_cm"] is None
    assert reconcile(written[0], "profile", user_id, user_id) == "already_done"


def test_the_restore_reader_applies_an_entry_the_writer_made(db_client, signup, monkeypatch, tmp_path):  # noqa: F811
    # Design, section 6 (Copilot's review of #90): a v2 profile entry written by DELETE
    # /me/profile is read and applied by the restore reader (request R) to a database restored
    # from before the deletion.
    import json

    from app import ledger, ledger_store, restore as RS
    from app.jobs.reconcile import LocalLedgerReader
    from tests.test_pg_roles import _conninfo
    from tests.test_restore import KEYS

    monkeypatch.setattr(ledger_store, "writer", ledger_store.LocalLedger(str(tmp_path)))
    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    save_profile(db_client, headers, FULL)  # row and counter at 1: the backup
    restore_point = datetime.now(timezone.utc) - timedelta(minutes=1)
    assert db_client.delete("/me/profile", headers=headers).status_code == 204
    [path] = [p for p in tmp_path.rglob("*") if p.is_file()]
    body = json.loads(path.read_bytes())
    assert body["v"] == 2 and body["entity_type"] == "profile" and body["entity_id"] == user_id
    with connect() as admin:  # the database as restored from the backup taken before the deletion
        admin.execute("INSERT INTO dolab.profiles (user_id, height_cm, version, updated_at) VALUES (%s, 175, 1, now())",
                      (user_id,))
        admin.execute("UPDATE dolab.users SET profile_version = 1 WHERE id = %s", (user_id,))
    db = RS.PgDatabase(_conninfo("dolab_restorer").replace("postgresql://", "postgresql+psycopg://", 1))
    try:
        report = RS.run(LocalLedgerReader(str(tmp_path)), db, KEYS, restore_point)
    finally:
        db.close()
    assert not report.blocked and RS.exit_code(report) == 0, report
    with connect() as admin:
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0
    assert ledger.WRITE_VERSION == 2
