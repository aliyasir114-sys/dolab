"""The admin panel (X1; phase 4f, notice #176). Only the accounts named in DOLAB_ADMINS see it;
everyone else gets 403 (GET /admin answers 200 for anyone signed in, so the apps can ask whether
to show it). It counts and lists, and changes only an account's type (below). The market's review queue and its reports
keep their own paths (/admin/reviews, /admin/reports), which an admin may use too.

What it shows is numbers and, for each account, its email address, when it joined, its country
and language, its account type, and how many items, listings and open reports on its listings it has. Never an item,
a photo, a message or an order.

An admin also decides which accounts are designers (M1, H3; Ali on notice #219): the one change
the panel makes. The designers' corner and its review queue keep their own paths (/designs,
/admin/designs)."""
from datetime import datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, select

from .. import clock, market, sync
from ..deps import CurrentUser, Db
from ..models import Donation, DonationItem, Item, Listing, ListingReport, ListingReview, Order, User
from ..schemas import AccountTypeIn, AdminOverviewOut, AdminStatusOut, AdminUserOut

router = APIRouter(prefix="/admin", tags=["admin"])

PAGE = 50


def _admin(user: User) -> None:
    if not market.is_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "only admins may see this")


def _day_start(tz_name: str) -> datetime:
    """The start of today in the admin's own time zone, as an aware datetime."""
    try:
        zone = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return datetime.combine(clock.today_in(tz_name), time.min, tzinfo=zone)


def _by(db, column) -> dict[str, int]:
    return {key: count for key, count in db.execute(select(column, func.count()).group_by(column)) if count}


@router.get("", response_model=AdminStatusOut)
def admin_status(user: CurrentUser) -> AdminStatusOut:
    return AdminStatusOut(admin=market.is_admin(user))


@router.get("/overview", response_model=AdminOverviewOut)
def overview(user: CurrentUser, db: Db) -> AdminOverviewOut:
    _admin(user)
    now = clock.now()
    today = _day_start(user.timezone)

    def count(query) -> int:
        return db.scalar(query) or 0

    users_since = lambda since: count(select(func.count()).select_from(User).where(User.created_at >= since))  # noqa: E731
    decided = lambda result: count(select(func.count()).select_from(ListingReview).where(  # noqa: E731
        ListingReview.step == "content_review", ListingReview.result == result, ListingReview.created_at >= today))
    return AdminOverviewOut(
        market_open=market.is_open(),
        users=count(select(func.count()).select_from(User)),
        users_new_7_days=users_since(now - timedelta(days=7)),
        users_new_30_days=users_since(now - timedelta(days=30)),
        items=count(select(func.count()).select_from(Item)),
        listings=_by(db, Listing.review_status),
        approved_today=decided("passed"),
        rejected_today=decided("rejected"),
        open_reports=count(select(func.count()).select_from(ListingReport).where(ListingReport.status == "open")),
        orders=_by(db, Order.status),
        donations=count(select(func.count()).select_from(Donation)),
        donated_items=count(select(func.count()).select_from(DonationItem)),
    )


@router.get("/users", response_model=list[AdminUserOut])
def users(
    user: CurrentUser,
    db: Db,
    response: Response,
    q: Annotated[str | None, Query(max_length=254)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=PAGE)] = PAGE,
) -> list[AdminUserOut]:
    """Accounts, newest first, PAGE at a time; q keeps those whose email address contains it.
    X-Total-Count gives how many match."""
    _admin(user)
    where = []
    if q and q.strip():
        needle = q.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where.append(func.lower(User.email).like(f"%{needle}%", escape="\\"))
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(User).where(*where)) or 0)
    return _rows(db, where, offset, limit)


def _rows(db, where: list, offset: int = 0, limit: int = PAGE) -> list[AdminUserOut]:
    items = select(func.count()).select_from(Item).where(Item.user_id == User.id).scalar_subquery()
    listings = select(func.count()).select_from(Listing).where(Listing.seller_id == User.id).scalar_subquery()
    reports = (select(func.count()).select_from(ListingReport).join(Listing, Listing.id == ListingReport.listing_id)
               .where(Listing.seller_id == User.id, ListingReport.status == "open").scalar_subquery())
    rows = db.execute(select(User, items, listings, reports).where(*where)
                      .order_by(User.created_at.desc(), User.id).offset(offset).limit(limit))
    return [AdminUserOut(id=account.id, email=account.email, created_at=account.created_at, country=account.country,
                         locale=account.locale, account_type=account.account_type, items=n_items,
                         listings=n_listings, open_reports=n_reports)
            for account, n_items, n_listings, n_reports in rows]


@router.put("/users/{user_id}/account-type", response_model=AdminUserOut)
def set_account_type(user_id: str, body: AccountTypeIn, user: CurrentUser, db: Db) -> AdminUserOut:
    """Make an account a designer, who may then publish designs in the "Heritage Renewed" corner,
    or an individual again (M1, H3; notice #219). The designs an account already has stay as they
    are: it can still see and withdraw them, and a reviewer can still review them. 404 for an
    unknown account."""
    _admin(user)
    if not sync.lock_user(db, user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "account not found")
    account = db.get(User, user_id)
    if account is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "account not found")
    account.account_type = body.account_type
    db.commit()
    return _rows(db, [User.id == user_id])[0]
