// Generated from services/api/openapi.json by packages/api-client/generate.py. Do not edit.
// API DOLAB API 0.1.0

export type AccountPatch = {
  country?: string | null;
  locale?: "ar" | "en" | null;
  timezone?: string | null;
  unworn_days?: number | null;
};

/** An admin makes an account a designer, or an individual again (M1, H3; notice #219). The store type is not set from here. */
export type AccountTypeIn = {
  account_type: "designer" | "individual";
};

/** The admin panel's counts (X1; phase 4f). Numbers only: nothing about any one person. The "today" counts are for the admin's own day, in their time zone. */
export type AdminOverviewOut = {
  approved_today: number;
  donated_items: number;
  donations: number;
  items: number;
  listings: Record<string, number>;
  market_open: boolean;
  open_reports: number;
  orders: Record<string, number>;
  rejected_today: number;
  users: number;
  users_new_30_days: number;
  users_new_7_days: number;
};

/** Whether this account sees the admin panel (DOLAB_ADMINS; phase 4f). */
export type AdminStatusOut = {
  admin: boolean;
};

/** One account in the admin panel's list: who it is and how much it holds, never what (no item, photo, message or order). */
export type AdminUserOut = {
  account_type: string;
  country?: string | null;
  created_at: string;
  email: string;
  id: string;
  items: number;
  listings: number;
  locale: string;
  open_reports: number;
};

export type Body_analyze_photo_v1_photos_analyze_post = {
  file: string;
};

export type Body_upload_photo_v1_items__item_id__photos_post = {
  file: string;
};

export type ChangePasswordIn = {
  current_password: string;
  new_password: string;
};

/** A conversation with its messages, oldest first: the latest ones, or those after `after`. */
export type ConversationDetailOut = {
  created_at: string;
  id: string;
  last_message_at: string;
  listing_id: string | null;
  message_count: number;
  messages: MessageOut[];
  open: boolean;
  role: "buyer" | "seller";
  title: string;
  unread: number;
};

/** A conversation as one side sees it. role is this person's side (buyer or seller); the other side is only «the seller» or «the buyer» (D4-Q5). listing_id is empty once the listing is gone. open says whether messages can still be sent: while the listing is published or reserved. */
export type ConversationOut = {
  created_at: string;
  id: string;
  last_message_at: string;
  listing_id: string | null;
  message_count: number;
  open: boolean;
  role: "buyer" | "seller";
  title: string;
  unread: number;
};

/** The buyer's first message about a published listing (M6). Starts the conversation, or adds to the one the buyer already has about that listing. */
export type ConversationStartIn = {
  body: string;
  listing_id: string;
};

export type DashboardOut = {
  active_items: number;
  by_status: Record<string, number>;
  colors: Record<string, number>;
  total_items: number;
  unworn_days?: number;
  unworn_items?: number;
  usage_ratio: number | null;
  worn_this_month: number;
};

/** A design made from an item in the designer's own wardrobe (H3; notice #219): its photos are the item's. country is a country of the heritage content and dress_key, if given, one of its dresses. Plain text; no link field. */
export type DesignIn = {
  country: string;
  description?: string | null;
  dress_key?: string | null;
  item_id: string;
  title: string;
};

/** A design in the "Heritage Renewed" corner (H3; notice #219). Others see only published designs, and nothing about the designer but mine=false: an account has no public name, and its email address is never shown (as with a listing's seller). On the designer's own designs (mine=true) item_id, review_status and reject_reason are filled; a reviewer sees them too. published_at is when a reviewer approved it. */
export type DesignOut = {
  country: string;
  created_at: string;
  description: string | null;
  dress_key: string | null;
  id: string;
  item_id?: string | null;
  mine: boolean;
  photos: ListingPhotoOut[];
  published_at: string | null;
  reject_reason?: string | null;
  review_status?: "waiting" | "published" | "rejected" | null;
  title: string;
};

/** Whether this account may publish designs (an admin made it a designer) and whether it reviews them (a market reviewer or an admin). The corner does not depend on the market being open. */
export type DesignStatusOut = {
  designer: boolean;
  reviewer: boolean;
};

/** A suggested outfit turned down (S5), by its id from GET /outfits/today. */
export type DismissIn = {
  outfit_id: string;
};

