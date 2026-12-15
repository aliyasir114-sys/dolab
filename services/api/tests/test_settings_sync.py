"""The account's settings and their version (decision D-Q4), in the sync (P5), and the purge of old
deletion records (step D2b, notice #100)."""
import dataclasses
from datetime import timedelta

import pytest

from app import item_version, sync
from app.config import settings
from app.db import SessionLocal, engine
from app.jobs import tombstones as purge_job
from app.models import SettingsFieldChange, User
from tests.test_sync import new_item, pull, pull_all, user_id

pg_only = pytest.mark.skipif(engine.dialect.name != "postgresql", reason="needs PostgreSQL")


def patch_settings(client, headers, base, **fields):
    return client.patch("/me/settings", json={**fields, "base_version": base}, headers=headers)


def test_settings_start_at_version_1(client, signup):
    headers = signup()
    assert client.get("/me/settings", headers=headers).json() == {
        "locale": "ar", "timezone": "UTC", "unworn_days": 60, "country": None, "version": "0.1"}


def test_a_settings_change_needs_its_version(client, signup):
    headers = signup()
    refused = client.patch("/me/settings", json={"timezone": "Africa/Juba"}, headers=headers)
    assert refused.status_code == 428
    assert refused.json()["detail"] == {"code": "base_version_required"}
    unknown = patch_settings(client, headers, "0.7", timezone="Africa/Juba")
    assert unknown.status_code == 409
    assert unknown.json()["detail"] == {"code": "unknown_version", "version": "0.1"}


def test_two_devices_change_different_settings(client, signup):
    headers = signup()
    patch_settings(client, headers, "0.1", timezone="Africa/Juba")
    b = patch_settings(client, headers, "0.1", locale="en")
    assert b.status_code == 200
    assert b.json() == {"locale": "en", "timezone": "Africa/Juba", "unworn_days": 60, "country": None, "version": "0.3", "conflicts": []}


def test_the_same_setting_from_two_devices_the_last_wins_and_is_told(client, signup):
    headers = signup()
    patch_settings(client, headers, "0.1", timezone="Africa/Juba")
    b = patch_settings(client, headers, "0.1", timezone="Africa/Khartoum")
    assert b.json()["timezone"] == "Africa/Khartoum"
    assert b.json()["conflicts"] == [
        {"field": "timezone", "server_value_replaced": "Africa/Juba", "your_value": "Africa/Khartoum"}]


def test_the_website_change_without_a_version_is_recorded_and_seen_by_the_next_versioned_one(client, signup):
    headers = signup()
    assert client.patch("/me", json={"locale": "en"}, headers=headers).json()["locale"] == "en"
    assert client.get("/me/settings", headers=headers).json()["version"] == "0.2"
    b = patch_settings(client, headers, "0.1", locale="ar")
    assert [c["field"] for c in b.json()["conflicts"]] == ["locale"]
    with SessionLocal() as db:
        rows = db.query(SettingsFieldChange).filter(SettingsFieldChange.user_id == user_id(client, headers)).all()
        assert sorted((r.version, r.field) for r in rows) == [(2, "locale"), (3, "locale")]


def test_the_same_value_changes_nothing(client, signup):
    headers = signup()
    assert patch_settings(client, headers, "0.1", locale="ar").json()["version"] == "0.1"
    assert client.patch("/me", json={"locale": "ar"}, headers=headers).status_code == 200
    with SessionLocal() as db:
        assert db.get(User, user_id(client, headers)).change_seq == 0


def test_a_version_from_another_restore_generation_is_refused(client, signup, monkeypatch):
    headers = signup()
    monkeypatch.setattr(item_version, "settings", dataclasses.replace(settings, restore_generation=1))
    refused = patch_settings(client, headers, "0.1", locale="en")
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "stale_generation", "version": "1.1"}


def test_a_full_sync_carries_the_settings_even_unchanged(client, signup):
    headers = signup()
    new_item(client, headers)
    changes, cursor, _ = pull_all(client, headers, keep_settings=True)
    assert [(c["type"], c["seq"]) for c in changes] == [("settings", 0), ("item", 1)]
    assert changes[0]["settings"] == {"locale": "ar", "timezone": "UTC", "unworn_days": 60, "country": None, "version": "0.1"}
    assert pull(client, headers, cursor).json()["changes"] == []


