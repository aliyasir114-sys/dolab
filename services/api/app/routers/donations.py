from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from .. import item_version
from ..deps import CurrentUser, Db
from ..models import Donation, DonationItem, Item, User
from ..schemas import DonationIn, DonationOut
from ..services import set_status
from ..transitions import path_for

router = APIRouter(prefix="/donations", tags=["donations"])


def _out(donation: Donation, item_ids: list[str]) -> DonationOut:
    return DonationOut(
        id=donation.id,
        recipient_type=donation.recipient_type,
        recipient_name=donation.recipient_name,
        confirmed_at=donation.confirmed_at,
        item_ids=sorted(item_ids),
    )


@router.post("", response_model=DonationOut, status_code=status.HTTP_201_CREATED)
def donate(body: DonationIn, user: CurrentUser, db: Db) -> DonationOut:
    """Donate wardrobe items. They move to 'donated' and leave outfit suggestions (PRD D1-D3)."""
    item_ids = sorted(set(body.item_ids))
    # The user's row first, then the items in id order: the lock order of every path (items.py,
    # dolab.apply_deletion). The items are locked because their version is raised (step D1).
    if db.scalar(select(User.id).where(User.id == user.id).with_for_update(read=True, key_share=True)) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "one or more items not found")
    items = list(db.scalars(
        select(Item).where(Item.user_id == user.id, Item.id.in_(item_ids)).order_by(Item.id).with_for_update()
    ))
    if len(items) != len(item_ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "one or more items not found")
    refused = sorted(item.id for item in items if path_for(item.status, "donated") != "donation")
    if refused:
        raise HTTPException(status.HTTP_409_CONFLICT, f"these items cannot be donated in their current status: {refused}")
    donation = Donation(user_id=user.id, recipient_type=body.recipient_type, recipient_name=body.recipient_name)
    db.add(donation)
    db.flush()
    for item in items:
        set_status(db, item, "donated", reason="donation", ref_id=donation.id)
        item_version.record(db, item, ["status"])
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
