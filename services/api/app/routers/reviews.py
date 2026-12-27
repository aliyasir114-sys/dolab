"""The market's content review (PRD M3 step 3, X1; phase 4, docs/proposals/phase-4-market.md).
Only market reviewers may review (DOLAB_MARKET_REVIEWERS, the market_reviewer team role, or an
admin); everyone else gets 403."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from .. import market, sync
from ..deps import CurrentUser, Db
from ..models import Listing
from ..schemas import ListingOut, ReviewIn

router = APIRouter(prefix="/admin/reviews", tags=["market"], dependencies=[Depends(market.require_open)])


def _reviewer(db, user) -> None:
    if not market.is_reviewer(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "only market reviewers may do this")


@router.get("", response_model=list[ListingOut])
def waiting_reviews(user: CurrentUser, db: Db) -> list[ListingOut]:
    """Listings that passed the automatic check and wait for a reviewer, oldest first."""
    _reviewer(db, user)
    rows = list(db.scalars(select(Listing).where(Listing.review_status == "auto_checked")
                           .order_by(Listing.created_at, Listing.id)))
    return market.listings_out(db, rows, user, full=True)


@router.post("/{listing_id}", response_model=ListingOut)
def review(listing_id: str, body: ReviewIn, user: CurrentUser, db: Db) -> ListingOut:
    """Approve a listing's content, which then waits for its seller's confirmation, or reject it
    with a reason the seller sees; a rejected listing's item is available again."""
    _reviewer(db, user)
    found = db.get(Listing, listing_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    # The seller's row first, then the listing and its item: the lock order of every path.
    if not sync.lock_user(db, found.seller_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    listing = db.get(Listing, listing_id, with_for_update=True, populate_existing=True)
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    if listing.review_status != "auto_checked":
        raise HTTPException(status.HTTP_409_CONFLICT, f"the listing is not waiting for review: {listing.review_status}")
    if body.result == "approve":
        market.record(db, listing, "content_review", "passed", reviewer_id=user.id)
        listing.review_status = "content_reviewed"
    else:
        market.record(db, listing, "content_review", "rejected", reason=body.reason, reviewer_id=user.id)
        listing.review_status = "rejected"
        listing.reject_reason = body.reason
        market.release_item(db, listing)
    db.commit()
    return market.listings_out(db, [listing], user, full=True)[0]
