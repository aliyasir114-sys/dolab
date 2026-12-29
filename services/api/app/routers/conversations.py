"""Conversations between a buyer and a seller about a listing (M6; phase 4d,
docs/proposals/phase-4-market.md). Closed, every path 404, unless the server opens the market.

- The buyer starts one from a published listing, with a first message; one per listing and
  buyer. The seller answers but never starts one.
- Text only, up to 1000 characters. Neither side sees anything about the other (D4-Q5).
- Messages can be sent while the listing is published or reserved (an accepted order not yet
  completed); afterwards the conversation stays to read.
- Limits per account: 30 messages an hour and 10 new conversations a day (429 with Retry-After).
  They are counted from the messages and conversations themselves, under the account's row lock,
  so requests sent together cannot pass them together. (The shared rate-limit table keeps its
  rows two hours only, too short for a day.)
- No push notifications: the apps ask for the unread count.
"""
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from .. import clock, market, sync
from ..deps import CurrentUser, Db
from ..models import Conversation, ConversationMessage, Listing, User, as_utc
from ..schemas import (ConversationDetailOut, ConversationOut, ConversationStartIn, MessageIn, MessageOut,
                       ReadIn, UnreadOut)

router = APIRouter(prefix="/conversations", tags=["market"], dependencies=[Depends(market.require_open)])

PAGE = 50
MESSAGES_PAGE = 200
MESSAGES_PER_HOUR = 30
CONVERSATIONS_PER_DAY = 10
# A listing in one of these steps can still be written about: published, or reserved by an
# accepted order that has not completed.
WRITABLE = market.VISIBLE


def _side(conversation: Conversation, user: User) -> str:
    return "buyer" if conversation.buyer_id == user.id else "seller"


def _read(conversation: Conversation, user: User) -> int:
    return conversation.buyer_read if _side(conversation, user) == "buyer" else conversation.seller_read


def _mark_read(conversation: Conversation, user: User, up_to: int) -> None:
    up_to = min(up_to, conversation.message_count)
    if _side(conversation, user) == "buyer":
        conversation.buyer_read = max(conversation.buyer_read, up_to)
    else:
        conversation.seller_read = max(conversation.seller_read, up_to)


def _open_ids(db: Session, conversations: list[Conversation], user: User) -> set[str]:
    """The conversations whose listing can still be written about."""
    listing_ids = {c.listing_id for c in conversations if c.listing_id}
    if not listing_ids:
        return set()
    writable = set(db.scalars(select(Listing.id).where(Listing.id.in_(listing_ids),
                                                        Listing.review_status.in_(WRITABLE),
                                                        Listing.country == user.country)))
    return {c.id for c in conversations if c.listing_id in writable}


def _out(db: Session, conversations: list[Conversation], user: User) -> list[ConversationOut]:
    open_ids = _open_ids(db, conversations, user)
    return [ConversationOut(
        id=c.id, listing_id=c.listing_id, title=c.title, role=_side(c, user), open=c.id in open_ids,
        message_count=c.message_count, unread=c.message_count - _read(c, user),
        created_at=c.created_at, last_message_at=c.last_message_at,
    ) for c in conversations]


def _message_out(message: ConversationMessage, user: User) -> MessageOut:
    return MessageOut(n=message.n, mine=message.sender_id == user.id, body=message.body, created_at=message.created_at)


def _lock_user(db: Session, user: User) -> None:
    if not sync.lock_user(db, user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")


def _conversation(db: Session, conversation_id: str, user: User, *, lock: bool = False) -> Conversation:
    """One of the person's conversations, as buyer or seller; 404 for anyone else."""
    conversation = db.get(Conversation, conversation_id, with_for_update=lock or None)
    if conversation is None or user.id not in (conversation.buyer_id, conversation.seller_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversation not found")
    return conversation


def _too_many(oldest_in_window, window: timedelta, what: str) -> HTTPException:
    wait = max(1, int((as_utc(oldest_in_window) + window - clock.now()).total_seconds()) + 1)
    return HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, f"too many {what}; try again later",
                         headers={"Retry-After": str(wait)})


def _check_message_limit(db: Session, user: User) -> None:
    window = timedelta(hours=1)
    recent = list(db.scalars(
        select(ConversationMessage.created_at)
        .where(ConversationMessage.sender_id == user.id, ConversationMessage.created_at > clock.now() - window)
        .order_by(ConversationMessage.created_at)))
    if len(recent) >= MESSAGES_PER_HOUR:
        raise _too_many(recent[len(recent) - MESSAGES_PER_HOUR], window, "messages")


def _check_conversation_limit(db: Session, user: User) -> None:
    window = timedelta(days=1)
    recent = list(db.scalars(
        select(Conversation.created_at)
        .where(Conversation.buyer_id == user.id, Conversation.created_at > clock.now() - window)
        .order_by(Conversation.created_at)))
    if len(recent) >= CONVERSATIONS_PER_DAY:
        raise _too_many(recent[len(recent) - CONVERSATIONS_PER_DAY], window, "new conversations")


def _add_message(db: Session, conversation: Conversation, user: User, body: str) -> ConversationMessage:
    """The caller holds the user's and the conversation's row locks, in that order."""
    now = clock.now()
    conversation.message_count += 1
    conversation.last_message_at = now
    message = ConversationMessage(conversation_id=conversation.id, sender_id=user.id, n=conversation.message_count,
                                  body=body, created_at=now)
    db.add(message)
    # Writing is reading: the sender has seen everything up to their own message.
    _mark_read(conversation, user, conversation.message_count)
    return message


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def start_conversation(body: ConversationStartIn, user: CurrentUser, db: Db) -> ConversationOut:
    """The buyer writes to the seller of a published listing. Starts the conversation, or adds the
    message to the one the buyer already has about it. 404 if the listing is not published, 409
    on the person's own listing, or one in another country (other_country; phase 4e)."""
    _lock_user(db, user)
    listing = db.get(Listing, body.listing_id, with_for_update=True)
    if listing is None or (listing.seller_id != user.id and listing.review_status not in WRITABLE):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "listing not found")
    if listing.seller_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "a seller answers buyers but cannot write about their own listing")
    market.require_same_country(user, listing)
    conversation = db.scalar(select(Conversation).where(Conversation.listing_id == listing.id,
                                                        Conversation.buyer_id == user.id).with_for_update())
    _check_message_limit(db, user)
    if conversation is None:
        _check_conversation_limit(db, user)
        conversation = Conversation(listing_id=listing.id, buyer_id=user.id, seller_id=listing.seller_id,
                                    title=listing.title, message_count=0, buyer_read=0, seller_read=0)
        db.add(conversation)
        db.flush()
    _add_message(db, conversation, user, body.body)
    db.commit()
    return _out(db, [conversation], user)[0]


