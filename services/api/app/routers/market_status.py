"""Whether the market is open, and whether this account reviews it (phase 4,
docs/proposals/phase-4-market.md). Answers 200 even while the market is closed, so the apps can
ask on every page without a failed request: the market's own paths stay 404 until it opens."""
from fastapi import APIRouter

from .. import market
from ..deps import CurrentUser, Db
from ..schemas import MarketStatusOut

router = APIRouter(prefix="/market", tags=["market"])


@router.get("", response_model=MarketStatusOut)
def market_status(user: CurrentUser, db: Db) -> MarketStatusOut:
    """Open or not. While it is open: reviewer when this account reviews listings, reports when it
    decides reports (a reviewer, or a report follower of the team, notice #206)."""
    open_now = market.is_open()
    return MarketStatusOut(open=open_now, reviewer=open_now and market.is_reviewer(db, user),
                           reports=open_now and market.follows_reports(db, user), country=user.country)