export type DonationIn = {
  item_ids: string[];
  recipient_name?: string | null;
  recipient_type: "charity" | "person";
};

export type DonationOut = {
  confirmed_at: string;
  id: string;
  item_ids: string[];
  recipient_name: string | null;
  recipient_type: string;
};

/** A field another write changed since base_version, that this PATCH changed again. This PATCH's value was applied (decision 6a); server_value_replaced is the one it replaced. */
export type FieldConflict = {
  field: string;
  server_value_replaced: unknown;
  your_value: unknown;
};

export type ForgotPasswordIn = {
  email: string;
};

export type HTTPValidationError = {
  detail?: ValidationError[];
};

/** Everything at once, for reading without a connection. */
export type HeritageAllOut = {
  countries: HeritageCountry[];
  version: string;
};

/** One country's traditional dress (H2), with the sources each entry was written from. */
export type HeritageCountry = {
  country: string;
  dresses: HeritageDress[];
};

export type HeritageDress = {
  how_to_wear: HeritageText;
  key: string;
  name: HeritageText;
  occasions: HeritageText;
  origin: HeritageText;
  sources: HeritageSource[];
};

export type HeritageIndexOut = {
  countries: HeritageSummaryOut[];
  version: string;
};

export type HeritageNameOut = {
  key: string;
  name: HeritageText;
};

export type HeritageSource = {
  title: string;
  url: string;
};

/** A country in the list (H1): its code, which the apps name and sort in the reader's language, and the names of its dresses. */
export type HeritageSummaryOut = {
  country: string;
  dresses: HeritageNameOut[];
};

/** One text in both languages. */
export type HeritageText = {
  ar: string;
  en: string;
};

export type ItemIn = {
  category: string;
  color_confidence?: number | null;
  color_confirmed?: boolean;
  currency?: string | null;
  id?: string | null;
  name: string;
  primary_color?: string | null;
  purchase_date?: string | null;
  purchase_price?: number | string | null;
  secondary_colors?: string[];
  status?: "available" | "laundry" | "repair" | "stored" | "lost";
};

export type ItemOut = {
  added_at: string;
  category: string;
  color_confidence: number | null;
  color_confirmed: boolean;
  cost_per_wear: string | null;
  cover_thumb_url?: string | null;
  currency: string | null;
  id: string;
  last_worn_at: string | null;
  name: string;
  primary_color: string | null;
  purchase_date: string | null;
  purchase_price: string | null;
  secondary_colors: string[];
  status: string;
  updated_at: string;
  version: string;
  wear_count: number;
};

export type ItemPatch = {
  base_version?: string | null;
  category?: string | null;
  color_confidence?: number | null;
  color_confirmed?: boolean | null;
  currency?: string | null;
  name?: string | null;
  primary_color?: string | null;
  purchase_date?: string | null;
  purchase_price?: number | string | null;
  secondary_colors?: string[] | null;
  status?: "available" | "laundry" | "repair" | "stored" | "for_sale" | "donated" | "lost" | "sold" | null;
};

/** The item after a PATCH, and the fields where it replaced another write's value. */
export type ItemPatchOut = {
  added_at: string;
  category: string;
  color_confidence: number | null;
  color_confirmed: boolean;
  conflicts?: FieldConflict[];
  cost_per_wear: string | null;
  cover_thumb_url?: string | null;
  currency: string | null;
  id: string;
  last_worn_at: string | null;
  name: string;
  primary_color: string | null;
  purchase_date: string | null;
  purchase_price: string | null;
  secondary_colors: string[];
  status: string;
  updated_at: string;
  version: string;
  wear_count: number;
};

/** A listing made from one of the person's wardrobe items (M5). The price is in the seller's currency (M8). */
export type ListingIn = {
  currency: string;
  description?: string | null;
  item_id: string;
  kind: "new" | "used" | "heritage";
  price: number | string;
  size?: string | null;
  title: string;
};

