"""The profile's durable version (migration 0008; docs/proposals/profile-deletion-ledger-v2.md,
sections 3 and 4; notice #79, request B). Runs on SQLite and on PostgreSQL (where the deletion is
dolab.apply_profile_deletion). The waits on PostgreSQL row locks are in test_pg_profile_version.py."""
import dataclasses
import os
import subprocess
import sys

import pytest
from sqlalchemy import select

from app import profile_version
from app.config import settings
from app.db import SessionLocal
from app.models import Profile, User
from tests.profiles import save_profile
from tests.test_storage import API_DIR, _strict_storage

FULL = {"height_cm": 175.0, "weight_kg": 70.0, "usual_size": "L", "body_shape": "rectangle", "face_shape": "oval"}


def me(client, headers) -> str:
    return client.get("/me", headers=headers).json()["id"]


def stored(user_id: str) -> tuple[int, int | None]:
    """(users.profile_version, profiles.version or None)."""
    with SessionLocal() as db:
        return (db.scalar(select(User.profile_version).where(User.id == user_id)),
                db.scalar(select(Profile.version).where(Profile.user_id == user_id)))


def put(client, headers, base, **fields):
    return client.put("/me/profile", json={**fields, "base_version": base}, headers=headers)


# ------------------------------------------------------------------ the contract

def test_a_new_account_has_an_empty_profile_at_version_0(client, signup):
    headers = signup()
    assert client.get("/me/profile", headers=headers).json() == {
        "height_cm": None, "weight_kg": None, "usual_size": None, "body_shape": None, "face_shape": None,
        "version": "0.0"}


def test_a_write_with_the_current_version_is_accepted_and_raises_it(client, signup):
    headers = signup()
    saved = put(client, headers, "0.0", **FULL)
    assert saved.status_code == 200
    assert saved.json() == {**FULL, "version": "0.1"}
    assert stored(me(client, headers)) == (1, 1)  # the row keeps the version of its write
    assert put(client, headers, "0.1", height_cm=180).json()["version"] == "0.2"


def test_a_write_replaces_the_whole_profile(client, signup):
    # The profile deletion relies on it: a later write leaves nothing of the earlier one.
    headers = signup()
    save_profile(client, headers, FULL)
    after = save_profile(client, headers, {"height_cm": 160})
    assert after == {"height_cm": 160.0, "weight_kg": None, "usual_size": None, "body_shape": None,
                     "face_shape": None, "version": "0.2"}


def test_a_write_based_on_an_old_version_is_refused_with_409_and_changes_nothing(client, signup):
    headers = signup()
    save_profile(client, headers, FULL)  # 0.1
    refused = put(client, headers, "0.0", height_cm=150)
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "profile_version_conflict", "version": "0.1"}
    assert client.get("/me/profile", headers=headers).json() == {**FULL, "version": "0.1"}
    assert stored(me(client, headers)) == (1, 1)


@pytest.mark.parametrize("base", [None, "", "1", "0.", ".1", "0.1.2", "00.1", "0.01", "-1.0", "0.-1", "a.b", " 0.1",
                                  "0.1 ", "1e3.0", "0.1234567890123456789", "1234567890.0"])
def test_a_missing_or_malformed_version_is_refused_with_422(client, signup, base):
    headers = signup()
    body = {"height_cm": 170} if base is None else {"height_cm": 170, "base_version": base}
    assert client.put("/me/profile", json=body, headers=headers).status_code == 422
    assert stored(me(client, headers)) == (0, None)


def test_a_version_from_another_restore_generation_is_refused(client, signup, monkeypatch):
    headers = signup()
    save_profile(client, headers, FULL)  # "0.1"
    # The same database after a restore: the deploy raises the generation (proposal 5.3).
    monkeypatch.setattr(profile_version, "settings", dataclasses.replace(settings, restore_generation=1))
    assert client.get("/me/profile", headers=headers).json()["version"] == "1.1"
    refused = put(client, headers, "0.1", height_cm=150)  # counter matches, generation does not
    assert refused.status_code == 409
    assert refused.json()["detail"] == {"code": "profile_version_conflict", "version": "1.1"}
    assert put(client, headers, "1.1", height_cm=150).json()["version"] == "1.2"


