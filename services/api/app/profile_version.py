"""The profile's durable version (docs/proposals/profile-deletion-ledger-v2.md, sections 3 and 4;
notice #79, request B).

users.profile_version is raised by every accepted profile write, every profile deletion intent
(from the ledger v2 writer on) and every actual deletion of the profile; the profile row keeps
the value of the write that made it (profiles.version). The API shows the version as
"<restore generation>.<counter>": the generation comes from the deploy (settings), not from the
database, so a version handed out before a restore never matches after it (section 5.3).

A write carries the version it was based on. It is accepted only if the generation is the
current one and the counter is still the user's: one conditional UPDATE, which takes the user's
row first (the lock order of every path) and, in READ COMMITTED, is re-evaluated on the committed
row if it had to wait. So a write based on a version that changed meanwhile is refused with 409.

A profile deletion goes through dolab.apply_profile_deletion on PostgreSQL (migration 0008) or
its twin here on SQLite: it deletes the row only if it was written at or before the version the
deletion is bound to, and raises the version when it deletes.
"""
import re

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from .config import settings
from .db import is_sqlite
from .models import Profile, User

# Canonical decimal numbers only, so a version has one spelling and compares as text too.
TOKEN = re.compile(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,17})")
OUTCOMES = ("deleted", "absent", "superseded")


def token(counter: int) -> str:
    return f"{settings.restore_generation}.{counter}"


def parse(value: str) -> tuple[int, int]:
    """(generation, counter) of a version the client sent. ValueError if it is not one."""
    match = TOKEN.fullmatch(value)
    if not match:
        raise ValueError("not a profile version")
    return int(match.group(1)), int(match.group(2))


def current(db: Session, user_id: str) -> int | None:
    """The user's counter; None if the account is gone."""
    return db.scalar(select(User.profile_version).where(User.id == user_id))


def take_if_unchanged(db: Session, user_id: str, base: str) -> int | None:
    """Raise the user's profile version if `base` is still the current one, and return the new
    counter; None if it is not (another generation, or a counter that moved on). Not committed."""
    generation, counter = parse(base)
    if generation != settings.restore_generation:
        return None
    changed = db.execute(
        update(User).where(User.id == user_id, User.profile_version == counter)
        .values(profile_version=User.profile_version + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    return current(db, user_id) if changed == 1 else None


def raise_version(db: Session, user_id: str) -> int | None:
    """Raise the user's profile version unconditionally (a deletion being asked for), taking the
    user's row; return the new counter, or None if the account is gone. Not committed."""
    db.execute(update(User).where(User.id == user_id).values(profile_version=User.profile_version + 1)
               .execution_options(synchronize_session=False))
    return current(db, user_id)


def delete_profile(db: Session, user_id: str, intent_version: int) -> str:
    """Delete the profile if its row was written at or before `intent_version`: 'deleted',
    'absent' (no profile, or no account) or 'superseded' (written later, left alone). Raises the
    version when it deletes or finds no profile. Not committed."""
    if is_sqlite:
        return python_profile_deletion(db, user_id, intent_version)
    db.flush()
    outcome = db.scalar(text("SELECT dolab.apply_profile_deletion(CAST(:user_id AS uuid), :version)"),
                        {"user_id": user_id, "version": intent_version})
    if outcome not in OUTCOMES:
        raise RuntimeError(f"apply_profile_deletion returned {outcome!r}")
    return outcome


def python_profile_deletion(db: Session, user_id: str, intent_version: int) -> str:
    """dolab.apply_profile_deletion for SQLite (one writer at a time, so no row locks). Keep in
    step with migration 0008 (the parity test checks it)."""
    if db.scalar(select(User.id).where(User.id == user_id)) is None:
        return "absent"
    row_version = db.scalar(select(Profile.version).where(Profile.user_id == user_id))
    if row_version is None:
        raise_version(db, user_id)
        return "absent"
    if row_version > intent_version:
        return "superseded"
    db.query(Profile).filter(Profile.user_id == user_id).delete(synchronize_session=False)
    raise_version(db, user_id)  # as dolab.apply_profile_deletion does on PostgreSQL
    return "deleted"