/** A listing. Others see only published (or reserved) listings, without anything about the seller but mine=false. On the seller's own listings (mine=true) item_id, review_status, reject_reason, auto_flagged and typed_type are filled; a reviewer sees them too. */
export type ListingOut = {
  auto_flagged?: boolean;
  colour: string | null;
  country?: string | null;
  created_at?: string | null;
  currency: string;
  description: string | null;
  id: string;
  item_id?: string | null;
  kind: "new" | "used" | "heritage";
  mine: boolean;
  photos: ListingPhotoOut[];
  price: string;
  published_at: string | null;
  reject_reason?: string | null;
  reported?: boolean;
  reserved?: boolean;
  review_status?: "uploaded" | "auto_checked" | "content_reviewed" | "seller_confirmed" | "published" | "reserved" | "sold" | "rejected" | "withdrawn" | "removed" | null;
  seller_rating?: string | null;
  seller_ratings?: number;
  size: string | null;
  title: string;
  type: string;
  typed_type?: string | null;
};

export type ListingPhotoOut = {
  thumb_url: string;
  url: string;
};

export type LoginIn = {
  email: string;
  password: string;
};

/** Whether the market is open, whether this account may review its listings, and its country. */
export type MarketStatusOut = {
  country?: string | null;
  open: boolean;
  reviewer: boolean;
};

export type MessageIn = {
  body: string;
};

/** A message. mine says whether this person wrote it; nothing else about the sender is shown. */
export type MessageOut = {
  body: string;
  created_at: string;
  mine: boolean;
  n: number;
};

/** The buyer asks to buy a published listing (M6), with an optional note for the seller. Payment and handover are agreed between them, outside the app. */
export type OrderIn = {
  listing_id: string;
  note?: string | null;
};

/** An order as one side sees it. role is this person's side; nothing about the other is shown. title, price and currency are the listing's when the order was made. listing_id is empty once the listing is gone. cancelled_by says which side cancelled a cancelled order. */
export type OrderOut = {
  cancelled_by: "buyer" | "seller" | "market" | null;
  created_at: string;
  currency: string;
  id: string;
  listing_id: string | null;
  note: string | null;
  price: string;
  rating?: RatingOut | null;
  role: "buyer" | "seller";
  status: "requested" | "accepted" | "declined" | "cancelled" | "completed";
  title: string;
  updated_at: string;
};

/** An outfit's items, as the stylist suggested them, worn today (S4). */
export type OutfitIn = {
  item_ids: string[];
};

/** One suggested outfit. id names the outfit by its base pieces. missing lists what it lacks (feet, top, bottom); empty when it is complete from the person's wardrobe (S3). */
export type OutfitOut = {
  complete: boolean;
  id: string;
  items: ItemOut[];
  missing: ("feet" | "top" | "bottom")[];
  reasons: OutfitReason[];
};

/** Why the stylist chose an outfit (PRD S9). code: occasion (with occasion), one_colour or same_colour (with colour, a palette key), neutrals, not_worn_lately (with item_id and days). The screens word them; none is the weather, which the stylist does not know. */
export type OutfitReason = {
  code: "occasion" | "one_colour" | "same_colour" | "neutrals" | "not_worn_lately";
  colour?: string | null;
  days?: number | null;
  item_id?: string | null;
  occasion?: "daily" | "work" | "event" | "travel" | null;
};

/** Today's outfits for an occasion (PRD S1, S2). left_out counts available items whose type is not on the quick-pick list, which the stylist cannot place. */
export type OutfitsOut = {
  day: string;
  left_out: number;
  occasion: "daily" | "work" | "event" | "travel";
  outfits: OutfitOut[];
};

/** A suggestion only: the user confirms or corrects the colour before it is saved. Nothing about the photo is kept. */
export type PhotoAnalysisOut = {
  color_confidence: number | null;
  colors: SuggestedColor[];
  item_separated: boolean;
  quality: ("low_resolution" | "too_dark" | "too_bright" | "blurry" | "color_cast" | "black_and_white" | "item_unclear")[];
};

export type PhotoOut = {
  content_type: string;
  created_at: string;
  height: number;
  id: string;
  size_bytes: number;
  thumb_url: string;
  url: string;
  width: number;
};

/** The profile and its version: send the version back as base_version with the next write. */
export type ProfileOut = {
  body_shape?: string | null;
  face_shape?: string | null;
  height_cm?: number | null;
  usual_size?: string | null;
  version: string;
  weight_kg?: number | null;
};

