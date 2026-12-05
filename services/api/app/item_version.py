"""Item versions and the fields each write changed (plan 4.8.1; docs/proposals/step-d-sync-contract.md,
request D1 and decision D-Q1).

items.version is raised by every write that changes a field a client edits: a PATCH, or a
donation moving the item to "donated". Each such write adds one item_field_changes row per field
it changed, at the version it made. The API shows the version with the restore generation as
"<generation>.<counter>", the spelling of the profile's version (app.profile_version): a restore
takes the counters and the change rows back, so a version handed out before it must never match
after it.

A PATCH carries the version it was based on. The fields changed since then are those with a row
above it; a field the PATCH also changes, to another value, is a conflict. The write still applies
(decision 6a, the last write to reach the server wins) and the answer names the value it replaced.

Every write takes the item's row lock first (FOR UPDATE, after the user's row: the lock order of
every path), so the counter is read and raised by one writer at a time.
"""
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .models import Item, ItemFieldChange
from .profile_version import TOKEN


def generation() -> int:
    """The restore generation this server runs under (DOLAB_RESTORE_GENERATION)."""
    return settings.restore_generation


def token(counter: int) -> str:
    return f"{generation()}.{counter}"


def parse(value: str) -> tuple[int, int]:
    """(generation, counter) of a version the client sent. ValueError if it is not one."""
    match = TOKEN.fullmatch(value)
    if not match:
        raise ValueError("not an item version")
    return int(match.group(1)), int(match.group(2))


def changed_since(db: Session, item_id: str, base: int) -> set[str]:
    """Fields of the item that a write after version `base` changed."""
    return set(db.scalars(
        select(ItemFieldChange.field).where(ItemFieldChange.item_id == item_id, ItemFieldChange.version > base)
    ))


def record(db: Session, item: Item, fields: Iterable[str]) -> None:
    """Raise the item's version once for this write and record the fields it changed. Nothing if
    it changed none. The caller holds the item's row lock. Not committed."""
    names = sorted(set(fields))
    if not names:
        return
    item.version += 1
    for name in names:
        db.add(ItemFieldChange(item_id=item.id, version=item.version, field=name))