def test_p5_a_settings_change_reaches_the_other_device(client, signup):
    headers = signup()
    _, cursor, _ = pull_all(client, headers)
    patch_settings(client, headers, "0.1", timezone="Africa/Juba")
    changes, _, _ = pull_all(client, headers, cursor, keep_settings=True)
    assert [(c["type"], c["settings"]) for c in changes] == [
        ("settings", {"locale": "ar", "timezone": "Africa/Juba", "unworn_days": 60, "country": None, "version": "0.2"})]


def test_deleting_the_account_removes_the_settings_records(client, signup):
    headers = signup()
    patch_settings(client, headers, "0.1", timezone="Africa/Juba")
    assert client.delete("/me", headers=headers).status_code == 204
    with SessionLocal() as db:
        assert db.query(SettingsFieldChange).count() == 0


# ---------------------------------------------------------------- the purge of old deletion records

def test_the_job_refuses_without_its_database_or_with_the_apis_secrets():
    assert purge_job.main([], env={}) == 2
    assert purge_job.main([], env={"DOLAB_RECONCILER_DATABASE_URL": "sqlite:///x.db"}) == 2
    assert purge_job.main([], env={"DOLAB_RECONCILER_DATABASE_URL": "postgresql://h/d",
                                   "DOLAB_JWT_SECRET": "x"}) == 2


def _age_records(user: str, days: int) -> None:
    from tests.test_pg_roles import connect

    with connect() as admin:
        admin.execute("UPDATE dolab.tombstones SET deleted_at = now() - %s WHERE user_id = %s",
                      (timedelta(days=days), user))


def _reconciler_url() -> str:
    from dbtools import expected_acl as E
    from tests.test_pg_roles import _conninfo

    return _conninfo(E.RECONCILER)


@pg_only
def test_old_records_are_purged_the_floor_raised_and_an_old_cursor_resyncs(client, signup):
    from tests.test_pg_roles import connect, value

    headers = signup()
    _, cursor, _ = pull_all(client, headers)  # at 0
    first, second = new_item(client, headers, "a"), new_item(client, headers, "b")  # 1, 2
    client.delete(f"/items/{first}", headers=headers)  # record at 3
    me = user_id(client, headers)
    _age_records(me, 91)
    client.delete(f"/items/{second}", headers=headers)  # record at 4, recent: kept
    env = {"DOLAB_RECONCILER_DATABASE_URL": _reconciler_url()}
    assert purge_job.purge(env["DOLAB_RECONCILER_DATABASE_URL"], dry_run=True) == 1
    assert purge_job.main([], env=env) == 0
    with connect() as admin:
        assert value(admin, "SELECT tombstone_floor FROM dolab.users WHERE id = %s", me) == 3
        assert value(admin, "SELECT count(*) FROM dolab.tombstones WHERE user_id = %s", me) == 1
        assert value(admin, "SELECT counts->>'purged' FROM dolab.audit_log WHERE action = 'sync.purge_tombstones' "
                            "ORDER BY at DESC LIMIT 1") == "1"
    gone = pull(client, headers, cursor)  # from 0, below the floor
    assert gone.status_code == 410
    assert pull(client, headers, sync.make_cursor(3)).status_code == 200  # at the floor: nothing missed
    assert purge_job.main([], env=env) == 0  # again: nothing more, the floor stays
    with connect() as admin:
        assert value(admin, "SELECT tombstone_floor FROM dolab.users WHERE id = %s", me) == 3


@pg_only
def test_only_the_reconciler_may_purge():
    from dbtools import expected_acl as E
    from tests.test_pg_roles import connect, denied

    with connect(E.APP) as conn:
        assert denied(conn, "SELECT dolab.purge_tombstones(true)")
    with connect(E.RECONCILER) as conn:
        assert denied(conn, "DELETE FROM dolab.tombstones")
