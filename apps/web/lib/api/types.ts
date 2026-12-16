/**
 * Types of the current API (services/api/app/schemas.py), written by hand.
 * Replaced by the generated client after step E; nothing outside lib/api should depend on how
 * these are produced.
 */
export type Locale = "ar" | "en";

export const ITEM_STATUSES = [
  "available", "laundry", "repair", "stored", "for_sale", "donated", "lost", "sold",
] as const;
export type ItemStatus = (typeof ITEM_STATUSES)[number];

/** Statuses an item may be created with (for_sale, sold and donated come from the market and donations). */
export const CREATABLE_STATUSES = ["available", "laundry", "repair", "stored", "lost"] as const;
export type CreatableStatus = (typeof CREATABLE_STATUSES)[number];

export type User = {
  id: string;
  email: string;
  locale: Locale;
  timezone: string;
  /** Days without wearing before an available item shows as unworn (PRD W10); 0: never. */
  unworn_days: number;
  /** The country the person is in, for the market (phase 4e); empty until they choose it. */
  country?: string | null;
  account_type: string;
};

export type RegisterInput = {
  email: string;
  password: string;
  locale: Locale;
  timezone: string;
};

export type Item = {
  id: string;
  name: string;
  category: string;
  primary_color: string | null;
  secondary_colors: string[];
  color_confidence: number | null;
  color_confirmed: boolean;
  status: ItemStatus;
  purchase_date: string | null;
  /** A decimal sent as a string, e.g. "45.50". */
  purchase_price: string | null;
  currency: string | null;
  added_at: string;
  updated_at: string;
  wear_count: number;
  last_worn_at: string | null;
  /** Relative signed path; resolve with mediaUrl(). Expires after a few minutes. */
  cover_thumb_url: string | null;
  /**
   * "<generation>.<counter>", opaque: send it back as it is, as base_version with the next change
   * (step D1, docs/proposals/step-d-sync-contract.md).
   */
  version: string;
};

/** A field another device changed since the version a change was based on; the change still won. */
export type FieldConflict = { field: string; server_value_replaced: unknown; your_value: unknown };

/** The item after a change, and the fields where it replaced another device's value. */
export type ItemUpdate = Item & { conflicts: FieldConflict[] };

export type ItemInput = {
  name: string;
  category: string;
  primary_color?: string | null;
  secondary_colors?: string[];
  /** How sure the photo reading was of primary_color, 0 to 1; null when the user set the colour. */
  color_confidence?: number | null;
  color_confirmed?: boolean;
  status?: CreatableStatus;
  purchase_date?: string | null;
  purchase_price?: string | null;
  currency?: string | null;
};

/** One colour the photo reading found (POST /v1/photos/analyze, phase 2). */
export type SuggestedColor = { key: string; name_ar: string; name_en: string; share: number };

export const QUALITY_FLAGS = [
  "low_resolution", "too_dark", "too_bright", "blurry", "color_cast", "black_and_white", "item_unclear",
] as const;
export type QualityFlag = (typeof QUALITY_FLAGS)[number];

/** A suggestion only: the user confirms or corrects the colour. The server keeps nothing. */
export type PhotoAnalysis = {
  /** The main colour first. */
  colors: SuggestedColor[];
  color_confidence: number | null;
  quality: QualityFlag[];
  item_separated: boolean;
};

export type Photo = {
  id: string;
  content_type: string;
  width: number;
  height: number;
  size_bytes: number;
  created_at: string;
  url: string;
  thumb_url: string;
};

/** Session answer from the web's own session routes: the refresh token never reaches the page. */
export type AccessToken = {
  access_token: string;
  expires_in: number;
};

/** Fields a PATCH may change. Status changes follow the server's transition table (lib/status.ts). */
export type ItemPatch = Partial<Pick<Item, "name" | "category" | "primary_color" | "status" | "purchase_date" | "purchase_price" | "currency">>;

export type StatusChange = {
  from_status: ItemStatus | null;
  to_status: ItemStatus;
  /** created, user, donation, donation_cancelled, listing */
  reason: string;
  ref_id: string | null;
  changed_at: string;
};

/** Body details; every field optional (PRD 4.4). Saving replaces all of them. */
export type ProfileFields = {
  height_cm: number | null;
  weight_kg: number | null;
  usual_size: string | null;
  body_shape: string | null;
  face_shape: string | null;
};

/**
 * The profile as the server sends it, with its version ("<generation>.<counter>", opaque: send it
 * back as it is). A save based on a version that changed meanwhile is refused with 409
 * profile_version_conflict (docs/proposals/profile-deletion-ledger-v2.md, section 3).
 */
export type Profile = ProfileFields & { version: string };

export type Dashboard = {
  total_items: number;
  /** Items not donated, lost or sold. */
  active_items: number;
  by_status: Partial<Record<ItemStatus, number>>;
  colors: Record<string, number>;
  /** Active items worn at least once this month (in the user's time zone). */
  worn_this_month: number;
  usage_ratio: number | null;
  /** Available items not worn for `unworn_days` or more (PRD W10); 0 when that setting is 0. */
  unworn_items: number;
  unworn_days: number;
};