def test_restoring_the_same_backup_twice_still_refuses_a_version_from_after_the_first(client, signup, monkeypatch):
    # Proposal 5.3 (review of ec0597f): a fixed jump of the counter would repeat itself; the
    # generation does not, because it does not come back with the database.
    headers = signup()
    user_id = me(client, headers)
    save_profile(client, headers, FULL)  # 0.1: the backup is taken here
    backup = stored(user_id)

    def restore(generation):
        with SessionLocal() as db:  # the database as in the backup
            db.query(User).filter(User.id == user_id).update({"profile_version": backup[0]})
            # A real restore loads rows without firing triggers; here, on PostgreSQL, rewriting
            # the row's version to the value it already has would count as an old-style write.
            db.query(Profile).filter(Profile.user_id == user_id, Profile.version != backup[1]) \
                .update({"version": backup[1]})
            db.commit()
        monkeypatch.setattr(profile_version, "settings", dataclasses.replace(settings, restore_generation=generation))

    restore(1)
    after_first = put(client, headers, "1.1", height_cm=150).json()["version"]  # "1.2", handed out
    assert after_first == "1.2"
    restore(2)  # the same backup again: the counter is 1 once more
    refused = put(client, headers, after_first, height_cm=140)
    assert refused.status_code == 409
    assert refused.json()["detail"]["version"] == "2.1"


# ------------------------------------------------------------------ deletion

def test_deleting_the_profile_raises_the_version_and_refuses_writes_based_on_before(client, signup):
    headers = signup()
    user_id = me(client, headers)
    save_profile(client, headers, FULL)  # 0.1
    assert client.delete("/me/profile", headers=headers).status_code == 204
    # Raised once for the request, once for the actual deletion (proposal, sections 2 and 4).
    assert client.get("/me/profile", headers=headers).json() == {
        "height_cm": None, "weight_kg": None, "usual_size": None, "body_shape": None, "face_shape": None,
        "version": "0.3"}
    assert stored(user_id) == (3, None)  # kept after the row is gone
    refused = put(client, headers, "0.1", **FULL)
    assert refused.status_code == 409 and stored(user_id) == (3, None)  # the old content does not come back
    assert put(client, headers, "0.3", height_cm=150).json()["version"] == "0.4"  # a new profile


def test_deleting_a_missing_profile_still_raises_the_version(client, signup):
    headers = signup()
    assert client.delete("/me/profile", headers=headers).status_code == 204
    assert client.get("/me/profile", headers=headers).json()["version"] == "0.2"


def test_the_version_goes_with_the_account(client, signup):
    headers = signup()
    user_id = me(client, headers)
    save_profile(client, headers, FULL)
    assert client.delete("/me", headers=headers).status_code == 204
    with SessionLocal() as db:
        assert db.get(User, user_id) is None and db.get(Profile, user_id) is None


# ------------------------------------------------------------------ the deletion function

def setup_profile(client, signup, row_version: int, user_version: int) -> str:
    headers = signup()
    user_id = me(client, headers)
    save_profile(client, headers, FULL)  # the row is at version 1
    with SessionLocal() as db:
        # The row first: on PostgreSQL an UPDATE that leaves version unchanged is an old-style
        # write, which the trigger answers by raising the counter (migration 0008).
        if row_version != 1:
            db.query(Profile).filter(Profile.user_id == user_id).update({"version": row_version})
        db.query(User).filter(User.id == user_id).update({"profile_version": user_version})
        db.commit()
    return user_id


