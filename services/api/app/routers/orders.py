"""Orders: a buyer asks to buy a listed item, and the seller accepts, declines or completes the
sale (M6; phase 4d, docs/proposals/phase-4-market.md). No payment in the app: the two agree on
payment and handover between them. Closed, every path 404, unless the server opens the market.

    requested --accept--> accepted --complete--> completed
        |  \\--decline--> declined      |
        \\------cancel (either side)----+--> cancelled

- Accepting reserves the listing: it leaves search, and other requests wait.
- Cancelling an accepted order publishes the listing again.
- Completing sells the listing and its item (the item stays in the history as sold, Ali's
  D4-Q4), and declines every other waiting request.
- Withdrawing a listing, or deleting its item, cancels its open orders (listings.py, deletion.py); a reviewer removing it after a
  report cancels them too (cancelled_by market, reports.py).
- After a completed order the buyer may rate the seller, 1 to 5 stars with an optional comment
  (M7), change the rating or delete it. Others see only the seller's average and count.

Locks are taken in one order everywhere: the person's account row, then the listing, then the
item, then orders.
"""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .. import item_version, market, sync
from ..deps import CurrentUser, Db
from ..models import Item, Listing, Order, SellerRating, User
from ..schemas import OrderIn, OrderOut, RatingIn, RatingOut
from ..services import set_status
from ..transitions import path_for

router = APIRouter(prefix="/orders", tags=["market"], dependencies=[Depends(market.require_open)])

PAGE = 50


def _side(order: Order, user: User) -> str:
    return "buyer" if order.buyer_id == user.id else "seller"


def _rating_out(rating: SellerRating | None) -> RatingOut | None:
    if rating is None:
        return None
    return RatingOut(stars=rating.stars, comment=rating.comment, created_at=rating.created_at,
                     updated_at=rating.updated_at)


def _outs(db: Session, orders: list[Order], user: User) -> list[OrderOut]:
    """Orders as answers; the buyer sees their own rating on each."""
    bought = [order.id for order in orders if order.buyer_id == user.id]
    ratings = {r.order_id: r for r in db.scalars(select(SellerRating).where(SellerRating.order_id.in_(bought)))} \
        if bought else {}
    return [OrderOut(id=order.id, listing_id=order.listing_id, title=order.title, price=order.price,
                     currency=order.currency, note=order.note, status=order.status, role=_side(order, user),
                     cancelled_by=order.cancelled_by, created_at=order.created_at, updated_at=order.updated_at,
                     rating=_rating_out(ratings.get(order.id)))
            for order in orders]


def _out(db: Session, order: Order, user: User) -> OrderOut:
    return _outs(db, [order], user)[0]


def _lock_user(db: Session, user: User) -> None:
    if not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")


def _find(db: Session, order_id: str, user: User) -> Order:
    order = db.get(Order, order_id)
    if order is None or user.id not in (order.buyer_id, order.seller_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    return order


def _locked(db: Session, order_id: str, user: User, *, side: Literal["buyer", "seller"] | None = None,
            states: tuple[str, ...]) -> tuple[Order, Listing | None]:
    """The person's order and its listing, both locked (account, listing, order), checked to be in
    one of `states` and, with `side`, to be this side's to change."""
    _lock_user(db, user)
    order = _find(db, order_id, user)
    listing = db.get(Listing, order.listing_id, with_for_update=True) if order.listing_id else None
    db.refresh(order, with_for_update=True)
    if side is not None and _side(order, user) != side:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"only the {side} can do this")
    if order.status not in states:
        raise HTTPException(status.HTTP_409_CONFLICT, f"the order is {order.status}")
    return order, listing


def _done(db: Session, order: Order, user: User) -> OrderOut:
    db.commit()
    db.refresh(order)
    return _out(db, order, user)


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def request_order(body: OrderIn, user: CurrentUser, db: Db) -> OrderOut:
    """The buyer asks to buy a published listing. 404 if it is not to be seen, 409 on the person's
    own listing, on a reserved one, on one in another country (other_country; phase 4e), or when
    this buyer already has an open order on it."""
    _lock_user(db, user)
    listing = db.get(Listing, body.listing_id, with_for_update=True)
    if listing is None or (listing.seller_id != user.id and listing.review_status not in market.VISIBLE):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    if listing.seller_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "a seller cannot order their own listing")
    market.require_same_country(user, listing)
    if listing.review_status != "published":
        raise HTTPException(status.HTTP_409_CONFLICT, "the listing is reserved for another buyer")
    if db.scalar(select(Order.id).where(Order.listing_id == listing.id, Order.buyer_id == user.id,
                                        Order.status.in_(market.OPEN_ORDERS))):
        raise HTTPException(status.HTTP_409_CONFLICT, "you already have an open order on this listing")
    order = Order(listing_id=listing.id, buyer_id=user.id, seller_id=listing.seller_id, title=listing.title,
                  price=listing.price, currency=listing.currency, note=body.note, status="requested")
    db.add(order)
    return _done(db, order, user)


