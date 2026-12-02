"""Writing the profile from the tests: read its version, then write with it (migration 0008)."""


def save_profile(client, headers, fields: dict) -> dict:
    version = client.get("/me/profile", headers=headers).json()["version"]
    saved = client.put("/me/profile", json={**fields, "base_version": version}, headers=headers)
    assert saved.status_code == 200, saved.text
    return saved.json()


def force_versions(user_id: str, user_version: int, row_version: int | None = None) -> None:
    """Put the counters in a given state, as a restore or an earlier history would leave them.

    On PostgreSQL the trigger of migration 0008 refuses such writes from the API's role (a
    restore may lower a version), so they are made as the database owner, as a restore is."""
    from app.db import SessionLocal, is_sqlite
    from app.models import Profile, User

    if not is_sqlite:
        from tests.test_pg_roles import connect

        with connect() as admin:
            if row_version is not None:
                admin.execute("UPDATE dolab.profiles SET version = %s WHERE user_id = %s", (row_version, user_id))
            admin.execute("UPDATE dolab.users SET profile_version = %s WHERE id = %s", (user_version, user_id))
        return
    with SessionLocal() as db:
        if row_version is not None:
            db.query(Profile).filter(Profile.user_id == user_id).update({"version": row_version})
        db.query(User).filter(User.id == user_id).update({"profile_version": user_version})
        db.commit()
