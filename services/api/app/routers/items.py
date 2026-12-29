from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError

from .. import clock, idempotency, item_version, sync, unworn
from ..deps import CurrentUser, Db
from ..models import DonationItem, Item, ItemPhoto, ItemStatusChange, Tombstone, WearLog, new_id
from ..schemas import FieldConflict, ItemIn, ItemOut, ItemPatch, ItemPatchOut, ItemStatus, WearIn
from ..deletion import delete_with_ledger
from ..item_types import fold, type_of
from ..services import delete_files_after_commit, escape_like, item_out, items_out, set_status
from ..stylist import colour_key
from ..transitions import path_for, refusal

router = APIRouter(prefix="/items", tags=["wardrobe"])

# Fields that may be cleared by sending null; the rest ignore null.
_NULLABLE = {"primary_color", "color_confidence", "purchase_date", "purchase_price", "currency"}


def _own_item(db: Db, user_id: str, item_id: str, *, lock: bool = False) -> Item:
    """The user's item, or 404. With lock=True the row is locked until commit (PostgreSQL;
    SQLite ignores it), so concurrent writes to the same item are applied one after another.

    Lock order (review of #60, High 2): the user's row first, then the item (FOR UPDATE) - the
    order dolab.apply_deletion and reconcile_apply take them in, so an account deletion and one
    of these requests wait for each other in one direction only, never in a cycle. The user's
    row is locked FOR NO KEY UPDATE (step D2, app.sync): these writes then take the user's next
    change numbers, in commit order. If the account is deleted meanwhile, the user's row is gone
    and the answer is 404, before anything is saved.
    """
    if lock and not sync.lock_user(db, user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "item not found")
    item = db.get(Item, item_id, with_for_update=lock or None)
    # 404 (not 403) so one user cannot learn which ids belong to another.
    if item is None or item.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "item not found")
    return item


def _own_words(db: Db, user_id: str, column) -> list[str]:
    """The different types or colours the person's items have, as typed."""
    return list(db.scalars(select(column).where(Item.user_id == user_id, column.is_not(None)).distinct()))


@router.get("", response_model=list[ItemOut])
def list_items(
    response: Response,
    user: CurrentUser,
    db: Db,
    status_filter: Annotated[ItemStatus | None, Query(alias="status")] = None,
    category: str | None = None,
    color: str | None = None,
    q: Annotated[str | None, Query(max_length=80)] = None,
    type_key: Annotated[str | None, Query(alias="type", max_length=20)] = None,
    colour: Annotated[str | None, Query(max_length=20)] = None,
    unworn_only: Annotated[bool, Query(alias="unworn")] = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ItemOut]:
    """List the user's items, oldest first. The total is returned in the X-Total-Count header.
    `q` finds items by words in their name or type. `type` is a key of the quick-pick list
    (app.item_types) and `colour` one of the photo palette: both match the item's own words in
    either language, while `category` and `color` match them exactly.
    With `unworn=true`, only the unworn ones among them (PRD W10; app.unworn): available items not
    worn for the account's unworn_days or more, none when that setting is 0."""
    conditions = [Item.user_id == user.id]
    if status_filter is not None:
        conditions.append(Item.status == status_filter)
    if category is not None:
        conditions.append(Item.category == category)
    if color is not None:
        conditions.append(Item.primary_color == color)
    # An item keeps its type and colour as typed, in either language and with or without vowel marks,
    # so the person's own distinct words are matched here and the query asks for those.
    if q and (words := q.strip()):
        kinds = [c for c in _own_words(db, user.id, Item.category) if (folded := fold(words)) and folded in fold(c)]
        conditions.append(or_(Item.name.ilike(f"%{escape_like(words)}%", escape="\\"), Item.category.in_(kinds)))
    if type_key:
        conditions.append(Item.category.in_(
            [c for c in _own_words(db, user.id, Item.category) if (t := type_of(c)) and t.key == type_key]))
    if colour:
        conditions.append(Item.primary_color.in_(
            [c for c in _own_words(db, user.id, Item.primary_color) if colour_key(c) == colour]))
    if unworn_only:
        today = clock.today_in(user.timezone)
        candidates = db.scalars(select(Item).where(*conditions)
                                .order_by(Item.added_at, Item.id))
        found = [item for item in candidates if unworn.is_unworn(
            item.status, item.last_worn_at, item.added_at, user.timezone, user.unworn_days, today)]
        response.headers["X-Total-Count"] = str(len(found))
        return items_out(db, found[offset:offset + limit])
    total = db.scalar(select(func.count()).select_from(Item).where(*conditions))
    response.headers["X-Total-Count"] = str(total)
    query = select(Item).where(*conditions).order_by(Item.added_at, Item.id).limit(limit).offset(offset)
    return items_out(db, list(db.scalars(query)))


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(body: ItemIn, request: Request, user: CurrentUser, db: Db):
    """Add an item. With an Idempotency-Key, sending the same request again adds it once (step D3).
    The client may name the item (`id`); an id ever used before, by anyone, is 409 id_taken."""
    key = idempotency.key_from(request)
    request_hash = idempotency.digest(request, idempotency.json_payload(body))
    sync.lock_user(db, user.id)  # before any other lock (app.sync)
    if (saved := idempotency.replay(db, user.id, key, request_hash)) is not None:
        return saved
    data = body.model_dump()
    first_status = data.pop("status")
    item_id = data.pop("id") or new_id()
    if body.id is not None and _id_taken(db, item_id):
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "id_taken"})
    item = Item(id=item_id, user_id=user.id, wear_count=0, status=first_status, **data)
    item.seq = sync.next_seq(db, user.id)
    db.add(item)
    set_status(db, item, first_status, initial=True)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()  # the same id, created at the same moment by another request
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "id_taken"}) from None
    answer = item_out(db, item)
    idempotency.remember(db, user.id, key, request_hash, status.HTTP_201_CREATED, answer)
    db.commit()
    return answer


