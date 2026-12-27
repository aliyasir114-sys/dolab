"""Reports on market listings (M7, X1; phase 4d, docs/proposals/phase-4-market.md). Closed, every
path 404, unless the server opens the market.

- Anyone but the seller reports a published or reserved listing: a reason from a list and
  optional details. One report per account and listing.
- Reviewers and report followers (DOLAB_MARKET_REVIEWERS, the market_reviewer or reports_follower
  team role, or an admin; others get 403) see open reports, oldest first, with the
  listing in full and nothing about who reported it. They dismiss a report, or remove the listing
  with a reason its seller sees: the listing becomes `removed`, its item is available again, its
  open orders are cancelled, and every open report on it is upheld.
- No listing is hidden automatically by a number of reports in this part.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from .. import clock, market, sync
from ..deps import CurrentUser, Db
from ..models import Listing, ListingReport
from ..schemas import ReportDecisionIn, ReportIn, ReportOut, ReportReviewOut

router = APIRouter(tags=["market"], dependencies=[Depends(market.require_open)])

PAGE = 100


def _report_out(report: ListingReport) -> ReportOut:
    return ReportOut(id=report.id, listing_id=report.listing_id, reason=report.reason, details=report.details,
                     status=report.status, created_at=report.created_at)


def _reviewer(db, user) -> None:
    if not market.follows_reports(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "only market reviewers and report followers may do this")


@router.post("/listings/{listing_id}/report", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def report_listing(listing_id: str, body: ReportIn, user: CurrentUser, db: Db) -> ReportOut:
    """Report a published or reserved listing. 404 if it can't be seen, 409 on the person's own
    listing or when they have already reported it."""
    if not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    listing = db.get(Listing, listing_id)
    if listing is None or (listing.seller_id != user.id and listing.review_status not in market.VISIBLE):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    if listing.seller_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "a seller cannot report their own listing")
    if db.scalar(select(ListingReport.id).where(ListingReport.listing_id == listing.id,
                                                ListingReport.reporter_id == user.id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "you have already reported this listing")
    report = ListingReport(listing_id=listing.id, reporter_id=user.id, reason=body.reason, details=body.details,
                           status="open")
    db.add(report)
    db.commit()
    return _report_out(report)


@router.get("/admin/reports", response_model=list[ReportReviewOut])
def open_reports(user: CurrentUser, db: Db) -> list[ReportReviewOut]:
    """Open reports, oldest first, each with its listing in full."""
    _reviewer(db, user)
    reports = list(db.scalars(select(ListingReport).where(ListingReport.status == "open")
                              .order_by(ListingReport.created_at, ListingReport.id).limit(PAGE)))
    listings = {listing.id: listing for listing in
                db.scalars(select(Listing).where(Listing.id.in_({r.listing_id for r in reports})))} if reports else {}
    shown = {out.id: out for out in market.listings_out(db, list(listings.values()), user, full=True)}
    return [ReportReviewOut(**_report_out(r).model_dump(), listing=shown[r.listing_id]) for r in reports]


@router.post("/admin/reports/{report_id}", response_model=ReportOut)
def decide_report(report_id: str, body: ReportDecisionIn, user: CurrentUser, db: Db) -> ReportOut:
    """Dismiss the report, or remove its listing with a reason the seller sees. 409 if the report
    was already decided, or (to remove) the listing has already ended."""
    _reviewer(db, user)
    found = db.get(ListingReport, report_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report not found")
    seller_id = db.scalar(select(Listing.seller_id).where(Listing.id == found.listing_id))
    # The seller's row first, then the listing, its item and its orders: the lock order of every path.
    if seller_id is None or not sync.lock_user(db, seller_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report not found")
    listing = db.get(Listing, found.listing_id, with_for_update=True, populate_existing=True)
    report = db.get(ListingReport, report_id, with_for_update=True, populate_existing=True)
    if listing is None or report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report not found")
    if report.status != "open":
        raise HTTPException(status.HTTP_409_CONFLICT, f"the report has already been decided: {report.status}")
    now = clock.now()
    if body.result == "dismiss":
        report.status, report.reviewer_id, report.decided_at = "dismissed", user.id, now
    else:
        if listing.review_status not in market.VISIBLE:
            raise HTTPException(status.HTTP_409_CONFLICT, f"the listing has already ended: {listing.review_status}")
        market.release_item(db, listing)
        market.end_orders(db, listing, "cancelled", cancelled_by="market")
        market.record(db, listing, "report_review", "removed", reason=body.reason, reviewer_id=user.id)
        listing.review_status = "removed"
        listing.reject_reason = body.reason
        for open_report in db.scalars(select(ListingReport).where(ListingReport.listing_id == listing.id,
                                                                  ListingReport.status == "open").with_for_update()):
            open_report.status, open_report.reviewer_id, open_report.decided_at = "upheld", user.id, now
    db.commit()
    db.refresh(report)
    return _report_out(report)