@router.get("", response_model=list[ConversationOut])
def my_conversations(
    user: CurrentUser,
    db: Db,
    response: Response,
    listing_id: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=PAGE)] = PAGE,
) -> list[ConversationOut]:
    """The person's conversations as buyer or seller, latest message first; with listing_id, only
    those about that listing. X-Total-Count gives the number found."""
    query = select(Conversation).where(or_(Conversation.buyer_id == user.id, Conversation.seller_id == user.id))
    if listing_id:
        query = query.where(Conversation.listing_id == listing_id)
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(query.subquery())))
    rows = list(db.scalars(query.order_by(Conversation.last_message_at.desc(), Conversation.id)
                           .offset(offset).limit(limit)))
    return _out(db, rows, user)


@router.get("/unread", response_model=UnreadOut)
def unread(user: CurrentUser, db: Db) -> UnreadOut:
    """Unread messages across every conversation of the person's."""
    count = db.scalar(select(func.coalesce(func.sum(
        Conversation.message_count
        - case((Conversation.buyer_id == user.id, Conversation.buyer_read), else_=Conversation.seller_read)), 0))
        .where(or_(Conversation.buyer_id == user.id, Conversation.seller_id == user.id)))
    return UnreadOut(unread=int(count or 0))


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(
    conversation_id: str,
    user: CurrentUser,
    db: Db,
    after: Annotated[int | None, Query(ge=0)] = None,
    limit: Annotated[int, Query(ge=1, le=MESSAGES_PAGE)] = MESSAGES_PAGE,
) -> ConversationDetailOut:
    """The conversation and its messages, oldest first: the latest `limit` of them, or with
    `after`, the ones after that number (to fetch only what is new). Reading marks nothing as
    read: POST .../read does."""
    conversation = _conversation(db, conversation_id, user)
    query = select(ConversationMessage).where(ConversationMessage.conversation_id == conversation.id)
    if after is not None:
        messages = list(db.scalars(query.where(ConversationMessage.n > after)
                                   .order_by(ConversationMessage.n).limit(limit)))
    else:
        messages = list(reversed(list(db.scalars(query.order_by(ConversationMessage.n.desc()).limit(limit)))))
    summary = _out(db, [conversation], user)[0]
    return ConversationDetailOut(**summary.model_dump(), messages=[_message_out(m, user) for m in messages])


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(conversation_id: str, body: MessageIn, user: CurrentUser, db: Db) -> MessageOut:
    """Write in a conversation. 409 once the listing is no longer published."""
    _lock_user(db, user)
    conversation = _conversation(db, conversation_id, user, lock=True)
    listing = db.get(Listing, conversation.listing_id, with_for_update=True) if conversation.listing_id else None
    if listing is None or listing.review_status not in WRITABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, "the listing has ended; the conversation can only be read")
    market.require_same_country(user, listing)
    _check_message_limit(db, user)
    message = _add_message(db, conversation, user, body.body)
    db.commit()
    return _message_out(message, user)


@router.post("/{conversation_id}/read", response_model=ConversationOut)
def mark_read(conversation_id: str, body: ReadIn, user: CurrentUser, db: Db) -> ConversationOut:
    """Everything up to message number up_to has been read by this side. Never goes back."""
    conversation = _conversation(db, conversation_id, user, lock=True)
    _mark_read(conversation, user, body.up_to)
    db.commit()
    return _out(db, [conversation], user)[0]