/** A whole profile: every field not sent is cleared (the write replaces the profile, which the profile deletion relies on), and the version it was based on. */
export type ProfileWrite = {
  base_version: string;
  body_shape?: string | null;
  face_shape?: string | null;
  height_cm?: number | null;
  usual_size?: string | null;
  weight_kg?: number | null;
};

/** The buyer rates the seller after a completed order (M7): 1 to 5 stars, optional comment. */
export type RatingIn = {
  comment?: string | null;
  stars: number;
};

export type RatingOut = {
  comment: string | null;
  created_at: string;
  stars: number;
  updated_at: string;
};

/** Everything up to this message number has been read. */
export type ReadIn = {
  up_to: number;
};

export type RefreshIn = {
  refresh_token: string;
};

export type RegisterIn = {
  email: string;
  locale?: "ar" | "en";
  password: string;
  timezone?: string;
};

/** A reviewer's decision on a report: dismiss it, or remove the listing with a reason the seller sees. */
export type ReportDecisionIn = {
  reason?: string | null;
  result: "dismiss" | "remove";
};

/** A report on a listing (M7, X1): a reason from the list, and optional details. */
export type ReportIn = {
  details?: string | null;
  reason: "not_clothing" | "offensive" | "fraud" | "duplicate" | "other";
};

/** A report as its reporter sees it. */
export type ReportOut = {
  created_at: string;
  details: string | null;
  id: string;
  listing_id: string;
  reason: "not_clothing" | "offensive" | "fraud" | "duplicate" | "other";
  status: "open" | "dismissed" | "upheld";
};

/** An open report for a reviewer, with the listing in full. Nothing about the reporter. */
export type ReportReviewOut = {
  created_at: string;
  details: string | null;
  id: string;
  listing: ListingOut;
  listing_id: string;
  reason: "not_clothing" | "offensive" | "fraud" | "duplicate" | "other";
  status: "open" | "dismissed" | "upheld";
};

export type ResetPasswordIn = {
  new_password: string;
  token: string;
};

/** A reviewer's content review (M3, step 3), or of a design (H3; notice #219). A rejection says why; the seller or the designer sees it. */
export type ReviewIn = {
  reason?: string | null;
  result: "approve" | "reject";
};

/** The account's settings and their version ("<generation>.<counter>"; decision D-Q4). */
export type SettingsOut = {
  country?: string | null;
  locale: "ar" | "en";
  timezone: string;
  unworn_days?: number;
  version: string;
};

export type SettingsPatch = {
  base_version?: string | null;
  country?: string | null;
  locale?: "ar" | "en" | null;
  timezone?: string | null;
  unworn_days?: number | null;
};

export type SettingsPatchOut = {
  conflicts?: FieldConflict[];
  country?: string | null;
  locale: "ar" | "en";
  timezone: string;
  unworn_days?: number;
  version: string;
};

/** One colour the photo reading found on the item (phase 2, W4). */
export type SuggestedColor = {
  key: string;
  name_ar: string;
  name_en: string;
  share: number;
};

/** One changed row in its current state, at the change number it last took. Exactly one of item, photo, wear, deleted and settings is set, as `type` says. A full sync (no cursor) always carries the settings, even if they never changed (seq 0). */
export type SyncChange = {
  deleted?: SyncDeleted | null;
  item?: ItemOut | null;
  photo?: SyncPhoto | null;
  seq: number;
  settings?: SettingsOut | null;
  type: "item" | "photo" | "wear" | "deleted" | "settings";
  wear?: SyncWear | null;
};

/** A deleted item (its photos and wear logs go with it on the device) or photo. */
export type SyncDeleted = {
  entity_id: string;
  entity_type: "item" | "photo";
};

export type SyncPage = {
  changes: SyncChange[];
  has_more: boolean;
  next_cursor: string;
};

/** A photo's details for the sync: no links (they expire); ask for them when showing it. */
export type SyncPhoto = {
  content_type: string;
  created_at: string;
  height: number;
  id: string;
  item_id: string;
  size_bytes: number;
  width: number;
};

export type SyncWear = {
  id: string;
  item_id: string;
  worn_on: string;
};