def _id_taken(db: Db, item_id: str) -> bool:
    """An item with this id exists, or existed (its deletion record is kept, D2a)."""
    return (db.scalar(select(Item.id).where(Item.id == item_id)) is not None
            or db.scalar(select(Tombstone.entity_id).where(Tombstone.entity_type == "item",
                                                           Tombstone.entity_id == item_id)) is not None)


@router.get("/{item_id}", response_model=ItemOut)
def get_item(item_id: str, user: CurrentUser, db: Db) -> ItemOut:
    return item_out(db, _own_item(db, user.id, item_id))


@router.patch("/{item_id}", response_model=ItemPatchOut)
def update_item(item_id: str, body: ItemPatch, request: Request, user: CurrentUser, db: Db):
    """Change some fields of an item, based on the version the client last read (plan 4.8.1,
    step D1). Fields another write changed since then are still changed (the last write wins,
    decision 6a); the answer lists them in `conflicts`, with the value each replaced."""
    if body.base_version is None:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, {"code": "base_version_required"})
    key = idempotency.key_from(request)
    request_hash = idempotency.digest(request, idempotency.json_payload(body))
    item = _own_item(db, user.id, item_id, lock=True)
    # Before the version checks: a change sent again after a lost answer gets that answer, even
    # though its base_version is older now (step D3).
    if (saved := idempotency.replay(db, user.id, key, request_hash)) is not None:
        return saved
    generation, base = item_version.parse(body.base_version)
    if generation != item_version.generation() or not 1 <= base <= item.version:
        # Another restore generation (D-Q1), or a version this item never had: read it again.
        current = item_version.token(item.version)
        db.rollback()
        code = "stale_generation" if generation != item_version.generation() else "unknown_version"
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": code, "version": current})
    changes = body.model_dump(exclude_unset=True, exclude={"base_version"})
    new_status = changes.get("status")
    if new_status is not None and new_status != item.status and path_for(item.status, new_status) != "patch":
        raise HTTPException(status.HTTP_409_CONFLICT, refusal(item.status, new_status))
    before = item_out(db, item).model_dump(mode="json")
    sent = body.model_dump(mode="json", exclude_unset=True, exclude={"base_version"})
    moved = item_version.changed_since(db, item.id, base)
    changed: list[str] = []
    conflicts: list[FieldConflict] = []
    for field, value in changes.items():
        if value is None and field not in _NULLABLE:
            continue
        if getattr(item, field) == value:
            continue  # the same value: nothing changes, and no conflict (plan 4.8.1, C3)
        if field in moved:
            conflicts.append(FieldConflict(field=field, server_value_replaced=before[field], your_value=sent[field]))
        if field == "status":
            set_status(db, item, value)
        else:
            setattr(item, field, value)
        changed.append(field)
    item_version.record(db, item, changed)
    if changed:
        item.seq = sync.next_seq(db, user.id)
    db.flush()  # updated_at, as the answer shows it
    answer = ItemPatchOut.model_validate({**item_out(db, item).model_dump(), "conflicts": conflicts})
    idempotency.remember(db, user.id, key, request_hash, status.HTTP_200_OK, answer)
    db.commit()
    return answer


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: str, user: CurrentUser, db: Db) -> Response:
    item = _own_item(db, user.id, item_id)
    # The ledger entry first; the deletion only once it is confirmed (plan 4.10.1).
    delete_files_after_commit(db, delete_with_ledger(db, "item", item.id, user.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{item_id}/wear", response_model=ItemOut)
def wear_item(item_id: str, user: CurrentUser, db: Db, body: WearIn | None = None) -> ItemOut:
    """Record that the item was worn on a day. Only available items can be worn.

    Idempotent per day: recording the same item on the same day twice counts once.
    """
    item = _own_item(db, user.id, item_id, lock=True)
    if item.status != "available":
        raise HTTPException(status.HTTP_409_CONFLICT, f"item is {item.status}, not available")
    today = clock.today_in(user.timezone)
    worn_on = (body.worn_on if body else None) or today
    if worn_on > today:
        raise HTTPException(422, "worn_on cannot be in the future")
    record_wear(db, user.id, item, worn_on)
    try:
        db.commit()
    except IntegrityError:
        # Another request recorded the same item and day first (unique constraint). Same answer.
        db.rollback()
        return item_out(db, _own_item(db, user.id, item_id))
    return item_out(db, item)


@router.delete("/{item_id}/wear/{worn_on}", response_model=ItemOut)
def undo_wear(item_id: str, worn_on: date, user: CurrentUser, db: Db) -> ItemOut:
    """Take back a wear recorded by mistake. Only the item's latest day can be taken back: 409
    `not_latest_wear` for an earlier one. A day without a wear changes nothing, so sending this
    twice is safe. The item's status does not matter: it may have gone to the laundry since.

    The sync carries no deletion record for it, only the item with its new count and last day.
    Since only the latest day goes, a device drops the item's wears after `last_worn_at`.
    """
    item = _own_item(db, user.id, item_id, lock=True)
    if not _already_worn(db, item.id, worn_on):
        return item_out(db, item)
    if item.last_worn_at is not None and worn_on < item.last_worn_at:
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "not_latest_wear"})
    db.execute(delete(WearLog).where(WearLog.item_id == item.id, WearLog.worn_on == worn_on))
    item.seq = sync.next_seq(db, user.id)
    item.wear_count = max(item.wear_count - 1, 0)
    item.last_worn_at = db.scalar(select(func.max(WearLog.worn_on)).where(WearLog.item_id == item.id))
    db.commit()
    return item_out(db, item)


