"""The "Heritage Renewed" designers' corner (PRD H3, M1; phase 7, notice #219).

An admin decides which accounts are designers (account_type "designer", set in the admin panel;
Ali's decision on notice #219). A designer publishes a design made from an item in their own
wardrobe, the way a listing is made (M5): its photos are the item's, and the item's status does
not change. Each design names a country of the heritage content (app/heritage) and may name one
of its dresses. A reviewer (a market reviewer or an admin) approves or rejects it before anyone
else sees it, like a listing's content review (M3, step 3). Everyone signed in sees the published
designs, with nothing about the designer: an account has no public name and its email address is
never shown, as with a listing's seller.

The corner does not depend on the market being open (no market.require_open): it sells nothing.
"""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, heritage, market, sync
from ..deps import CurrentUser, Db
from ..models import DESIGN_ACTIVE, Design, User
from ..schemas import DesignIn, DesignOut, DesignStatusOut, ReviewIn
from .items import _own_item

router = APIRouter(prefix="/designs", tags=["designs"])
review_router = APIRouter(prefix="/admin/designs", tags=["designs"])

PAGE = 50
DESIGNER = "designer"


def is_designer(user: User) -> bool:
    return user.account_type == DESIGNER


def _reviewer(user: User) -> None:
    if not market.is_reviewer(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "only reviewers may do this")


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "design not found")


def designs_out(db: Session, designs: list[Design], viewer: User, *, full: bool = False) -> list[DesignOut]:
    """Designs as API answers, with signed links to their item's photos. The designer's own
    fields are filled for the designer, and for a reviewer when full=True."""
    photos = market.item_photos(db, [design.item_id for design in designs])
    result = []
    for design in designs:
        mine = design.designer_id == viewer.id
        out = DesignOut(
            id=design.id, title=design.title, description=design.description, country=design.country,
            dress_key=design.dress_key, photos=photos.get(design.item_id, []), created_at=design.created_at,
            published_at=design.reviewed_at if design.review_status == "published" else None, mine=mine,
        )
        if mine or full:
            out.item_id = design.item_id
            out.review_status = design.review_status
            out.reject_reason = design.reject_reason
        result.append(out)
    return result


def _check_heritage(country: str, dress_key: str | None) -> None:
    """The country must have heritage entries, and the dress, if named, must be one of its own:
    a design is inspired by a tradition the corner can point to (H3). 422 otherwise."""
    found = heritage.content().countries.get(country)
    if found is None:
        raise HTTPException(422, {"code": "unknown_country", "message": "this country has no heritage entries"})
    if dress_key is not None and dress_key not in {dress.key for dress in found.dresses}:
        raise HTTPException(422, {"code": "unknown_dress", "message": "this dress is not one of the country's"})


@router.get("/status", response_model=DesignStatusOut)
def design_status(user: CurrentUser) -> DesignStatusOut:
    """Whether this account publishes designs and whether it reviews them, so the apps know what
    to show. Answers 200 for everyone signed in."""
    return DesignStatusOut(designer=is_designer(user), reviewer=market.is_reviewer(user))


@router.post("", response_model=DesignOut, status_code=status.HTTP_201_CREATED)
def create_design(body: DesignIn, user: CurrentUser, db: Db) -> DesignOut:
    """Publish a design from an item in the designer's own wardrobe; it waits for a reviewer.
    403 designer_only unless an admin made the account a designer; 404 for an item that is not
    theirs; 409 item_has_design while the item backs another waiting or published design."""
    if not is_designer(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            {"code": "designer_only", "message": "only designer accounts may publish designs"})
    _check_heritage(body.country, body.dress_key)
    # The user's row, then the item: the lock order of every path (items.py). Two requests for one
    # item then take turns, and the second finds the first's design.
    item = _own_item(db, user.id, body.item_id, lock=True)
    taken = db.scalar(select(Design.id).where(Design.item_id == item.id, Design.review_status.in_(DESIGN_ACTIVE))
                      .limit(1))
    if taken is not None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            {"code": "item_has_design", "message": "this item already backs a design"})
    design = Design(designer_id=user.id, item_id=item.id, title=body.title, description=body.description,
                    country=body.country, dress_key=body.dress_key, review_status="waiting")
    db.add(design)
    db.commit()
    return designs_out(db, [design], user)[0]


