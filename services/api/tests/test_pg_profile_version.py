"""A profile write that waits on the user's row lock is checked again on the committed row
(READ COMMITTED; docs/proposals/profile-deletion-ledger-v2.md, section 3). Deterministic: one
request pauses while it holds the user's row, the other is started, PostgreSQL shows it waiting on
that backend (pg_blocking_pids), then the first goes on."""
import threading

import pytest

from app import profile_version
from tests.profiles import save_profile
from tests.test_pg_deleter_functions import db_client  # noqa: F401 (fixture)
from tests.test_pg_file_deletions import backend_pid, blocked_by, in_thread
from tests.test_pg_roles import ADMIN_URL, connect, scratch_db, value  # noqa: F401 (scratch_db: fixture)

pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="needs PostgreSQL (DOLAB_TEST_PG_ADMIN_URL)")

FULL = {"height_cm": 175.0, "weight_kg": 70.0, "usual_size": "L", "body_shape": "rectangle", "face_shape": "oval"}


def pause_after(monkeypatch, name: str):
    """Pause a request right after profile_version.<name> returns: it holds the user's row then."""
    real = getattr(profile_version, name)
    holding, go_on, pids = threading.Event(), threading.Event(), []

    def paused(db, *args):
        result = real(db, *args)
        pids.append(backend_pid(db))
        holding.set()
        assert go_on.wait(20)
        return result

    monkeypatch.setattr(profile_version, name, paused)
    return holding, go_on, pids


def test_a_write_from_before_a_deletion_waits_for_it_then_is_refused(db_client, signup, monkeypatch):  # noqa: F811
    headers = signup()
    user_id = db_client.get("/me", headers=headers).json()["id"]
    before = save_profile(db_client, headers, FULL)["version"]  # "0.1", held by another tab
    holding, go_on, pids = pause_after(monkeypatch, "delete_profile")
    deleting, gone = in_thread(lambda: db_client.delete("/me/profile", headers=headers))
    assert holding.wait(20)  # the deletion holds the user's row, not committed yet
    monkeypatch.undo()  # the write below is not paused
    writing, put = in_thread(lambda: db_client.put("/me/profile", json={**FULL, "base_version": before},
                                                   headers=headers))
    assert blocked_by(pids[-1])  # the write waits on the deletion's lock
    go_on.set()
    deleting.join(30)
    writing.join(30)
    assert gone["value"].status_code == 204, gone
    assert put["value"].status_code == 409, put  # re-checked on the committed row: refused
    assert put["value"].json()["detail"] == {"code": "profile_version_conflict", "version": "0.3"}
    with connect() as admin:  # no profile came back after the deletion
        assert value(admin, "SELECT count(*) FROM dolab.profiles WHERE user_id = %s", user_id) == 0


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
    command.downgrade(config, "0007_file_deletion_queue")  # nothing handed out yet: allowed
    command.upgrade(config, "head")
    with connect(database=scratch_db) as admin:
        admin.execute("INSERT INTO dolab.users (id, email, password_hash, locale, timezone, account_type, token_version, "
                      "profile_version, created_at, updated_at) VALUES (gen_random_uuid()::text, 'v@example.com', 'x', "
                      "'ar', 'UTC', 'individual', 0, 3, now(), now())")
    with pytest.raises(Exception, match="refusing to downgrade 0008: 1 profile versions"):
        command.downgrade(config, "0007_file_deletion_queue")
    with connect(database=scratch_db) as admin:
        assert value(admin, "SELECT version_num FROM dolab.alembic_version") == "0008_profile_version"
        assert value(admin, "SELECT profile_version FROM dolab.users") == 3
