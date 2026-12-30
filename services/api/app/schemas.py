import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from . import clock, unworn

ItemStatus = Literal["available", "laundry", "repair", "stored", "for_sale", "donated", "lost", "sold"]
# Statuses an item may be created with (see transitions.CREATABLE).
CreatableStatus = Literal["available", "laundry", "repair", "stored", "lost"]
Locale = Literal["ar", "en"]

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or not _EMAIL.match(value):
        raise ValueError("invalid email address")
    return value


def _clean_country(value: str | None) -> str | None:
    """An ISO 3166-1 alpha-2 country code, in capitals (phase 4e)."""
    if value is None:
        return None
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", value):
        raise ValueError("country must be a 2-letter ISO 3166-1 code, such as SS or SD")
    return value


def _check_timezone(value: str | None) -> str | None:
    if value is not None and not clock.valid_timezone(value):
        raise ValueError("unknown time zone; use an IANA name such as Africa/Khartoum")
    return value


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    locale: Locale = "ar"
    timezone: str = Field(default="UTC", max_length=64)

    _email = field_validator("email")(_clean_email)
    _tz = field_validator("timezone")(_check_timezone)


class AccountPatch(BaseModel):
    locale: Locale | None = None
    timezone: str | None = Field(default=None, max_length=64)
    # Days without wearing before an available item shows as unworn (PRD W10); 0 turns it off.
    unworn_days: int | None = Field(default=None, ge=0, le=unworn.MAX_DAYS)
    # The country the person is in (phase 4e): the market shows them listings from it, and their
    # own listings are in it. Set once and changed later; it cannot be emptied.
    country: str | None = None

    _tz = field_validator("timezone")(_check_timezone)
    _country = field_validator("country")(_clean_country)


class LoginIn(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=128)

    _email = field_validator("email")(_clean_email)


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    # Seconds until the access token expires; use the refresh token to get a new pair.
    expires_in: int


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=10, max_length=200)


class ForgotPasswordIn(BaseModel):
    email: str

    _email = field_validator("email")(_clean_email)


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    locale: str
    timezone: str
    unworn_days: int
    country: str | None = None
    account_type: str


class ProfileBody(BaseModel):
    """Every field is optional (PRD 4.4)."""

    model_config = ConfigDict(from_attributes=True)

    height_cm: float | None = Field(default=None, ge=50, le=260)
    weight_kg: float | None = Field(default=None, ge=20, le=400)
    usual_size: str | None = Field(default=None, max_length=10)
    body_shape: str | None = Field(default=None, max_length=30)
    face_shape: str | None = Field(default=None, max_length=30)


# "<restore generation>.<counter>", canonical decimal numbers (app.profile_version.TOKEN).
PROFILE_VERSION = r"^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,17})$"


class ProfileOut(ProfileBody):
    """The profile and its version: send the version back as base_version with the next write."""

    version: str


class ProfileWrite(ProfileBody):
    """A whole profile: every field not sent is cleared (the write replaces the profile, which
    the profile deletion relies on), and the version it was based on."""

    base_version: str = Field(pattern=PROFILE_VERSION)


def _clean_currency(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", value):
        raise ValueError("currency must be a 3-letter ISO code")
    return value


# A client-made identifier: a lowercase UUID, as the server makes them (step D3).
CLIENT_ID = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


class ItemIn(BaseModel):
    # Optional: a device that works offline names the item itself, so its queued changes can
    # refer to it before the server has seen it (plan 4.8.2). 409 id_taken if it was ever used.
    id: str | None = Field(default=None, pattern=CLIENT_ID)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=60)
    primary_color: str | None = Field(default=None, max_length=40)
    secondary_colors: list[str] = Field(default_factory=list, max_length=8)
    # How sure the photo reading was of primary_color (POST /photos/analyze, phase 2), 0 to 1.
    # Leave it empty when the user typed or changed the colour themselves.
    color_confidence: float | None = Field(default=None, ge=0, le=1)
    color_confirmed: bool = False
    status: CreatableStatus = "available"
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    currency: str | None = None

    _currency = field_validator("currency")(_clean_currency)


