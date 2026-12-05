"""GET /v1/sync: what changed in the user's wardrobe since a cursor (plan 4.8.2; request D2a).

The answer is the current state of each item, photo and wear log whose change number is above
the cursor, and a deletion record for each item or photo deleted since, in change-number order.
A row that changed twice appears once, as it is now. All of it is read in one snapshot
(REPEATABLE READ on PostgreSQL), so a page never skips a change that a later page would also
miss: the user's writes commit in the order of their numbers (app.sync).

410 full_sync_required: the cursor is from another restore generation, from before the oldest
deletion record still kept, or ahead of the user's counter. The device then clears what it has
and syncs again without a cursor. The profile is never part of the sync (decision 16).
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select

from .. import account_settings, sync
from ..db import SessionLocal, is_sqlite
from ..deps import CurrentUser
from ..models import Item, ItemPhoto, Tombstone, User, WearLog
from ..schemas import ItemOut, SettingsOut, SyncChange, SyncDeleted, SyncPage, SyncPhoto, SyncWear

router = APIRouter(prefix="/sync", tags=["sync"])

DEFAULT_LIMIT = 200
MAX_LIMIT = 500


def _gone() -> HTTPException:
    return HTTPException(status.HTTP_410_GONE, {"code": "full_sync_required"})


@router.get("", response_model=SyncPage)
def pull(
    response: Response,
    user: CurrentUser,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> SyncPage:
    after = 0
    if cursor is not None:
        try:
            generation, after = sync.read_cursor(cursor)
        except ValueError as error:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, {"code": "bad_cursor"}) from error
        if generation != sync.generation():
            raise _gone()
    response.headers["Cache-Control"] = "no-store"
    db = SessionLocal()
    try:
        if is_sqlite:
            db.connection().exec_driver_sql("BEGIN")  # one read transaction for every SELECT below
        else:
            db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        account = db.get(User, user.id)
        if account is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "account not found")
        top, floor = account.change_seq, account.tombstone_floor
        if cursor is not None and (after < floor or after > top):
            raise _gone()
        changes = _changes(db, user.id, after, limit + 1)
        if cursor is None or account.settings_seq > after:
            # The settings are one row: they come in their place, and always with a full sync.
            changes.append(SyncChange(seq=account.settings_seq, type="settings", settings=SettingsOut(
                locale=account.locale, timezone=account.timezone, version=account_settings.token(account))))
            changes.sort(key=lambda change: change.seq)
            changes = changes[:limit + 1]
    finally:
        db.rollback()
        db.close()
    page = changes[:limit]
    return SyncPage(
        changes=page,
        next_cursor=sync.make_cursor(page[-1].seq if page else after),
        has_more=len(changes) > limit,
    )


def _changes(db, user_id: str, after: int, limit: int) -> list[SyncChange]:
    """Up to `limit` changes above `after`, in change-number order: the first `limit` of each
    kind, merged, are enough to hold the first `limit` of all of them."""
    found: list[SyncChange] = []
    for item in db.scalars(select(Item).where(Item.user_id == user_id, Item.seq > after)
                           .order_by(Item.seq).limit(limit)):
        found.append(SyncChange(seq=item.seq, type="item", item=ItemOut.model_validate(item)))
    for photo in db.scalars(select(ItemPhoto).where(ItemPhoto.user_id == user_id, ItemPhoto.seq > after)
                            .order_by(ItemPhoto.seq).limit(limit)):
        found.append(SyncChange(seq=photo.seq, type="photo", photo=SyncPhoto.model_validate(photo)))
    for wear in db.scalars(select(WearLog).where(WearLog.user_id == user_id, WearLog.seq > after)
                           .order_by(WearLog.seq).limit(limit)):
        found.append(SyncChange(seq=wear.seq, type="wear", wear=SyncWear.model_validate(wear)))
    for gone in db.scalars(select(Tombstone).where(Tombstone.user_id == user_id, Tombstone.seq > after)
                           .order_by(Tombstone.seq).limit(limit)):
        found.append(SyncChange(seq=gone.seq, type="deleted", deleted=SyncDeleted.model_validate(gone)))
    found.sort(key=lambda change: change.seq)
    return found[:limit]
