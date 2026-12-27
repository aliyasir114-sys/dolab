"""The market (PRD 4.7; phase 4, docs/proposals/phase-4-market.md): the publishing cycle (M3),
the automatic check (M2) and how a listing is shown.

The cycle: uploaded -> auto_checked -> content_reviewed -> seller_confirmed -> published. The
automatic check runs at once when a listing is made; a reviewer checks the content; the seller
confirms the listing as reviewed, which publishes it. The automatic check never rejects (phase
4g): a listing it cannot vouch for waits for the reviewer like any other, flagged, with type
OTHER_TYPE. A reviewer may reject a listing with a reason, and its seller may withdraw it by its seller at any step before it ends. Every step is one
listing_reviews row. A rejected or withdrawn listing gives its item back to the wardrobe as
available (PRD 6).
"""
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import clock, config, item_version, sync
from .item_types import type_of
from .media import signed_path
from .models import Item, ItemPhoto, Listing, ListingReport, ListingReview, Order, SellerRating, StaffRole, User
from .schemas import ListingOut, ListingPhotoOut
from .services import set_status
from .stylist import colour_key
from .transitions import path_for

# Steps that are still going: the item is for sale while its listing is in one of them. A
# reserved listing has an accepted order (phase 4d) and is hidden from search.
OPEN = ("uploaded", "auto_checked", "content_reviewed", "seller_confirmed", "published", "reserved")
ENDED = ("rejected", "withdrawn", "sold", "removed")
# Steps in which others can see a listing, and buyers and the seller can write about it.
VISIBLE = ("published", "reserved")

NOT_CLOTHING = "the item's type is not on the quick-pick list, so it cannot be checked as clothing; pick a type"
# The type of a listing whose item's type is not on the quick-pick list (phase 4g). Not a key of
# app/item_types.py: the apps show it as "Other".
OTHER_TYPE = "other"


def is_open() -> bool:
    return config.settings.market_open


def require_open() -> None:
    """Every market path answers 404 while the market is closed (DOLAB_MARKET_OPEN)."""
    if not is_open():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")


def require_country(user: User) -> str:
    """Phase 4e: the market works in the country each person is in, which they choose once. 409
    country_needed until they have."""
    if not user.country:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "country_needed", "message": "choose your country before using the market"})
    return user.country


def require_same_country(user: User, listing: Listing) -> None:
    """A buyer writes about or orders only a listing in their own country: 409 other_country."""
    if require_country(user) != listing.country:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "other_country", "message": "this listing is in another country"})


def is_admin(user: User) -> bool:
    return user.email.strip().lower() in config.settings.admins


def staff_roles(db: Session, user: User) -> set[str]:
    """The team roles an admin gave this account from the admin panel (notice #206)."""
    return set(db.scalars(select(StaffRole.role).where(StaffRole.user_id == user.id)))


def is_reviewer(db: Session, user: User) -> bool:
    """Reviews listings and reports: in DOLAB_MARKET_REVIEWERS, given the market_reviewer role,
    or an admin (DOLAB_ADMINS), who reviews the market too."""
    email = user.email.strip().lower()
    if email in config.settings.market_reviewers or email in config.settings.admins:
        return True
    return "market_reviewer" in staff_roles(db, user)


def follows_reports(db: Session, user: User) -> bool:
    """Decides reports on listings: a reviewer, or given the reports_follower role."""
    return is_reviewer(db, user) or "reports_follower" in staff_roles(db, user)


def record(db: Session, listing: Listing, step: str, result: str, *, reason: str | None = None,
           reviewer_id: str | None = None) -> None:
    db.add(ListingReview(listing_id=listing.id, step=step, result=result, reason=reason, reviewer_id=reviewer_id))


def auto_check(item: Item) -> tuple[str | None, str | None]:
    """M2: clothing and fashion only. The item's type must be on the quick-pick list, which holds
    only clothing; a type typed by hand cannot be told apart from anything else. Returns the
    type key and colour key, or (None, the reason)."""
    kind = type_of(item.category)
    if kind is None:
        return None, NOT_CLOTHING
    return kind.key, colour_key(item.primary_color)