class ItemPatch(BaseModel):
    # The item version this change was based on (step D1). Required: without it the server answers
    # 428 (base_version_required); it is optional here only so that answer can name the problem.
    base_version: str | None = Field(default=None, pattern=PROFILE_VERSION)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=60)
    primary_color: str | None = Field(default=None, max_length=40)
    secondary_colors: list[str] | None = Field(default=None, max_length=8)
    color_confidence: float | None = Field(default=None, ge=0, le=1)
    color_confirmed: bool | None = None
    status: ItemStatus | None = None
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    currency: str | None = None

    _currency = field_validator("currency")(_clean_currency)


class FieldConflict(BaseModel):
    """A field another write changed since base_version, that this PATCH changed again. This
    PATCH's value was applied (decision 6a); server_value_replaced is the one it replaced."""

    field: str
    server_value_replaced: Any
    your_value: Any


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: str
    primary_color: str | None
    secondary_colors: list[str]
    color_confidence: float | None
    color_confirmed: bool
    status: str
    purchase_date: date | None
    purchase_price: Decimal | None
    currency: str | None
    added_at: datetime
    updated_at: datetime
    wear_count: int
    last_worn_at: date | None
    # Short-lived signed link to the first photo's thumbnail, if the item has a photo.
    cover_thumb_url: str | None = None
    # "<restore generation>.<counter>": send it back as base_version with the next PATCH.
    version: str

    @field_validator("version", mode="before")
    @classmethod
    def _version_token(cls, value: object) -> object:
        if isinstance(value, int) and not isinstance(value, bool):
            from .item_version import token  # imports the settings; schemas stay importable without them

            return token(value)
        return value

    @computed_field
    @property
    def cost_per_wear(self) -> Decimal | None:
        if self.purchase_price is None or self.wear_count <= 0:
            return None
        return (self.purchase_price / self.wear_count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class PhotoOut(BaseModel):
    id: str
    content_type: str
    width: int
    height: int
    size_bytes: int
    created_at: datetime
    # Signed links that expire after a few minutes; ask again for fresh ones.
    url: str
    thumb_url: str


class SuggestedColor(BaseModel):
    """One colour the photo reading found on the item (phase 2, W4)."""

    key: str  # stable: black, grey, white, beige, brown, red, burgundy, pink, orange, yellow, green,
    #           olive, navy, blue, light_blue, purple
    name_ar: str
    name_en: str
    share: float  # of the item's visible area, 0 to 1


QualityFlag = Literal["low_resolution", "too_dark", "too_bright", "blurry", "color_cast", "black_and_white",
                      "item_unclear"]


class PhotoAnalysisOut(BaseModel):
    """A suggestion only: the user confirms or corrects the colour before it is saved. Nothing about
    the photo is kept."""

    # The main colour first, then up to three others that cover a fair part of the item.
    colors: list[SuggestedColor]
    # How sure the reading is of the main colour, 0 to 1; lowered by every quality problem.
    color_confidence: float | None
    # Problems that make the colours less reliable (W3). A warning, never a refusal.
    quality: list[QualityFlag]
    # False when the item could not be told apart from its background and the whole frame was read.
    item_separated: bool


class WearIn(BaseModel):
    worn_on: date | None = None


Occasion = Literal["daily", "work", "event", "travel"]


class OutfitReason(BaseModel):
    """Why the stylist chose an outfit (PRD S9). code: occasion (with occasion), one_colour or
    same_colour (with colour, a palette key), neutrals, not_worn_lately (with item_id and days).
    The screens word them; none is the weather, which the stylist does not know."""

    code: Literal["occasion", "one_colour", "same_colour", "neutrals", "not_worn_lately"]
    occasion: Occasion | None = None
    colour: str | None = None
    item_id: str | None = None
    days: int | None = None


class OutfitOut(BaseModel):
    """One suggested outfit. id names the outfit by its base pieces. missing lists what it lacks
    (feet, top, bottom); empty when it is complete from the person's wardrobe (S3)."""

    id: str
    items: list[ItemOut]
    complete: bool
    missing: list[Literal["feet", "top", "bottom"]]
    reasons: list[OutfitReason]


class OutfitsOut(BaseModel):
    """Today's outfits for an occasion (PRD S1, S2). left_out counts available items whose type
    is not on the quick-pick list, which the stylist cannot place."""

    day: date
    occasion: Occasion
    outfits: list[OutfitOut]
    left_out: int


class OutfitIn(BaseModel):
    """An outfit's items, as the stylist suggested them, worn today (S4)."""

    item_ids: list[str] = Field(min_length=1, max_length=8)


class DismissIn(BaseModel):
    """A suggested outfit turned down (S5), by its id from GET /outfits/today."""

    outfit_id: str = Field(pattern=r"^[0-9a-f]{64}$")


class DonationIn(BaseModel):
    item_ids: list[str] = Field(min_length=1, max_length=100)
    recipient_type: Literal["charity", "person"]
    recipient_name: str | None = Field(default=None, max_length=120)


class DonationOut(BaseModel):
    id: str
    recipient_type: str
    recipient_name: str | None
    confirmed_at: datetime
    item_ids: list[str]


class DashboardOut(BaseModel):
    total_items: int
    active_items: int
    by_status: dict[str, int]
    colors: dict[str, int]
    worn_this_month: int
    usage_ratio: float | None
    # Available items not worn for the account's unworn_days or more (PRD W10); 0 when it is off.
    unworn_items: int = 0
    unworn_days: int = unworn.DEFAULT_DAYS


class ItemPatchOut(ItemOut):
    """The item after a PATCH, and the fields where it replaced another write's value."""

    conflicts: list[FieldConflict] = []


class SettingsOut(BaseModel):
    """The account's settings and their version ("<generation>.<counter>"; decision D-Q4)."""

    locale: Locale
    timezone: str
    unworn_days: int = unworn.DEFAULT_DAYS
    country: str | None = None
    version: str


class SettingsPatch(AccountPatch):
    # Required: without it the server answers 428 (base_version_required), as for an item.
    base_version: str | None = Field(default=None, pattern=PROFILE_VERSION)


class SettingsPatchOut(SettingsOut):
    conflicts: list[FieldConflict] = []


class SyncPhoto(BaseModel):
    """A photo's details for the sync: no links (they expire); ask for them when showing it."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    item_id: str
    content_type: str
    width: int
    height: int
    size_bytes: int
    created_at: datetime


class SyncWear(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    item_id: str
    worn_on: date


class SyncDeleted(BaseModel):
    """A deleted item (its photos and wear logs go with it on the device) or photo."""

    model_config = ConfigDict(from_attributes=True)

    entity_type: Literal["item", "photo"]
    entity_id: str


class SyncChange(BaseModel):
    """One changed row in its current state, at the change number it last took. Exactly one of
    item, photo, wear, deleted and settings is set, as `type` says. A full sync (no cursor)
    always carries the settings, even if they never changed (seq 0)."""

    seq: int
    type: Literal["item", "photo", "wear", "deleted", "settings"]
    item: ItemOut | None = None
    photo: SyncPhoto | None = None
    wear: SyncWear | None = None
    deleted: SyncDeleted | None = None
    settings: SettingsOut | None = None


class SyncPage(BaseModel):
    changes: list[SyncChange]
    # Keep it with the changes applied (in the same local transaction), and send it next time.
    next_cursor: str
    has_more: bool


# The market (phase 4, docs/proposals/phase-4-market.md).
ListingKind = Literal["new", "used", "heritage"]
ReviewStatus = Literal["uploaded", "auto_checked", "content_reviewed", "seller_confirmed", "published",
                       "reserved", "sold", "rejected", "withdrawn", "removed"]


class ListingIn(BaseModel):
    """A listing made from one of the person's wardrobe items (M5). The price is in the seller's
    currency (M8)."""

    item_id: str
    title: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str
    size: str | None = Field(default=None, max_length=20)
    kind: ListingKind

    _currency = field_validator("currency")(_clean_currency)

    @field_validator("title", "description", "size", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        # Surrounding spaces go; a blank title is then refused, a blank description or size is none.
        if isinstance(value, str):
            return value.strip() or None
        return value


class ListingPhotoOut(BaseModel):
    url: str
    thumb_url: str


class MarketStatusOut(BaseModel):
    """Whether the market is open, whether this account may review its listings, and its country."""
    open: bool
    reviewer: bool
    # The account's country (phase 4e), or empty until they choose one: the market's listings
    # and new listings need it (409 country_needed).
    country: str | None = None


class ListingOut(BaseModel):
    """A listing. Others see only published (or reserved) listings, without anything about the seller but
    mine=false. On the seller's own listings (mine=true) item_id, review_status, reject_reason,
    auto_flagged and typed_type are filled; a reviewer sees them too."""

    id: str
    title: str
    description: str | None
    price: Decimal
    currency: str
    # The seller's country when it was listed (phase 4e), an ISO 3166-1 alpha-2 code.
    country: str | None = None
    size: str | None
    kind: ListingKind
    type: str
    colour: str | None
    photos: list[ListingPhotoOut]
    published_at: datetime | None
    mine: bool
    # An order has been accepted (phase 4d): hidden from search, waiting for the sale to complete.
    reserved: bool = False
    # The seller's average rating from buyers of completed orders, to one decimal, and how many
    # ratings there are (phase 4d, M7). Empty with no rating.
    seller_rating: Decimal | None = None
    seller_ratings: int = 0
    # The viewer has already reported this listing (phase 4d, M7).
    reported: bool = False
    item_id: str | None = None
    review_status: ReviewStatus | None = None
    reject_reason: str | None = None
    created_at: datetime | None = None
    # Phase 4g: the automatic check could not vouch for the item (its type is not on the
    # quick-pick list), so a reviewer checks it with this flag; typed_type is the type its seller
    # typed. Filled with the seller's own fields.
    auto_flagged: bool = False
    typed_type: str | None = None


class ReviewIn(BaseModel):
    """A reviewer's content review (M3, step 3), or of a design (H3; notice #219). A rejection
    says why; the seller or the designer sees it."""

    result: Literal["approve", "reject"]
    reason: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _reason_on_reject(self) -> "ReviewIn":
        if self.reason is not None:
            self.reason = self.reason.strip() or None
        if self.result == "reject" and not self.reason:
            raise ValueError("a rejection needs a reason")
        return self


def _strip_message(value: object) -> object:
    # Surrounding spaces and blank lines go; a message of nothing but spaces is then refused.
    return value.strip() if isinstance(value, str) else value


class ConversationStartIn(BaseModel):
    """The buyer's first message about a published listing (M6). Starts the conversation, or adds
    to the one the buyer already has about that listing."""

    listing_id: str
    body: str = Field(min_length=1, max_length=1000)

    _strip = field_validator("body", mode="before")(_strip_message)


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)

    _strip = field_validator("body", mode="before")(_strip_message)


class ReadIn(BaseModel):
    """Everything up to this message number has been read."""

    up_to: int = Field(ge=0)


class MessageOut(BaseModel):
    """A message. mine says whether this person wrote it; nothing else about the sender is shown."""

    n: int
    mine: bool
    body: str
    created_at: datetime


class ConversationOut(BaseModel):
    """A conversation as one side sees it. role is this person's side (buyer or seller); the
    other side is only «the seller» or «the buyer» (D4-Q5). listing_id is empty once the listing
    is gone. open says whether messages can still be sent: while the listing is published or
    reserved."""

    id: str
    listing_id: str | None
    title: str
    role: Literal["buyer", "seller"]
    open: bool
    message_count: int
    unread: int
    created_at: datetime
    last_message_at: datetime


class ConversationDetailOut(ConversationOut):
    """A conversation with its messages, oldest first: the latest ones, or those after `after`."""

    messages: list[MessageOut]


class UnreadOut(BaseModel):
    """Unread messages across every conversation, for a badge."""

    unread: int


OrderStatus = Literal["requested", "accepted", "declined", "cancelled", "completed"]


class OrderIn(BaseModel):
    """The buyer asks to buy a published listing (M6), with an optional note for the seller.
    Payment and handover are agreed between them, outside the app."""

    listing_id: str
    note: str | None = Field(default=None, max_length=300)

    @field_validator("note", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value


class OrderOut(BaseModel):
    """An order as one side sees it. role is this person's side; nothing about the other is shown.
    title, price and currency are the listing's when the order was made. listing_id is empty once
    the listing is gone. cancelled_by says which side cancelled a cancelled order."""

    id: str
    listing_id: str | None
    title: str
    price: Decimal
    currency: str
    note: str | None
    status: OrderStatus
    role: Literal["buyer", "seller"]
    # market: a reviewer removed the listing after a report.
    cancelled_by: Literal["buyer", "seller", "market"] | None
    created_at: datetime
    updated_at: datetime
    # The buyer's rating of the seller, shown to the buyer only.
    rating: "RatingOut | None" = None


def _strip_optional(value: object) -> object:
    if isinstance(value, str):
        return value.strip() or None
    return value


class RatingIn(BaseModel):
    """The buyer rates the seller after a completed order (M7): 1 to 5 stars, optional comment."""

    stars: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=300)

    _strip = field_validator("comment", mode="before")(_strip_optional)


class RatingOut(BaseModel):
    stars: int
    comment: str | None
    created_at: datetime
    updated_at: datetime


ReportReason = Literal["not_clothing", "offensive", "fraud", "duplicate", "other"]


class ReportIn(BaseModel):
    """A report on a listing (M7, X1): a reason from the list, and optional details."""

    reason: ReportReason
    details: str | None = Field(default=None, max_length=300)

    _strip = field_validator("details", mode="before")(_strip_optional)


class ReportOut(BaseModel):
    """A report as its reporter sees it."""

    id: str
    listing_id: str
    reason: ReportReason
    details: str | None
    status: Literal["open", "dismissed", "upheld"]
    created_at: datetime


class ReportReviewOut(ReportOut):
    """An open report for a reviewer, with the listing in full. Nothing about the reporter."""

    listing: ListingOut


class ReportDecisionIn(BaseModel):
    """A reviewer's decision on a report: dismiss it, or remove the listing with a reason the
    seller sees."""

    result: Literal["dismiss", "remove"]
    reason: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _reason_on_remove(self) -> "ReportDecisionIn":
        if self.reason is not None:
            self.reason = self.reason.strip() or None
        if self.result == "remove" and not self.reason:
            raise ValueError("removing a listing needs a reason")
        return self


OrderOut.model_rebuild()


class AdminStatusOut(BaseModel):
    """Whether this account sees the admin panel (DOLAB_ADMINS; phase 4f)."""
    admin: bool


class AdminOverviewOut(BaseModel):
    """The admin panel's counts (X1; phase 4f). Numbers only: nothing about any one person.
    The "today" counts are for the admin's own day, in their time zone."""
    market_open: bool
    users: int
    users_new_7_days: int
    users_new_30_days: int
    items: int
    # Listings by review status (uploaded ... removed); a status with none is left out.
    listings: dict[str, int]
    approved_today: int
    rejected_today: int
    open_reports: int
    # Orders by status (requested, accepted, completed, declined, cancelled).
    orders: dict[str, int]
    donations: int
    donated_items: int


class AdminUserOut(BaseModel):
    """One account in the admin panel's list: who it is and how much it holds, never what (no
    item, photo, message or order)."""
    id: str
    email: str
    created_at: datetime
    country: str | None = None
    locale: str
    # individual, store or designer (M1). An admin makes an account a designer (H3; notice #219).
    account_type: str
    items: int
    listings: int
    open_reports: int


class AccountTypeIn(BaseModel):
    """An admin makes an account a designer, or an individual again (M1, H3; notice #219). The
    store type is not set from here."""
    account_type: Literal["designer", "individual"]


DesignStatus = Literal["waiting", "published", "rejected"]


class DesignIn(BaseModel):
    """A design made from an item in the designer's own wardrobe (H3; notice #219): its photos are
    the item's. country is a country of the heritage content and dress_key, if given, one of its
    dresses. Plain text; no link field."""

    item_id: str
    title: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    country: str
    dress_key: str | None = Field(default=None, max_length=40)

    _country = field_validator("country")(_clean_country)

    @field_validator("title", "description", "dress_key", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        # Surrounding spaces go; a blank title is then refused, a blank description or dress is none.
        if isinstance(value, str):
            return value.strip() or None
        return value


class DesignOut(BaseModel):
    """A design in the "Heritage Renewed" corner (H3; notice #219). Others see only published
    designs, and nothing about the designer but mine=false: an account has no public name, and
    its email address is never shown (as with a listing's seller). On the designer's own designs
    (mine=true) item_id, review_status and reject_reason are filled; a reviewer sees them too.
    published_at is when a reviewer approved it."""

    id: str
    title: str
    description: str | None
    country: str
    dress_key: str | None
    photos: list[ListingPhotoOut]
    created_at: datetime
    published_at: datetime | None
    mine: bool
    item_id: str | None = None
    review_status: DesignStatus | None = None
    reject_reason: str | None = None


class DesignStatusOut(BaseModel):
    """Whether this account may publish designs (an admin made it a designer) and whether it
    reviews them (a market reviewer or an admin). The corner does not depend on the market being
    open."""
    designer: bool
    reviewer: bool