def record_wear(db: Db, user_id: str, item: Item, worn_on) -> bool:
    """Add the item's wear on that day unless it is there already; False if it was. The caller
    holds the user's lock (sync.lock_user) and commits. Also used by the stylist (S4)."""
    if _already_worn(db, item.id, worn_on):
        return False
    db.add(WearLog(user_id=user_id, item_id=item.id, worn_on=worn_on, seq=sync.next_seq(db, user_id)))
    item.seq = sync.next_seq(db, user_id)
    item.wear_count += 1
    if item.last_worn_at is None or worn_on > item.last_worn_at:
        item.last_worn_at = worn_on
    return True


def _already_worn(db: Db, item_id: str, day) -> bool:
    return db.scalar(select(WearLog.id).where(WearLog.item_id == item_id, WearLog.worn_on == day)) is not None


@router.get("/{item_id}/history")
def item_history(item_id: str, user: CurrentUser, db: Db) -> list[dict]:
    """Status changes of one item, oldest first."""
    item = _own_item(db, user.id, item_id)
    changes = db.scalars(
        select(ItemStatusChange).where(ItemStatusChange.item_id == item.id).order_by(ItemStatusChange.changed_at)
    )
    return [
        {
            "from_status": c.from_status,
            "to_status": c.to_status,
            "reason": c.reason,
            "ref_id": c.ref_id,
            "changed_at": c.changed_at.isoformat(),
        }
        for c in changes
    ]
