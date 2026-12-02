"""Writing the profile from the tests: read its version, then write with it (migration 0008)."""


def save_profile(client, headers, fields: dict) -> dict:
    version = client.get("/me/profile", headers=headers).json()["version"]
    saved = client.put("/me/profile", json={**fields, "base_version": version}, headers=headers)
    assert saved.status_code == 200, saved.text
    return saved.json()


def force_versions(user_id: str, user_version: int, row_version: int | None = None) -> None:
    """Put the counters in a given state, as a restore or an earlier history would leave them.

    On PostgreSQL the trigger of migration 0008 refuses a profile write that does not carry the
    user's current counter, so the row is stamped while the counter is at row_version, and the
    counter is set to user_version afterwards (a restore loads rows without firing triggers)."""
    from app.db import SessionLocal
    from app.models import Profile, User

    with SessionLocal() as db:
        users = db.query(User).filter(User.id == user_id)
        if row_version is not None:
            users.update({"profile_version": row_version})
            db.query(Profile).filter(Profile.user_id == user_id, Profile.version != row_version) \
                .update({"version": row_version})
        users.update({"profile_version": user_version})
        db.commit()
