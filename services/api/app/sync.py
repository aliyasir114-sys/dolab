"""The user's change counter and the sync cursor (plan 4.8.2; docs/proposals/step-d-sync-contract.md,
request D2 and decision D-Q1).

Every write to a user's synced rows (items, item photos, wear logs) starts by locking the user's
row FOR NO KEY UPDATE, before any other lock (the order of every path, dolab.apply_deletion
included). Each row it changes then takes the next value of users.change_seq into its own seq
column. Because one user's writes hold that lock until they commit, they commit in the order of
their numbers: a reader that has seen seq N has seen everything at or below N. The counter
comes back with a restore, so a cursor carries the restore generation and one from another
generation asks for a full sync (410).

FOR NO KEY UPDATE, not FOR UPDATE: inserting a row that references the user (a refresh token at
sign-in) only needs FOR KEY SHARE, which it does not block. An account deletion's FOR UPDATE
waits for it, and it for the deletion.
"""
import base64
import binascii

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .config import settings
from .models import User
from .profile_version import TOKEN

CURSOR_PREFIX = "v1:"


def lock_user(db: Session, user_id: str) -> bool:
    """Lock the user's row for this transaction's writes; False if the account is gone."""
    return db.scalar(select(User.id).where(User.id == user_id).with_for_update(key_share=True)) is not None


def next_seq(db: Session, user_id: str) -> int:
    """The user's next change number. The caller took lock_user first. Not committed.
    users.updated_at is left as it is: the account itself did not change."""
    return db.execute(
        update(User).where(User.id == user_id)
        .values(change_seq=User.change_seq + 1, updated_at=User.updated_at)
        .returning(User.change_seq)
        .execution_options(synchronize_session=False)
    ).scalar_one()


def generation() -> int:
    """The restore generation this server runs under (DOLAB_RESTORE_GENERATION)."""
    return settings.restore_generation


def make_cursor(seq: int) -> str:
    raw = f"{CURSOR_PREFIX}{generation()}.{seq}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def read_cursor(cursor: str) -> tuple[int, int]:
    """(generation, seq) of a cursor this server made. ValueError if it is not one."""
    if not cursor or len(cursor) > 64:
        raise ValueError("not a cursor")
    try:
        raw = base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True).decode("ascii")
    except (binascii.Error, UnicodeDecodeError) as error:
        raise ValueError("not a cursor") from error
    if not raw.startswith(CURSOR_PREFIX):
        raise ValueError("not a cursor")
    match = TOKEN.fullmatch(raw[len(CURSOR_PREFIX):])
    if not match:
        raise ValueError("not a cursor")
    return int(match.group(1)), int(match.group(2))
