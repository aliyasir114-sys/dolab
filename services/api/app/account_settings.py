"""The account's settings: the language of its emails, its time zone (decision D-Q4, step D2b;
plan 4.8.2أ), after how many days an item not worn shows as unworn (PRD W10, app.unworn), and
the country the person is in, for the market (phase 4e).

They change like an item's fields (app.item_version): a write raises users.settings_version
once, records the names of the fields it changed in settings_field_changes, and takes the user's
next change number into users.settings_seq, so the sync carries them. A write based on a version
compares it with the fields changed since: a field changed again to another value is a conflict
that still applies (decision 6a) and is reported. PATCH /me, which the website uses, writes
without a version: it never reports a conflict, but is recorded the same way, so a later
versioned write sees what it changed. The display language of each device is not a setting here
(decision 17).
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import item_version, sync
from .models import SettingsFieldChange, User

FIELDS = ("locale", "timezone", "unworn_days", "country")


def token(user: User) -> str:
    return item_version.token(user.settings_version)


def values(user: User) -> dict:
    """The settings as the API shows them, with their version."""
    return {field: getattr(user, field) for field in FIELDS} | {"version": token(user)}


def write(db: Session, user_id: str, changes: dict, base: int | None) -> tuple[User, list[dict]]:
    """Apply `changes` (only FIELDS, None meaning 'leave it') to the user's settings, based on
    version `base` (None: unversioned). Locks the user's row first. Returns the user and the
    conflicts. Not committed. LookupError if the account is gone."""
    if not sync.lock_user(db, user_id):
        raise LookupError("account not found")
    user = db.get(User, user_id, populate_existing=True)
    moved = set() if base is None else set(db.scalars(
        select(SettingsFieldChange.field).where(SettingsFieldChange.user_id == user_id,
                                                SettingsFieldChange.version > base)))
    changed: list[str] = []
    conflicts: list[dict] = []
    for field in FIELDS:
        value = changes.get(field)
        if value is None or getattr(user, field) == value:
            continue
        if field in moved:
            conflicts.append({"field": field, "server_value_replaced": getattr(user, field), "your_value": value})
        setattr(user, field, value)
        changed.append(field)
    if changed:
        user.settings_version += 1
        for field in changed:
            db.add(SettingsFieldChange(user_id=user_id, version=user.settings_version, field=field))
        user.settings_seq = sync.next_seq(db, user_id)
    return user, conflicts
