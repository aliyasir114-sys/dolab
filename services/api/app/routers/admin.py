"""The admin panel (X1; phase 4f, notice #176). Only the accounts named in DOLAB_ADMINS see it;
everyone else gets 403 (GET /admin answers 200 for anyone signed in, so the apps can ask whether
to show it). It counts and lists; it changes nothing. The market's review queue and its reports
keep their own paths (/admin/reviews, /admin/reports), which an admin may use too.

What it shows is numbers and, for each account, its email address, when it joined, its country
and language, and how many items, listings and open reports on its listings it has. Never an item,
a photo, a message or an order.

The team (notice #206): an admin gives an existing account a role (market_reviewer,
reports_follower, heritage_reviewer) and takes it back. Admins themselves are set only in
DOLAB_ADMINS, so nobody can make anyone an admin, themselves included, from here."""
import logging
from datetime import datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import aliased

from .. import clock, market
from ..deps import CurrentUser, Db
from .. import config
from ..models import Donation, DonationItem, Item, Listing, ListingReport, ListingReview, Order, StaffRole, User
from ..schemas import AdminOverviewOut, AdminStatusOut, AdminUserOut, StaffIn, StaffOut, StaffRoleName

router = APIRouter(prefix="/admin", tags=["admin"])
log = logging.getLogger("dolab.admin")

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
    items = select(func.count()).select_from(Item).where(Item.user_id == User.id).scalar_subquery()
    listings = select(func.count()).select_from(Listing).where(Listing.seller_id == User.id).scalar_subquery()
    reports = (select(func.count()).select_from(ListingReport).join(Listing, Listing.id == ListingReport.listing_id)
               .where(Listing.seller_id == User.id, ListingReport.status == "open").scalar_subquery())
    rows = db.execute(select(User, items, listings, reports).where(*where)
                      .order_by(User.created_at.desc(), User.id).offset(offset).limit(limit))
    return [AdminUserOut(id=account.id, email=account.email, created_at=account.created_at, country=account.country,
                         locale=account.locale, items=n_items, listings=n_listings, open_reports=n_reports)
            for account, n_items, n_listings, n_reports in rows]


@router.get("/staff", response_model=list[StaffOut])
def staff(user: CurrentUser, db: Db) -> list[StaffOut]:
    """The team: roles given here (source "panel"), then those in the server's settings
    (source "config": admins and DOLAB_MARKET_REVIEWERS), each with its account when it has one."""
    _admin(user)
    granter_account = aliased(User)
    granter = select(granter_account.email).where(granter_account.id == StaffRole.granted_by).scalar_subquery()
    given = [StaffOut(user_id=member.id, email=member.email, role=role.role, source="panel",
                      granted_at=role.granted_at, granted_by=by)
             for role, member, by in db.execute(
                 select(StaffRole, User, granter).join(User, User.id == StaffRole.user_id)
                 .order_by(User.email, StaffRole.role))]
    configured = [("admin", email) for email in config.settings.admins] + [
        ("market_reviewer", email) for email in config.settings.market_reviewers]
    emails = {email for _, email in configured}
    accounts = {account.email.strip().lower(): account.id for account in db.scalars(
        select(User).where(func.lower(User.email).in_(emails)))} if emails else {}
    return given + [StaffOut(user_id=accounts.get(email), email=email, role=role, source="config")
                    for role, email in sorted(configured, key=lambda pair: (pair[1], pair[0]))]


@router.post("/staff", response_model=StaffOut, status_code=status.HTTP_201_CREATED)
def add_staff(body: StaffIn, user: CurrentUser, db: Db) -> StaffOut:
    """Give a role to the account with this email address. 404 code no_account when there is
    none (the person signs up first), 409 code already_has_role when it has it already."""
    _admin(user)
    email = body.email.strip().lower()
    member = db.scalar(select(User).where(func.lower(User.email) == email))
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            {"code": "no_account", "message": "no account has this email address; they sign up first"})
    if db.get(StaffRole, (member.id, body.role)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "already_has_role", "message": "this account has this role already"})
    role = StaffRole(user_id=member.id, role=body.role, granted_by=user.id, granted_at=clock.now())
    db.add(role)
    db.commit()
    log.info("team role %s given to %s by %s", body.role, member.id, user.id)
    return StaffOut(user_id=member.id, email=member.email, role=body.role, source="panel",
                    granted_at=role.granted_at, granted_by=user.email)


@router.delete("/staff/{user_id}/{role}", status_code=status.HTTP_204_NO_CONTENT)
def remove_staff(user_id: str, role: StaffRoleName, user: CurrentUser, db: Db) -> Response:
    """Take a role given here back. 404 when the account does not have it from here (a role in
    the server's settings is changed there)."""
    _admin(user)
    gone = db.execute(delete(StaffRole).where(StaffRole.user_id == user_id, StaffRole.role == role)).rowcount
    if not gone:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "this account has no such role from the panel")
    db.commit()
    log.info("team role %s taken from %s by %s", role, user_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
