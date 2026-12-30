import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from . import clock, unworn
from .base import Base

# An ISO 3166-1 alpha-2 country code in capitals (phase 4e), checked the same way in PostgreSQL and SQLite.
COUNTRY_CHECK = "length(country) = 2 AND country = upper(country)"
ITEM_STATUSES = ("available", "laundry", "repair", "stored", "for_sale", "donated", "lost", "sold")
# Items in these states have left the wardrobe and are never suggested or counted as usable. A sold
# item stays in the wardrobe's history until its owner deletes it (phase 4d, Ali's D4-Q4).
GONE_STATUSES = ("donated", "lost", "sold")

_ID = String(36)


def new_id() -> str:
    """Random, unguessable identifier (UUID4) used for every public record."""
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return clock.now()


def as_utc(value: datetime) -> datetime:
    """SQLite returns naive datetimes; treat them as UTC. PostgreSQL columns are timestamptz."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    locale: Mapped[str] = mapped_column(String(5), default="ar")
    # IANA name. Decides which calendar day a wear belongs to and where a month starts.
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    account_type: Mapped[str] = mapped_column(String(20), default="individual")
    # After how many days an available item that was not worn is shown as unworn (PRD W10);
    # 0 turns that off. A setting like locale and timezone (app.account_settings).
    unworn_days: Mapped[int] = mapped_column(Integer, default=unworn.DEFAULT_DAYS,
                                             server_default=str(unworn.DEFAULT_DAYS))
    # The country the person is in, an ISO 3166-1 alpha-2 code (phase 4e; Ali, 2026-12-15: the
    # market works in each user's own country). Empty until they choose it; the market asks for
    # it before showing or making listings. A setting like locale and timezone.
    country: Mapped[str | None] = mapped_column(String(2), nullable=True)
    # Raised on password reset; access tokens carrying an older value stop working at once.
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    # The profile's durable version (docs/proposals/profile-deletion-ledger-v2.md, section 3):
    # raised by every accepted write, every deletion intent and every actual deletion of the
    # profile, and kept when the profile row is gone. The API shows it with the restore
    # generation as "<generation>.<counter>" (app.profile_version).
    profile_version: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    # The user's change counter (plan 4.8.2, step D2): every changed item, photo and wear log, and
    # every deletion record, takes the next value, under this row's lock (app.sync).
    change_seq: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    # The highest seq of a deletion record purged after 90 days: a cursor below it must sync from
    # scratch, or it would miss deletions (plan 4.8.2).
    tombstone_floor: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    # The settings (locale, timezone) have their own version, like an item's, and take a change
    # number when they change (decision D-Q4, step D2b; app.account_settings).
    settings_version: Mapped[int] = mapped_column(BigInteger, default=1, server_default="1")
    settings_seq: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    __table_args__ = (
        CheckConstraint(f"unworn_days BETWEEN 0 AND {unworn.MAX_DAYS}", name="unworn_days"),
        CheckConstraint(COUNTRY_CHECK, name="country"),
    )


class RefreshToken(Base):
    """A long-lived sign-in session. Only a hash of the token is stored.

    Each use replaces the token with a new one in the same family. If a replaced token is
    presented again, someone copied it, so the whole family is revoked.
    """

    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    family_id: Mapped[str] = mapped_column(_ID, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PasswordResetToken(Base):
    """Single-use, short-lived. Only a hash of the token is stored."""

    __tablename__ = "password_reset_tokens"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Profile(Base):
    """Optional body details. Sensitive: never exposed to other users, never asked at sign-up."""

    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), primary_key=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    usual_size: Mapped[str | None] = mapped_column(String(10), nullable=True)
    body_shape: Mapped[str | None] = mapped_column(String(30), nullable=True)
    face_shape: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # users.profile_version at the write that made this row. A deletion compares it with its
    # intent's version, so only a write made after the deletion was asked for supersedes it
    # (proposal, section 4).
    version: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (Index("ix_items_user_seq", "user_id", "seq"),)

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    primary_color: Mapped[str | None] = mapped_column(String(40), nullable=True)
    secondary_colors: Mapped[list] = mapped_column(JSON, default=list)
    color_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    color_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="available", index=True)
    # Purchase date, date added and last worn are separate facts; age is never inferred from added_at.
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    purchase_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    wear_count: Mapped[int] = mapped_column(Integer, default=0)
    last_worn_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Raised by every write that changes a field a client edits (PATCH, a donation), with one
    # item_field_changes row per changed field. The API shows it with the restore generation as
    # "<generation>.<counter>" (app.item_version; plan 4.8.1, step D1).
    version: Mapped[int] = mapped_column(BigInteger, default=1, server_default="1")
    # users.change_seq at the item's last change (step D2).
    seq: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")


class ItemFieldChange(Base):
    """Which fields of an item a write changed, and the item version it made (plan 4.8.1). Names
    only, never values. Removed with the item by the foreign key's ON DELETE CASCADE, so every
    deletion path (the API, the reconciliation, the restore) removes them without naming them."""

    __tablename__ = "item_field_changes"

    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id", ondelete="CASCADE"), primary_key=True)
    version: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    field: Mapped[str] = mapped_column(String(40), primary_key=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SettingsFieldChange(Base):
    """Which settings a write changed, and the settings version it made (decision D-Q4). Names
    only. Removed with the account by the foreign key's ON DELETE CASCADE."""

    __tablename__ = "settings_field_changes"

    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    version: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    field: Mapped[str] = mapped_column(String(40), primary_key=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IdempotencyKey(Base):
    """A write the client may send again after a lost answer (plan 4.8.2, step D3): its key, a
    hash of what was asked, and the answer given. Kept 24 hours; removed with the account by
    the foreign key's ON DELETE CASCADE. The answer holds what the write returned (an item, a
    photo's details, the settings), never the profile."""

    __tablename__ = "idempotency_keys"

    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    key: Mapped[str] = mapped_column(String(36), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    status_code: Mapped[int] = mapped_column(Integer)
    response_body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OutfitDismissal(Base):
    """An outfit the person turned down in the stylist (PRD S5; phase 3): it is not suggested
    again for 30 days. The outfit is named by a hash of its items' ids (app.stylist.signature),
    never by the items themselves, so deleting an item needs nothing here. One row per outfit,
    with the latest day; removed with the account by the foreign key's ON DELETE CASCADE."""

    __tablename__ = "outfit_dismissals"

    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    signature: Mapped[str] = mapped_column(String(64), primary_key=True)
    dismissed_on: Mapped[date] = mapped_column(Date)


class Listing(Base):
    """A market listing (PRD 4.7; phase 4, docs/proposals/phase-4-market.md). In part 4a every
    listing is made from an item in its seller's wardrobe (M5); item_id may be empty later, for a
    listing with no wardrobe item. Shown to other people only once published (M3). type_key and
    colour_key are the item's quick-pick type and palette colour when it was listed, for search
    (M4). Removed with the item or the account by the foreign keys' ON DELETE CASCADE."""

    __tablename__ = "listings"
    __table_args__ = (Index("ix_listings_status_published", "review_status", "published_at"),
                      Index("ix_listings_country_published", "country", "review_status", "published_at"),
                      CheckConstraint(COUNTRY_CHECK, name="country"))

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    seller_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("items.id", ondelete="CASCADE"), index=True,
                                                nullable=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    # The seller's country when the listing was made (phase 4e): only people in that country see
    # it in search and may write about it or order it. Empty on listings made before 0022, which
    # nobody finds in search.
    country: Mapped[str | None] = mapped_column(String(2), nullable=True)
    size: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # new, used or heritage (M4).
    kind: Mapped[str] = mapped_column(String(10))
    type_key: Mapped[str] = mapped_column(String(20))
    colour_key: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # uploaded, auto_checked, content_reviewed, seller_confirmed, published, rejected, withdrawn.
    review_status: Mapped[str] = mapped_column(String(20))
    reject_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ListingReview(Base):
    """One step of a listing's publishing cycle (M3): auto_check, content_review, seller_confirm
    or withdraw, its result, the reason of a rejection, and who reviewed the content. Removed with
    the listing; a reviewer's deleted account leaves the step with no reviewer."""

    __tablename__ = "listing_reviews"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    listing_id: Mapped[str] = mapped_column(_ID, ForeignKey("listings.id", ondelete="CASCADE"), index=True)
    step: Mapped[str] = mapped_column(String(20))
    # passed, flagged (the automatic check could not vouch for the item; phase 4g), rejected,
    # confirmed or withdrawn.
    result: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("users.id", ondelete="SET NULL"), index=True,
                                                    nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Conversation(Base):
    """A conversation between a buyer and the seller about one listing (M6; phase 4d,
    docs/proposals/phase-4-market.md). Started by the buyer from a published listing; one per
    listing and buyer. Neither side sees anything about the other: they are only the buyer and
    the seller. title is the listing's title when it started, so the conversation still reads
    after the listing goes (listing_id is then empty, ON DELETE SET NULL). Removed with either
    account (ON DELETE CASCADE), with its messages.

    message_count numbers the messages; buyer_read and seller_read are the last number each side
    has read, so the unread count is a comparison, never a scan of times."""

    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("listing_id", "buyer_id", name="uq_conversations_listing_buyer"),)

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    listing_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("listings.id", ondelete="SET NULL"), index=True,
                                                   nullable=True)
    buyer_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    seller_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(80))
    message_count: Mapped[int] = mapped_column(Integer, default=0)
    buyer_read: Mapped[int] = mapped_column(Integer, default=0)
    seller_read: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ConversationMessage(Base):
    """One message of a conversation: text only, up to 1000 characters, never changed. n is its
    number in the conversation, from 1. Removed with the conversation."""

    __tablename__ = "conversation_messages"
    __table_args__ = (
        UniqueConstraint("conversation_id", "n", name="uq_conversation_messages_n"),
        Index("ix_conversation_messages_sender_created", "sender_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(_ID, ForeignKey("conversations.id", ondelete="CASCADE"))
    sender_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"))
    n: Mapped[int] = mapped_column(Integer)
    body: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Order(Base):
    """A buyer's request to buy a listed item, with no payment in the app (M6; phase 4d,
    docs/proposals/phase-4-market.md). The buyer and the seller agree on payment and handover
    between them.

    status: requested -> accepted (the listing is reserved) -> completed (the listing and its item
    are sold); or declined by the seller, or cancelled by either side before it completes. One
    open (requested or accepted) order per listing and buyer. title, price and currency are the
    listing's when the order was made, so the order still reads once the listing is gone
    (listing_id is then empty, ON DELETE SET NULL). Removed with either account."""

    __tablename__ = "orders"
    __table_args__ = (
        Index("uq_orders_open_listing_buyer", "listing_id", "buyer_id", unique=True,
              postgresql_where=text("status IN ('requested', 'accepted')"),
              sqlite_where=text("status IN ('requested', 'accepted')")),
    )

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    listing_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("listings.id", ondelete="SET NULL"), index=True,
                                                   nullable=True)
    buyer_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    seller_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(80))
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # requested, accepted, declined, cancelled or completed.
    status: Mapped[str] = mapped_column(String(10))
    # Who cancelled it: buyer or seller; empty otherwise.
    cancelled_by: Mapped[str | None] = mapped_column(String(6), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SellerRating(Base):
    """The buyer's rating of the seller after a completed order (M7; phase 4d): 1 to 5 stars and
    an optional comment. One per order; the buyer may change or delete it. Others see only the
    seller's average and count. Removed with the order or either account."""

    __tablename__ = "seller_ratings"
    __table_args__ = (CheckConstraint("stars BETWEEN 1 AND 5", name="stars"),)

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    order_id: Mapped[str] = mapped_column(_ID, ForeignKey("orders.id", ondelete="CASCADE"), unique=True)
    seller_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    buyer_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stars: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ListingReport(Base):
    """A report on a listing by someone other than its seller (M7, X1; phase 4d): a reason from a
    list and optional details. One per account and listing. A reviewer dismisses it, or upholds it
    by removing the listing. Removed with the listing or the reporter's account; a deleted
    reviewer's account leaves the decision with no reviewer."""

    __tablename__ = "listing_reports"
    __table_args__ = (
        UniqueConstraint("listing_id", "reporter_id", name="uq_listing_reports_listing_reporter"),
        Index("ix_listing_reports_status_created", "status", "created_at"),
    )

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    listing_id: Mapped[str] = mapped_column(_ID, ForeignKey("listings.id", ondelete="CASCADE"))
    reporter_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # not_clothing, offensive, fraud, duplicate or other.
    reason: Mapped[str] = mapped_column(String(20))
    details: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # open, dismissed or upheld.
    status: Mapped[str] = mapped_column(String(10))
    reviewer_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("users.id", ondelete="SET NULL"), index=True,
                                                    nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# A design's steps (PRD H3; notice #219): waiting for a reviewer, then published or rejected.
DESIGN_STATUSES = ("waiting", "published", "rejected")
# Steps in which a design holds its item: one item backs at most one such design.
DESIGN_ACTIVE = ("waiting", "published")


class Design(Base):
    """A design in the "Heritage Renewed" corner (PRD H3; phase 7, notice #219): a designer's
    piece inspired by a country's traditional dress, shown with the photos of an item in the
    designer's own wardrobe, the way a listing is (M5). Only accounts an admin made designers
    (M1, account_type "designer") publish one, and a reviewer approves it before anyone else sees
    it. country is a country of the heritage content (app/heritage) and dress_key, if given, one
    of its dresses. The item's status does not change. One waiting or published design per item,
    by a partial unique index. Plain text only, and no link of any kind.

    The designer withdraws a design by deleting its row: nothing else goes with it (the photos are
    the item's), so it is not a deletion the ledger records. Removed with the item or the account
    by the foreign keys' ON DELETE CASCADE; a deleted reviewer's account leaves the design with no
    reviewer (ON DELETE SET NULL)."""

    __tablename__ = "designs"
    __table_args__ = (
        Index("uq_designs_active_item", "item_id", unique=True,
              postgresql_where=text("review_status IN ('waiting', 'published')"),
              sqlite_where=text("review_status IN ('waiting', 'published')")),
        Index("ix_designs_status_reviewed", "review_status", "reviewed_at"),
        Index("ix_designs_country_status_reviewed", "country", "review_status", "reviewed_at"),
        CheckConstraint(COUNTRY_CHECK, name="country"),
        CheckConstraint("review_status IN ('waiting', 'published', 'rejected')", name="review_status"),
    )

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    designer_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    # An ISO 3166-1 alpha-2 code of a country in the heritage content, and optionally one of its
    # dresses' keys, both checked when the design is made.
    country: Mapped[str] = mapped_column(String(2))
    dress_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # waiting, published or rejected (DESIGN_STATUSES).
    review_status: Mapped[str] = mapped_column(String(10))
    reject_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    # When a reviewer approved or rejected it; a published design's publication time.
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(_ID, ForeignKey("users.id", ondelete="SET NULL"), index=True,
                                                    nullable=True)


class ItemPhoto(Base):
    """A private photo of an item. Files are reached only through short-lived signed URLs."""

    __tablename__ = "item_photos"
    __table_args__ = (Index("ix_item_photos_user_seq", "user_id", "seq"),)

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id"), index=True)
    # Owner is stored on the photo itself so access never depends on a join.
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    original_key: Mapped[str] = mapped_column(String(200))
    thumb_key: Mapped[str] = mapped_column(String(200))
    content_type: Mapped[str] = mapped_column(String(30))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    seq: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")  # step D2


class ItemStatusChange(Base):
    """History of an item's status, so the current status is not the only record."""

    __tablename__ = "item_status_changes"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id"), index=True)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20))
    # How the change happened: created, user, donation, donation_cancelled, listing.
    reason: Mapped[str] = mapped_column(String(20), default="user")
    # The donation or listing that caused the change, if any.
    ref_id: Mapped[str | None] = mapped_column(_ID, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WearLog(Base):
    __tablename__ = "wear_logs"
    # One wear per item per day: a double tap cannot inflate the count.
    __table_args__ = (
        UniqueConstraint("item_id", "worn_on", name="uq_wear_item_day"),
        Index("ix_wear_logs_user_seq", "user_id", "seq"),
    )

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id"), index=True)
    worn_on: Mapped[date] = mapped_column(Date)
    seq: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")  # step D2


class Tombstone(Base):
    """A deleted item or photo, for the sync (plan 4.8.2, decision D-Q3). Identifiers only.

    Written by dolab.apply_deletion (and its Python twin) in the deletion's own transaction, so
    the server, the reconciliation and the restore all leave one. An item's photos and wear logs
    have none: a device removes them with the item. An account deletion removes the user's."""

    __tablename__ = "tombstones"
    __table_args__ = (Index("ix_tombstones_user_seq", "user_id", "seq"),)

    entity_type: Mapped[str] = mapped_column(String(10), primary_key=True)
    entity_id: Mapped[str] = mapped_column(_ID, primary_key=True)
    user_id: Mapped[str] = mapped_column(_ID)
    seq: Mapped[int] = mapped_column(BigInteger)
    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Donation(Base):
    __tablename__ = "donations"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(_ID, ForeignKey("users.id"), index=True)
    # "person" = handed over directly; "charity" = a named organisation. Neither is verified by DOLAB.
    recipient_type: Mapped[str] = mapped_column(String(10))
    recipient_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DonationItem(Base):
    __tablename__ = "donation_items"

    donation_id: Mapped[str] = mapped_column(_ID, ForeignKey("donations.id"), primary_key=True)
    item_id: Mapped[str] = mapped_column(_ID, ForeignKey("items.id"), primary_key=True)


class RateLimitEvent(Base):
    """One counted attempt (sign-in or reset email), shared by every server process (plan 4.7).

    No email or address is stored: key_hash and subject_hash are keyed hashes (HMAC) of them.
    Rows live at most a few hours and are not linked to an account.
    """

    __tablename__ = "rate_limit_events"
    # Counting a key's events in a time window; the name is what the naming convention gives.
    __table_args__ = (Index("ix_rate_limit_events_scope", "scope", "key_hash", "at"),)

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    scope: Mapped[str] = mapped_column(String(32))
    key_hash: Mapped[str] = mapped_column(String(64))
    # The email the event is about, so a password reset can clear every limit for that email.
    subject_hash: Mapped[str] = mapped_column(String(64), index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class DeletionIntent(Base):
    """A deletion the server has started (plan 4.10.1د): written and committed before the ledger
    entry, removed in the same transaction as the deletion. One left behind means the entry may
    exist but the deletion did not commit: the reconciliation job completes it from the signed
    entry and this row together. entry_id is the ledger entry's own id. No foreign keys: the
    entity is about to go."""

    __tablename__ = "deletion_intents"
    __table_args__ = (
        # A profile intent carries the version its deletion is bound to; no other intent does.
        CheckConstraint("(entity_type = 'profile') = (profile_version IS NOT NULL)", name="profile_version"),
        # A profile write looks for this user's pending profile deletion (proposal, section 3).
        Index("ix_deletion_intents_user_id", "user_id", "entity_type"),
    )

    entry_id: Mapped[str] = mapped_column(_ID, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(10))
    entity_id: Mapped[str] = mapped_column(_ID)
    user_id: Mapped[str] = mapped_column(_ID)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    # Profile intents only (migration 0008): the users.profile_version the intent's transaction
    # set, and when its ledger entry was confirmed. Used from the ledger v2 writer on (notice #79).
    profile_version: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReconciledEntry(Base):
    """A ledger entry whose deletion the reconciliation job completed (plan 4.10.1د): a second
    call for the same entry answers already_done. Written only by dolab.reconcile_apply."""

    __tablename__ = "reconciled_entries"

    entry_id: Mapped[str] = mapped_column(_ID, primary_key=True)
    reconciled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    """What the reconciliation job did: one row per entry it acted on or refused (owner
    mismatch), one per run with counts. Identifiers and counts only: no email, no address, no
    row data. Written only by the deleter functions; no operating role may read or change it."""

    __tablename__ = "audit_log"

    id: Mapped[str] = mapped_column(_ID, primary_key=True, default=new_id)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    actor: Mapped[str] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(40))
    entry_id: Mapped[str | None] = mapped_column(_ID, nullable=True)
    entity_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    counts: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PendingFileDeletion(Base):
    """A photo file whose database rows are deleted but which may still be in storage (plan
    4.10.3, layer 2; migration 0007). Queued by the deletion itself, in its own transaction;
    removed once the file is deleted (by the server right after the commit, or by the queue job
    later). key is the storage key; last_error is an error class name, never a message."""

    __tablename__ = "pending_file_deletions"

    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    next_try_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(40))
    lease_token: Mapped[str | None] = mapped_column(String(36))