@router.get("", response_model=list[OrderOut])
def my_orders(
    user: CurrentUser,
    db: Db,
    response: Response,
    role: Literal["buyer", "seller"] | None = None,
    listing_id: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=PAGE)] = PAGE,
) -> list[OrderOut]:
    """The person's orders as buyer, seller or both, latest change first; with listing_id, only
    those on that listing. X-Total-Count gives the number found."""
    if role == "buyer":
        query = select(Order).where(Order.buyer_id == user.id)
    elif role == "seller":
        query = select(Order).where(Order.seller_id == user.id)
    else:
        query = select(Order).where(or_(Order.buyer_id == user.id, Order.seller_id == user.id))
    if listing_id:
        query = query.where(Order.listing_id == listing_id)
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(query.subquery())))
    rows = list(db.scalars(query.order_by(Order.updated_at.desc(), Order.id).offset(offset).limit(limit)))
    return _outs(db, rows, user)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    return _out(db, _find(db, order_id, user), user)


@router.post("/{order_id}/accept", response_model=OrderOut)
def accept_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    """The seller accepts one request. The listing is reserved: it leaves search, and the other
    requests wait. 409 if the listing is not published (already reserved, or ended)."""
    order, listing = _locked(db, order_id, user, side="seller", states=("requested",))
    if listing is None or listing.review_status != "published":
        raise HTTPException(status.HTTP_409_CONFLICT, "the listing is not open for a sale")
    listing.review_status = "reserved"
    order.status = "accepted"
    return _done(db, order, user)


@router.post("/{order_id}/decline", response_model=OrderOut)
def decline_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    """The seller turns a request down."""
    order, _ = _locked(db, order_id, user, side="seller", states=("requested",))
    order.status = "declined"
    return _done(db, order, user)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    """Either side calls off an order before it completes. An accepted order's listing is
    published again."""
    order, listing = _locked(db, order_id, user, states=market.OPEN_ORDERS)
    if order.status == "accepted" and listing is not None and listing.review_status == "reserved":
        listing.review_status = "published"
    order.status = "cancelled"
    order.cancelled_by = _side(order, user)
    return _done(db, order, user)


@router.post("/{order_id}/complete", response_model=OrderOut)
def complete_order(order_id: str, user: CurrentUser, db: Db) -> OrderOut:
    """The seller says the item was handed over. The listing and its item are sold (the item stays
    in the wardrobe's history until its owner deletes it), and every other waiting request is
    declined."""
    order, listing = _locked(db, order_id, user, side="seller", states=("accepted",))
    if listing is None or listing.review_status != "reserved":
        raise HTTPException(status.HTTP_409_CONFLICT, "the listing is no longer reserved for this order")
    listing.review_status = "sold"
    if listing.item_id is not None:
        item = db.get(Item, listing.item_id, with_for_update=True)
        if item is not None and path_for(item.status, "sold") == "sale":
            set_status(db, item, "sold", reason="sale", ref_id=order.id)
            item_version.record(db, item, ["status"])
            item.seq = sync.next_seq(db, item.user_id)
    market.end_orders(db, listing, "declined", only=("requested",), keep=order.id)
    order.status = "completed"
    return _done(db, order, user)


def _rated_order(db: Session, order_id: str, user: User) -> Order:
    _lock_user(db, user)
    order = _find(db, order_id, user)
    if _side(order, user) != "buyer":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "only the buyer rates the seller")
    if order.status != "completed":
        raise HTTPException(status.HTTP_409_CONFLICT, "only a completed order can be rated")
    return order


@router.put("/{order_id}/rating", response_model=OrderOut)
def rate_seller(order_id: str, body: RatingIn, user: CurrentUser, db: Db) -> OrderOut:
    """The buyer rates the seller of a completed order, or changes the rating."""
    order = _rated_order(db, order_id, user)
    rating = db.scalar(select(SellerRating).where(SellerRating.order_id == order.id).with_for_update())
    if rating is None:
        rating = SellerRating(order_id=order.id, seller_id=order.seller_id, buyer_id=order.buyer_id,
                              stars=body.stars, comment=body.comment)
        db.add(rating)
    else:
        rating.stars, rating.comment = body.stars, body.comment
    db.commit()
    return _out(db, order, user)


@router.delete("/{order_id}/rating", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(order_id: str, user: CurrentUser, db: Db) -> Response:
    """The buyer takes their rating back. 404 if there is none."""
    order = _rated_order(db, order_id, user)
    rating = db.scalar(select(SellerRating).where(SellerRating.order_id == order.id).with_for_update())
    if rating is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no rating on this order")
    db.delete(rating)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