@pytest.mark.parametrize("row_version, intent_version, outcome, after", [
    (3, 3, "deleted", (6, None)),     # written at the intent's version
    (2, 3, "deleted", (6, None)),     # written before it
    (4, 3, "superseded", (5, 4)),     # written after the deletion was asked for: left alone
])
def test_the_deletion_is_bound_to_the_version_of_its_request(client, signup, row_version, intent_version, outcome, after):
    user_id = setup_profile(client, signup, row_version, user_version=5)
    with SessionLocal() as db:
        assert profile_version.delete_profile(db, user_id, intent_version) == outcome
        db.commit()
    assert stored(user_id) == after  # raised only when it deleted


def test_two_deletions_of_the_same_profile_delete_it_once(client, signup):
    # Review of d396047, point 1: the first is not "superseded" by the second's request.
    user_id = setup_profile(client, signup, row_version=1, user_version=3)  # two requests: 2 and 3
    with SessionLocal() as db:
        assert profile_version.delete_profile(db, user_id, 2) == "deleted"
        assert profile_version.delete_profile(db, user_id, 3) == "absent"
        db.commit()
    assert stored(user_id) == (5, None)


def test_the_deletion_of_a_profile_whose_account_is_gone_is_absent(client):
    with SessionLocal() as db:
        assert profile_version.delete_profile(db, "6f1d7e2a-3b4c-4d5e-8f9a-0b1c2d3e4f50", 7) == "absent"


# ------------------------------------------------------------------ the setting

def _load(env: dict[str, str]) -> subprocess.CompletedProcess:
    full = {k: v for k, v in os.environ.items() if not k.startswith("DOLAB_")}
    full.update(env)
    code = "from app.config import settings as s; print(s.environment, s.restore_generation)"
    return subprocess.run([sys.executable, "-c", code], cwd=API_DIR, env=full, capture_output=True, text=True)


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_staging_and_production_need_the_restore_generation(environment):
    strict = _strict_storage(environment)
    missing = _load({k: v for k, v in strict.items() if k != "DOLAB_RESTORE_GENERATION"})
    assert missing.returncode != 0
    assert f"DOLAB_RESTORE_GENERATION must be set in {environment}" in missing.stderr
    good = _load({**strict, "DOLAB_RESTORE_GENERATION": "3"})
    assert good.returncode == 0, good.stderr
    assert good.stdout.split() == [environment, "3"]


@pytest.mark.parametrize("value", ["-1", "1.0", "01", "x", "1000000000"])
def test_the_restore_generation_must_be_a_whole_number(value):
    result = _load({"DOLAB_ENV": "test", "DOLAB_RESTORE_GENERATION": value})
    assert result.returncode != 0
    assert "DOLAB_RESTORE_GENERATION must be a whole number" in result.stderr


def test_development_and_tests_default_to_generation_0():
    result = _load({"DOLAB_ENV": "test"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["test", "0"]


# ------------------------------------------------------------------ the account goes meanwhile

@pytest.mark.parametrize("request_", ["delete", "put", "get"])
def test_an_account_deleted_after_sign_in_gets_404_not_500(client, signup, monkeypatch, request_):
    # Review of #81: raise_version found no user row and the deletion function got NULL (500).
    # The account is deleted (through the API) right before the profile's first statement.
    from app.routers import auth as auth_route

    headers = signup()
    save_profile(client, headers, FULL)
    target = {"delete": (profile_version, "raise_version"), "put": (profile_version, "take_if_unchanged"),
              "get": (auth_route, "_profile_out")}[request_]
    real = getattr(*target)

    def account_deleted_first(db, *args):
        assert client.delete("/me", headers=headers).status_code == 204
        return real(db, *args)

    monkeypatch.setattr(*target, account_deleted_first)
    response = {"delete": lambda: client.delete("/me/profile", headers=headers),
                "put": lambda: put(client, headers, "0.1", height_cm=150),
                "get": lambda: client.get("/me/profile", headers=headers)}[request_]()
    assert response.status_code == 404, response.text