export type TokenOut = {
  access_token: string;
  expires_in: number;
  refresh_token: string;
  token_type?: string;
};

/** Unread messages across every conversation, for a badge. */
export type UnreadOut = {
  unread: number;
};

export type UserOut = {
  account_type: string;
  country?: string | null;
  email: string;
  id: string;
  locale: string;
  timezone: string;
  unworn_days: number;
};

export type ValidationError = {
  ctx?: Record<string, unknown>;
  input?: unknown;
  loc: (string | number)[];
  msg: string;
  type: string;
};

export type WearIn = {
  worn_on?: string | null;
};

/** Every operation: its path, method, request body, query and answer. */
export type Paths = {
  "/health": {
    get: { answer: Record<string, string | number> };
  };
  "/v1/admin": {
    get: { answer: AdminStatusOut };
  };
  "/v1/admin/designs": {
    get: { answer: DesignOut[] };
  };
  "/v1/admin/designs/{design_id}": {
    post: { body: ReviewIn; answer: DesignOut };
  };
  "/v1/admin/overview": {
    get: { answer: AdminOverviewOut };
  };
  "/v1/admin/reports": {
    get: { answer: ReportReviewOut[] };
  };
  "/v1/admin/reports/{report_id}": {
    post: { body: ReportDecisionIn; answer: ReportOut };
  };
  "/v1/admin/reviews": {
    get: { answer: ListingOut[] };
  };
  "/v1/admin/reviews/{listing_id}": {
    post: { body: ReviewIn; answer: ListingOut };
  };
  "/v1/admin/users": {
    get: { query: { q?: string | null; offset?: number; limit?: number }; answer: AdminUserOut[] };
  };
  "/v1/admin/users/{user_id}/account-type": {
    put: { body: AccountTypeIn; answer: AdminUserOut };
  };
  "/v1/auth/login": {
    post: { body: LoginIn; answer: TokenOut };
  };
  "/v1/auth/logout": {
    post: { body: RefreshIn; answer: void };
  };
  "/v1/auth/password/forgot": {
    post: { body: ForgotPasswordIn; answer: Record<string, string> };
  };
  "/v1/auth/password/reset": {
    post: { body: ResetPasswordIn; answer: void };
  };
  "/v1/auth/refresh": {
    post: { body: RefreshIn; answer: TokenOut };
  };
  "/v1/auth/register": {
    post: { body: RegisterIn; answer: UserOut };
  };
  "/v1/conversations": {
    get: { query: { listing_id?: string | null; offset?: number; limit?: number }; answer: ConversationOut[] };
    post: { body: ConversationStartIn; answer: ConversationOut };
  };
  "/v1/conversations/unread": {
    get: { answer: UnreadOut };
  };
  "/v1/conversations/{conversation_id}": {
    get: { query: { after?: number | null; limit?: number }; answer: ConversationDetailOut };
  };
  "/v1/conversations/{conversation_id}/messages": {
    post: { body: MessageIn; answer: MessageOut };
  };
  "/v1/conversations/{conversation_id}/read": {
    post: { body: ReadIn; answer: ConversationOut };
  };
  "/v1/designs": {
    get: { query: { country?: string | null; offset?: number; limit?: number }; answer: DesignOut[] };
    post: { body: DesignIn; answer: DesignOut };
  };
  "/v1/designs/mine": {
    get: { answer: DesignOut[] };
  };
  "/v1/designs/status": {
    get: { answer: DesignStatusOut };
  };
  "/v1/designs/{design_id}": {
    get: { answer: DesignOut };
    delete: { answer: void };
  };
  "/v1/donations": {
    get: { answer: DonationOut[] };
    post: { body: DonationIn; answer: DonationOut };
  };
  "/v1/heritage": {
    get: { answer: HeritageIndexOut };
  };
  "/v1/heritage/all": {
    get: { answer: HeritageAllOut };
  };
  "/v1/heritage/{country}": {
    get: { answer: HeritageCountry };
  };
  "/v1/items": {
    get: { query: { status?: "available" | "laundry" | "repair" | "stored" | "for_sale" | "donated" | "lost" | "sold" | null; category?: string | null; color?: string | null; q?: string | null; type?: string | null; colour?: string | null; unworn?: boolean; limit?: number; offset?: number }; answer: ItemOut[] };
    post: { body: ItemIn; answer: ItemOut };
  };
  "/v1/items/{item_id}": {
    get: { answer: ItemOut };
    patch: { body: ItemPatch; answer: ItemPatchOut };
    delete: { answer: void };
  };
  "/v1/items/{item_id}/history": {
    get: { answer: Record<string, unknown>[] };
  };
  "/v1/items/{item_id}/photos": {
    get: { answer: PhotoOut[] };
    post: { body: Body_upload_photo_v1_items__item_id__photos_post; answer: PhotoOut };
  };
  "/v1/items/{item_id}/photos/{photo_id}": {
    delete: { answer: void };
  };
  "/v1/items/{item_id}/wear": {
    post: { body: WearIn | null; answer: ItemOut };
  };
  "/v1/listings": {
    get: { query: { q?: string | null; type?: string | null; colour?: string | null; size?: string | null; kind?: "new" | "used" | "heritage" | null; currency?: string | null; price_min?: number | string | null; price_max?: number | string | null; offset?: number; limit?: number }; answer: ListingOut[] };
    post: { body: ListingIn; answer: ListingOut };
  };
  "/v1/listings/mine": {
    get: { answer: ListingOut[] };
  };
  "/v1/listings/{listing_id}": {
    get: { answer: ListingOut };
  };
  "/v1/listings/{listing_id}/confirm": {
    post: { answer: ListingOut };
  };
  "/v1/listings/{listing_id}/report": {
    post: { body: ReportIn; answer: ReportOut };
  };
  "/v1/listings/{listing_id}/withdraw": {
    post: { answer: ListingOut };
  };
  "/v1/market": {
    get: { answer: MarketStatusOut };
  };
  "/v1/me": {
    get: { answer: UserOut };
    patch: { body: AccountPatch; answer: UserOut };
    delete: { answer: void };
  };
  "/v1/me/dashboard": {
    get: { answer: DashboardOut };
  };
  "/v1/me/export": {
    get: { answer: Record<string, unknown> };
  };
  "/v1/me/export.zip": {
    get: { answer: void };
  };
  "/v1/me/password": {
    post: { body: ChangePasswordIn; answer: TokenOut };
  };
  "/v1/me/profile": {
    get: { answer: ProfileOut };
    put: { body: ProfileWrite; answer: ProfileOut };
    delete: { answer: void };
  };
  "/v1/me/settings": {
    get: { answer: SettingsOut };
    patch: { body: SettingsPatch; answer: SettingsPatchOut };
  };
  "/v1/media/{photo_id}/{variant}": {
    get: { query: { exp: number; sig: string }; answer: void };
  };
  "/v1/orders": {
    get: { query: { role?: "buyer" | "seller" | null; listing_id?: string | null; offset?: number; limit?: number }; answer: OrderOut[] };
    post: { body: OrderIn; answer: OrderOut };
  };
  "/v1/orders/{order_id}": {
    get: { answer: OrderOut };
  };
  "/v1/orders/{order_id}/accept": {
    post: { answer: OrderOut };
  };
  "/v1/orders/{order_id}/cancel": {
    post: { answer: OrderOut };
  };
  "/v1/orders/{order_id}/complete": {
    post: { answer: OrderOut };
  };
  "/v1/orders/{order_id}/decline": {
    post: { answer: OrderOut };
  };
  "/v1/orders/{order_id}/rating": {
    put: { body: RatingIn; answer: OrderOut };
    delete: { answer: void };
  };
  "/v1/outfits/dismiss": {
    post: { body: DismissIn; answer: void };
  };
  "/v1/outfits/today": {
    get: { query: { occasion?: "daily" | "work" | "event" | "travel" }; answer: OutfitsOut };
  };
  "/v1/outfits/wear": {
    post: { body: OutfitIn; answer: ItemOut[] };
  };
  "/v1/photos/analyze": {
    post: { body: Body_analyze_photo_v1_photos_analyze_post; answer: PhotoAnalysisOut };
  };
  "/v1/sync": {
    get: { query: { cursor?: string | null; limit?: number }; answer: SyncPage };
  };
};
