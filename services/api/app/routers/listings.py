"""The market's listings (PRD 4.7; phase 4, docs/proposals/phase-4-market.md). Closed, every path
404, unless the server opens the market (DOLAB_MARKET_OPEN)."""
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select

from .. import item_version, market, sync
from ..deps import CurrentUser, Db
from ..models import Listing
from ..schemas import ListingIn, ListingKind, ListingOut
from ..services import escape_like, set_status
from ..transitions import path_for
from .items import _own_item

router = APIRouter(prefix="/listings", tags=["market"], dependencies=[Depends(market.require_open)])

PAGE = 50


@router.post("", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create_listing(body: ListingIn, user: CurrentUser, db: Db) -> ListingOut:
    """List a wardrobe item for sale (M5). The automatic check runs at once (M2): every listing
    moves its item to for_sale and waits for a reviewer. One whose item's type is not on the
    quick-pick list is not rejected: it waits too, flagged (phase 4g). The listing is in the seller's
    country (phase 4e): 409 country_needed until they have chosen one."""
    country = market.require_country(user)
    item = _own_item(db, user.id, body.item_id, lock=True)
    if path_for(item.status, "for_sale") != "listing":
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"an item cannot be listed in its current status: {item.status}")
    listing = Listing(seller_id=user.id, item_id=item.id, title=body.title, description=body.description,
                      price=body.price, currency=body.currency, country=country, size=body.size, kind=body.kind,
                      type_key="", review_status="uploaded")
    type_key, colour_or_reason = market.auto_check(item)
    db.add(listing)
    db.flush()
    # Phase 4g: an item the check cannot vouch for goes to a person, flagged, and is never
    # rejected by the machine (design/Admin.dc.html).
    if type_key is None:
        listing.type_key, listing.colour_key = market.OTHER_TYPE, market.colour_key(item.primary_color)
        market.record(db, listing, "auto_check", "flagged", reason=colour_or_reason)
    else:
        listing.type_key, listing.colour_key = type_key, colour_or_reason
        market.record(db, listing, "auto_check", "passed")
    listing.review_status = "auto_checked"
    set_status(db, item, "for_sale", reason="listing", ref_id=listing.id)
    item_version.record(db, item, ["status"])
    item.seq = sync.next_seq(db, user.id)
    db.commit()
    return market.listings_out(db, [listing], user)[0]


@router.get("", response_model=list[ListingOut])
def search_listings(
    user: CurrentUser,
    db: Db,
    response: Response,
    q: Annotated[str | None, Query(max_length=80)] = None,
    type: Annotated[str | None, Query(max_length=20)] = None,
    colour: Annotated[str | None, Query(max_length=20)] = None,
    size: Annotated[str | None, Query(max_length=20)] = None,
    kind: ListingKind | None = None,
    currency: Annotated[str | None, Query(pattern=r"^[A-Za-z]{3}$")] = None,
    price_min: Annotated[Decimal | None, Query(ge=0)] = None,
    price_max: Annotated[Decimal | None, Query(ge=0)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=PAGE)] = PAGE,
) -> list[ListingOut]:
    """Published listings, newest first (M4). A price range needs its currency, since prices are
    in each seller's own currency (M8). Only listings in the person's own country (phase 4e; 409
    country_needed until they choose one). X-Total-Count gives the number found."""
    if (price_min is not None or price_max is not None) and currency is None:
        raise HTTPException(422, "a price range needs a currency")
    country = market.require_country(user)
    query = select(Listing).where(Listing.review_status == "published", Listing.country == country)
    if q and q.strip():
        query = query.where(Listing.title.ilike(f"%{escape_like(q.strip())}%", escape="\\"))
    if type:
        query = query.where(Listing.type_key == type)
    if colour:
        query = query.where(Listing.colour_key == colour)
    if size and size.strip():
        query = query.where(func.lower(Listing.size) == size.strip().lower())
    if kind:
        query = query.where(Listing.kind == kind)
    if currency:
        query = query.where(Listing.currency == currency.upper())
    if price_min is not None:
        query = query.where(Listing.price >= price_min)
    if price_max is not None:
        query = query.where(Listing.price <= price_max)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    response.headers["X-Total-Count"] = str(total)
    rows = list(db.scalars(query.order_by(Listing.published_at.desc(), Listing.id).offset(offset).limit(limit)))
    return market.listings_out(db, rows, user)


@router.get("/mine", response_model=list[ListingOut])
def my_listings(user: CurrentUser, db: Db) -> list[ListingOut]:
    """The person's own listings in every step, newest first."""
    rows = list(db.scalars(select(Listing).where(Listing.seller_id == user.id)
                           .order_by(Listing.created_at.desc(), Listing.id)))
    return market.listings_out(db, rows, user)


def _listing(db: Db, listing_id: str, user, *, own: bool = False, lock: bool = False) -> Listing:
    """A published or reserved listing, or one of the person's own in any step; with own=True only
    their own. 404 otherwise, so nobody learns of a listing they may not see."""
    if lock and not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    listing = db.get(Listing, listing_id, with_for_update=lock or None)
    if listing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    mine = listing.seller_id == user.id
    if not mine and (own or listing.review_status not in market.VISIBLE):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    return listing


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: str, user: CurrentUser, db: Db) -> ListingOut:
    listing = _listing(db, listing_id, user)
    if listing.seller_id != user.id:
        market.require_same_country(user, listing)
    return market.listings_out(db, [listing], user)[0]


@router.post("/{listing_id}/confirm", response_model=ListingOut)
def confirm_listing(listing_id: str, user: CurrentUser, db: Db) -> ListingOut:
    """The seller confirms the listing as reviewed (M3, step 4), which publishes it."""
    listing = _listing(db, listing_id, user, own=True, lock=True)
    if listing.review_status != "content_reviewed":
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"a listing can be confirmed only after its review; it is {listing.review_status}")
    market.record(db, listing, "seller_confirm", "confirmed")
    listing.review_status = "seller_confirmed"
    market.publish(db, listing)
    db.commit()
    return market.listings_out(db, [listing], user)[0]


@router.post("/{listing_id}/withdraw", response_model=ListingOut)
def withdraw_listing(listing_id: str, user: CurrentUser, db: Db) -> ListingOut:
    """The seller takes the listing down at any step before it ended, reserved included. Its item is
    available again, and its open orders are cancelled by the seller."""
    listing = _listing(db, listing_id, user, own=True, lock=True)
    if listing.review_status not in market.OPEN:
        raise HTTPException(status.HTTP_409_CONFLICT, f"the listing has already ended: {listing.review_status}")
    market.end_orders(db, listing, "cancelled", cancelled_by="seller")
    market.record(db, listing, "withdraw", "withdrawn")
    listing.review_status = "withdrawn"
    market.release_item(db, listing)
    db.commit()
    return market.listings_out(db, [listing], user)[0]