def release_item(db: Session, listing: Listing) -> None:
    """Give a rejected or withdrawn listing's item back to the wardrobe as available. The caller
    holds the user's and the item's row locks (items.py's lock order)."""
    if listing.item_id is None:
        return
    item = db.get(Item, listing.item_id, with_for_update=True)
    if item is None or item.status != "for_sale" or path_for(item.status, "available") != "listing":
        return
    set_status(db, item, "available", reason="listing", ref_id=listing.id)
    item_version.record(db, item, ["status"])
    item.seq = sync.next_seq(db, item.user_id)


OPEN_ORDERS = ("requested", "accepted")


def end_orders(db: Session, listing: Listing, new_status: str, *, cancelled_by: str | None = None,
               only: tuple[str, ...] = OPEN_ORDERS, keep: str | None = None) -> None:
    """End the listing's orders that are in `only` (but `keep`): declined or cancelled. The caller
    holds the listing's row lock, taken before any order's."""
    query = select(Order).where(Order.listing_id == listing.id, Order.status.in_(only))
    if keep is not None:
        query = query.where(Order.id != keep)
    for order in db.scalars(query.with_for_update()):
        order.status = new_status
        order.cancelled_by = cancelled_by


def publish(db: Session, listing: Listing) -> None:
    listing.review_status = "published"
    listing.published_at = clock.now()


def seller_ratings(db: Session, seller_ids: set[str]) -> dict[str, tuple[Decimal, int]]:
    """Each seller's average rating, to one decimal, and the number of ratings (M7)."""
    if not seller_ids:
        return {}
    rows = db.execute(select(SellerRating.seller_id, func.avg(SellerRating.stars), func.count())
                      .where(SellerRating.seller_id.in_(seller_ids)).group_by(SellerRating.seller_id))
    return {seller: (Decimal(str(float(average))).quantize(Decimal("0.1"), ROUND_HALF_UP), count)
            for seller, average, count in rows}


def listings_out(db: Session, listings: list[Listing], viewer: User, *, full: bool = False) -> list[ListingOut]:
    """Listings as API answers, with signed links to their item's photos. The seller's own
    fields are filled for the seller, and for a reviewer when full=True."""
    item_ids = [listing.item_id for listing in listings if listing.item_id]
    photos: dict[str, list[ListingPhotoOut]] = {}
    if item_ids:
        rows = db.scalars(select(ItemPhoto).where(ItemPhoto.item_id.in_(item_ids))
                          .order_by(ItemPhoto.created_at, ItemPhoto.id))
        for photo in rows:
            photos.setdefault(photo.item_id, []).append(
                ListingPhotoOut(url=signed_path(photo.id, "original"), thumb_url=signed_path(photo.id, "thumb")))
    ratings = seller_ratings(db, {listing.seller_id for listing in listings})
    listing_ids = [listing.id for listing in listings]
    reported = set(db.scalars(select(ListingReport.listing_id).where(
        ListingReport.reporter_id == viewer.id, ListingReport.listing_id.in_(listing_ids)))) if listing_ids else set()
    # Phase 4g: the type its seller typed, for a listing the automatic check flagged, shown to
    # the seller and the reviewer.
    flagged = [listing.item_id for listing in listings
               if listing.type_key == OTHER_TYPE and listing.item_id and (full or listing.seller_id == viewer.id)]
    typed = dict(db.execute(select(Item.id, Item.category).where(Item.id.in_(flagged))).all()) if flagged else {}
    result = []
    for listing in listings:
        mine = listing.seller_id == viewer.id
        average, count = ratings.get(listing.seller_id, (None, 0))
        out = ListingOut(
            id=listing.id, title=listing.title, description=listing.description, price=listing.price,
            currency=listing.currency, country=listing.country, size=listing.size, kind=listing.kind,
            type=listing.type_key,
            colour=listing.colour_key, photos=photos.get(listing.item_id or "", []),
            published_at=listing.published_at, mine=mine, reserved=listing.review_status == "reserved",
            seller_rating=average, seller_ratings=count, reported=listing.id in reported,
        )
        if mine or full:
            out.item_id = listing.item_id
            out.review_status = listing.review_status
            out.reject_reason = listing.reject_reason
            out.created_at = listing.created_at
            out.auto_flagged = listing.type_key == OTHER_TYPE
            out.typed_type = typed.get(listing.item_id or "")
        result.append(out)
    return result
