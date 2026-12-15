"""The stylist (PRD 4.3; phase 3, docs/proposals/phase-3-stylist.md; app.stylist).

- GET /outfits/today?occasion=: today's outfits (S1, S2, S3, S5, S7, S9).
- POST /outfits/wear: "I'll wear it today" records the wear on every item of the outfit (S4).
- POST /outfits/dismiss: the outfit is not suggested again for 30 days (S5).
"""
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from .. import clock, stylist, sync
from ..deps import CurrentUser, Db
from ..models import Item, OutfitDismissal, WearLog
from ..schemas import DismissIn, ItemOut, Occasion, OutfitIn, OutfitOut, OutfitReason, OutfitsOut
from ..services import items_out
from .items import record_wear

router = APIRouter(prefix="/outfits", tags=["stylist"])


@router.get("/today", response_model=OutfitsOut)
def today_outfits(user: CurrentUser, db: Db, occasion: Annotated[Occasion, Query()] = "daily") -> OutfitsOut:
    """Up to three outfits for the occasion from the person's available items, best first. Each
    says why it was chosen and what it lacks, if anything. The same all day unless something
    changes (an item worn, turned down, added or changed)."""
    today = clock.today_in(user.timezone)
    items = list(db.scalars(select(Item).where(Item.user_id == user.id).order_by(Item.added_at, Item.id)))
    worn_days: dict = {}
    for item_id, day in db.execute(select(WearLog.item_id, WearLog.worn_on).where(
            WearLog.user_id == user.id, WearLog.worn_on >= today - timedelta(days=stylist.WORN_DAYS),
            WearLog.worn_on <= today)):
        worn_days.setdefault(day, set()).add(item_id)
    dismissed = set(db.scalars(select(OutfitDismissal.signature).where(
        OutfitDismissal.user_id == user.id,
        OutfitDismissal.dismissed_on > today - timedelta(days=stylist.DISMISSED_DAYS))))
    found = stylist.suggest(items, occasion=occasion, today=today, timezone=user.timezone,
                            unworn_days=user.unworn_days, seed=f"{user.id}:{today.isoformat()}",
                            worn_days=worn_days, dismissed=dismissed)
    by_id = {item.id: item for item in items}
    out = []
    for outfit in found.outfits:
        shown = items_out(db, [by_id[p.id] for p in outfit.pieces])
        out.append(OutfitOut(id=outfit.id, items=shown, complete=outfit.complete, missing=outfit.missing,
                             reasons=[OutfitReason(**r) for r in outfit.reasons]))
    return OutfitsOut(day=today, occasion=occasion, outfits=out, left_out=found.left_out)


def _own_items(db: Db, user_id: str, item_ids: list[str], *, lock: bool = False) -> list[Item]:
    ids = list(dict.fromkeys(item_ids))
    query = select(Item).where(Item.user_id == user_id, Item.id.in_(ids)).order_by(Item.id)
    items = list(db.scalars(query.with_for_update() if lock else query))
    if len(items) != len(ids):
        # 404 (not 403) so one user cannot learn which ids belong to another.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "item not found")
    return items


@router.post("/wear", response_model=list[ItemOut])
def wear_outfit(body: OutfitIn, user: CurrentUser, db: Db) -> list[ItemOut]:
    """Record today's wear on every item of the outfit (S4). Only available items can be worn;
    an item already recorded today counts once, so sending the outfit again changes nothing."""
    for attempt in range(2):
        if not sync.lock_user(db, user.id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "item not found")
        items = _own_items(db, user.id, body.item_ids, lock=True)
        busy = [item for item in items if item.status != "available"]
        if busy:
            db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, f"item is {busy[0].status}, not available")
        today = clock.today_in(user.timezone)
        for item in items:
            record_wear(db, user.id, item, today)
        try:
            db.commit()
            break
        except IntegrityError:
            # Another request recorded one of these items today first: try once more, skipping it.
            db.rollback()
            if attempt:
                raise
    return items_out(db, _own_items(db, user.id, body.item_ids))


@router.post("/dismiss", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_outfit(body: DismissIn, user: CurrentUser, db: Db) -> Response:
    """Leave this outfit out of the suggestions for 30 days (S5). Turning it down again starts
    the 30 days again. Days older than that are removed. The id names the outfit by a hash of its
    base pieces, so nothing here reveals or needs the items."""
    today = clock.today_in(user.timezone)
    name = body.outfit_id
    db.execute(delete(OutfitDismissal).where(OutfitDismissal.user_id == user.id, (
        (OutfitDismissal.signature == name)
        | (OutfitDismissal.dismissed_on <= today - timedelta(days=stylist.DISMISSED_DAYS)))))
    db.add(OutfitDismissal(user_id=user.id, signature=name, dismissed_on=today))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # the same outfit turned down at the same moment: once is enough
    return Response(status_code=status.HTTP_204_NO_CONTENT)
