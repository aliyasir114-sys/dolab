from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

from .. import clock, item_version, sync
from ..deps import CurrentUser, Db
from ..models import Donation, DonationItem, Item, ItemStatusChange
from ..schemas import DonationIn, DonationOut, ItemOut
from ..services import items_out, set_status
from ..transitions import path_for

router = APIRouter(prefix="/donations", tags=["donations"])

# A donation can be taken back for 24 hours after it is confirmed (Ali, 2026-12-27), then it stays.
UNDO_WINDOW = timedelta(hours=24)


def _utc(moment: datetime) -> datetime:
    # SQLite gives the stored time back without its zone; it was written in UTC.
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _out(donation: Donation, item_ids: list[str]) -> DonationOut:
    return DonationOut(
        id=donation.id,
        recipient_type=donation.recipient_type,
        recipient_name=donation.recipient_name,
        confirmed_at=donation.confirmed_at,
        item_ids=sorted(item_ids),
        cancellable_until=_utc(donation.confirmed_at) + UNDO_WINDOW,
    )


@router.post("", response_model=DonationOut, status_code=status.HTTP_201_CREATED)
def donate(body: DonationIn, user: CurrentUser, db: Db) -> DonationOut:
    """Donate wardrobe items. They move to 'donated' and leave outfit suggestions (PRD D1-D3)."""
    item_ids = sorted(set(body.item_ids))
    # The user's row first, then the items in id order: the lock order of every path (items.py,
    # dolab.apply_deletion). The items are locked because their version is raised (step D1).
    if not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "one or more items not found")
    items = list(db.scalars(
        select(Item).where(Item.user_id == user.id, Item.id.in_(item_ids)).order_by(Item.id).with_for_update()
    ))
    if len(items) != len(item_ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "one or more items not found")
    refused = sorted(item.id for item in items if path_for(item.status, "donated") != "donation")
    if refused:
        raise HTTPException(status.HTTP_409_CONFLICT, f"these items cannot be donated in their current status: {refused}")
    donation = Donation(user_id=user.id, recipient_type=body.recipient_type, recipient_name=body.recipient_name,
                        confirmed_at=clock.now())
    db.add(donation)
    db.flush()
    for item in items:
        set_status(db, item, "donated", reason="donation", ref_id=donation.id)
        item_version.record(db, item, ["status"])
        item.seq = sync.next_seq(db, user.id)
        db.add(DonationItem(donation_id=donation.id, item_id=item.id))
    db.commit()
    return _out(donation, item_ids)


@router.get("", response_model=list[DonationOut])
def list_donations(user: CurrentUser, db: Db) -> list[DonationOut]:
    donations = list(db.scalars(select(Donation).where(Donation.user_id == user.id).order_by(Donation.confirmed_at)))
    result = []
    for donation in donations:
        ids = list(db.scalars(select(DonationItem.item_id).where(DonationItem.donation_id == donation.id)))
        result.append(_out(donation, ids))
    return result


@router.post("/{donation_id}/cancel", response_model=list[ItemOut])
def cancel_donation(donation_id: str, user: CurrentUser, db: Db) -> list[ItemOut]:
    """Take a donation back within 24 hours of confirming it. Each item returns to the status it
    had before (its history says which), and the donation leaves the record as if it never
    happened. 404 if it is not the user's; 409 code undo_window_passed after 24 hours."""
    # The user's row first, then the items in id order, as in donate().
    if not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "donation not found")
    donation = db.scalar(select(Donation).where(Donation.id == donation_id, Donation.user_id == user.id))
    if donation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "donation not found")
    if clock.now() > _utc(donation.confirmed_at) + UNDO_WINDOW:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "undo_window_passed",
                             "message": "a donation can be cancelled only within 24 hours of confirming it"})
    item_ids = sorted(db.scalars(select(DonationItem.item_id).where(DonationItem.donation_id == donation.id)))
    items = list(db.scalars(
        select(Item).where(Item.user_id == user.id, Item.id.in_(item_ids)).order_by(Item.id).with_for_update()
    ))
    # What each item was before this donation, from its own history.
    before = dict(db.execute(
        select(ItemStatusChange.item_id, ItemStatusChange.from_status)
        .where(ItemStatusChange.ref_id == donation.id, ItemStatusChange.reason == "donation")
    ).all())
    restored = []
    for item in items:
        if item.status != "donated":
            continue
        previous = before.get(item.id) or "available"
        if path_for("donated", previous) != "cancel":
            previous = "available"
        set_status(db, item, previous, reason="donation_cancelled", ref_id=donation.id)
        item_version.record(db, item, ["status"])
        item.seq = sync.next_seq(db, user.id)
        restored.append(item)
    db.execute(delete(DonationItem).where(DonationItem.donation_id == donation.id))
    db.delete(donation)
    db.commit()
    for item in restored:
        db.refresh(item)
    return items_out(db, restored)