@router.get("", response_model=list[DesignOut])
def published_designs(
    user: CurrentUser,
    db: Db,
    response: Response,
    country: Annotated[str | None, Query(pattern=r"^[A-Za-z]{2}$")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=PAGE)] = PAGE,
) -> list[DesignOut]:
    """Published designs, newest first (by when they were approved), from every country or from
    one. X-Total-Count gives the number found."""
    query = select(Design).where(Design.review_status == "published")
    if country:
        query = query.where(Design.country == country.upper())
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(query.subquery())) or 0)
    rows = list(db.scalars(query.order_by(Design.reviewed_at.desc(), Design.id).offset(offset).limit(limit)))
    return designs_out(db, rows, user)


@router.get("/mine", response_model=list[DesignOut])
def my_designs(user: CurrentUser, db: Db) -> list[DesignOut]:
    """The person's own designs in every step, newest first, with the reason of a rejection. Kept
    for an account that is no longer a designer, so it can still see and withdraw them."""
    rows = list(db.scalars(select(Design).where(Design.designer_id == user.id)
                           .order_by(Design.created_at.desc(), Design.id)))
    return designs_out(db, rows, user)


@router.get("/{design_id}", response_model=DesignOut)
def get_design(design_id: str, user: CurrentUser, db: Db) -> DesignOut:
    """A published design, or one of the person's own in any step, or any design for a reviewer;
    404 otherwise, so nobody learns of a design they may not see."""
    design = db.get(Design, design_id)
    if design is None:
        raise _not_found()
    reviewer = market.is_reviewer(user)
    if design.review_status != "published" and design.designer_id != user.id and not reviewer:
        raise _not_found()
    return designs_out(db, [design], user, full=reviewer)[0]


@router.delete("/{design_id}", status_code=status.HTTP_204_NO_CONTENT)
def withdraw_design(design_id: str, user: CurrentUser, db: Db) -> Response:
    """The designer withdraws one of their designs in any step: its row is deleted. The photos are
    the item's and stay with it, so nothing else goes and the deletion ledger is not involved."""
    if not sync.lock_user(db, user.id):
        raise _not_found()
    design = db.get(Design, design_id, with_for_update=True)
    if design is None or design.designer_id != user.id:
        raise _not_found()
    db.delete(design)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@review_router.get("", response_model=list[DesignOut])
def waiting_designs(user: CurrentUser, db: Db) -> list[DesignOut]:
    """Designs waiting for a reviewer, oldest first."""
    _reviewer(user)
    rows = list(db.scalars(select(Design).where(Design.review_status == "waiting")
                           .order_by(Design.created_at, Design.id)))
    return designs_out(db, rows, user, full=True)


@review_router.post("/{design_id}", response_model=DesignOut)
def review_design(design_id: str, body: ReviewIn, user: CurrentUser, db: Db) -> DesignOut:
    """Approve a design, which publishes it, or reject it with a reason its designer sees. 409
    unless it is waiting."""
    _reviewer(user)
    found = db.get(Design, design_id)
    if found is None:
        raise _not_found()
    # The designer's row first, then the design: the lock order of every path.
    if not sync.lock_user(db, found.designer_id):
        raise _not_found()
    design = db.get(Design, design_id, with_for_update=True, populate_existing=True)
    if design is None:
        raise _not_found()
    if design.review_status != "waiting":
        raise HTTPException(status.HTTP_409_CONFLICT, f"the design is not waiting for review: {design.review_status}")
    if body.result == "approve":
        design.review_status = "published"
    else:
        design.review_status = "rejected"
        design.reject_reason = body.reason
    design.reviewed_at = clock.now()
    design.reviewer_id = user.id
    db.commit()
    return designs_out(db, [design], user, full=True)[0]
