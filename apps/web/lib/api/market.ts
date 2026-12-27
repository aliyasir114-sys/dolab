import type { ApiClient } from "./client.ts";
import { ApiError } from "./errors.ts";

/**
 * The market (phase 4, PRD M2–M5, M8): listings made from wardrobe items, a publishing cycle on
 * the server (services/api/app/market.py, docs/proposals/phase-4-market.md) and search. Every
 * market path answers 404 while the server keeps the market closed.
 */
export const KINDS = ["new", "used", "heritage"] as const;
export type ListingKind = (typeof KINDS)[number];

export type ReviewStatus =
  | "uploaded" | "auto_checked" | "content_reviewed" | "seller_confirmed" | "published" | "reserved"
  | "sold" | "rejected" | "withdrawn" | "removed";

/** Steps in which the listing is still going: its item is for sale, and the seller can withdraw it. */
export const OPEN_STEPS: readonly ReviewStatus[] = [
  "uploaded", "auto_checked", "content_reviewed", "seller_confirmed", "published", "reserved",
];

/** Steps in which others see the listing in the market: buyers can write about it or order it. */
export const VISIBLE_STEPS: readonly ReviewStatus[] = ["published", "reserved"];

export type Listing = {
  id: string;
  title: string;
  description: string | null;
  /** A decimal string, in the seller's currency. */
  price: string;
  currency: string;
  size: string | null;
  kind: ListingKind;
  /** A quick-pick type key (lib/item-types.ts), or OTHER_TYPE (lib/market.ts). */
  type: string;
  /** A palette key (lib/stylist.ts PALETTE_NAMES), or null. */
  colour: string | null;
  photos: { url: string; thumb_url: string }[];
  published_at: string | null;
  mine: boolean;
  /** The seller accepted an order: no new orders until it is cancelled or done. */
  reserved?: boolean;
  /** The seller's average rating to one decimal (a decimal string), and how many ratings. */
  seller_rating?: string | null;
  seller_ratings?: number;
  /** This person already reported the listing. */
  reported?: boolean;
  /** Filled on the person's own listings, and for a reviewer. */
  item_id?: string | null;
  review_status?: ReviewStatus | null;
  reject_reason?: string | null;
  created_at?: string | null;
  /** Phase 4g: the automatic check could not vouch for the item, so the reviewer checks it with
   * this flag; typed_type is the type its seller typed. Filled with the seller's own fields. */
  auto_flagged?: boolean;
  typed_type?: string | null;
};

export type ListingInput = {
  item_id: string;
  title: string;
  description?: string;
  price: string;
  currency: string;
  size?: string;
  kind: ListingKind;
};

export type ListingSearch = {
  q?: string;
  type?: string;
  colour?: string;
  size?: string;
  kind?: ListingKind;
  currency?: string;
  price_min?: string;
  price_max?: string;
  offset?: number;
  limit?: number;
};

export const PAGE_SIZE = 24;

/**
 * Whether the server has opened the market, whether this account reviews it, and the account's
 * country (phase 4e), without which the market answers 409 country_needed.
 */
/** reports: decides reports (a reviewer, or a report follower of the team; notice #206). */
export type MarketStatus = { open: boolean; reviewer: boolean; reports?: boolean; country?: string | null };

/** The market's 409 codes for the country (phase 4e). */
export const COUNTRY_NEEDED = "country_needed";
export const OTHER_COUNTRY = "other_country";

/** Whether the market is open and this account reviews it. Answers even while the market is closed. */
export async function marketStatus(api: ApiClient): Promise<MarketStatus> {
  return (await api.request<MarketStatus>("GET", "/market")).data;
}

export async function searchListings(api: ApiClient, search: ListingSearch): Promise<{ listings: Listing[]; total: number }> {
  const query: Record<string, string | number | undefined> = {};
  for (const [key, given] of Object.entries(search)) {
    const value = typeof given === "string" ? given.trim() : given;
    if (value !== undefined && value !== "") query[key] = value;
  }
  const answer = await api.request<Listing[]>("GET", "/listings", { query });
  const total = Number(answer.headers.get("X-Total-Count") ?? answer.data.length);
  return { listings: answer.data, total: Number.isFinite(total) ? total : answer.data.length };
}

export async function myListings(api: ApiClient): Promise<Listing[]> {
  return (await api.request<Listing[]>("GET", "/listings/mine")).data;
}

export async function getListing(api: ApiClient, id: string): Promise<Listing> {
  return (await api.request<Listing>("GET", `/listings/${encodeURIComponent(id)}`)).data;
}

export async function createListing(api: ApiClient, input: ListingInput): Promise<Listing> {
  return (await api.request<Listing>("POST", "/listings", { json: input })).data;
}

export async function confirmListing(api: ApiClient, id: string): Promise<Listing> {
  return (await api.request<Listing>("POST", `/listings/${encodeURIComponent(id)}/confirm`)).data;
}

export async function withdrawListing(api: ApiClient, id: string): Promise<Listing> {
  return (await api.request<Listing>("POST", `/listings/${encodeURIComponent(id)}/withdraw`)).data;
}

/** Listings waiting for a reviewer (403 for anyone who is not one). */
export async function reviewQueue(api: ApiClient): Promise<Listing[]> {
  return (await api.request<Listing[]>("GET", "/admin/reviews")).data;
}

export async function reviewListing(api: ApiClient, id: string, result: "approve" | "reject", reason?: string): Promise<Listing> {
  return (await api.request<Listing>("POST", `/admin/reviews/${encodeURIComponent(id)}`, { json: { result, reason } })).data;
}

// Conversations (phase 4d, PRD M6). The other side is only «the seller» or «the buyer» (D4-Q5).

export type Role = "buyer" | "seller";

export type Message = { n: number; mine: boolean; body: string; created_at: string };

export type Conversation = {
  id: string;
  /** Empty once the listing is gone. */
  listing_id: string | null;
  title: string;
  role: Role;
  /** Messages can still be sent: while the listing is published or reserved. */
  open: boolean;
  message_count: number;
  unread: number;
  created_at: string;
  last_message_at: string;
};

export type ConversationDetail = Conversation & { messages: Message[] };

export const MESSAGE_MAX = 1000;
export const CONVERSATIONS_PAGE = 50;

/** The buyer's first message about a listing: starts the conversation, or adds to theirs. */
export async function startConversation(api: ApiClient, listingId: string, body: string): Promise<Conversation> {
  return (await api.request<Conversation>("POST", "/conversations", { json: { listing_id: listingId, body: body.trim() } })).data;
}

export async function listConversations(
  api: ApiClient, options: { listingId?: string; offset?: number; limit?: number } = {},
): Promise<{ conversations: Conversation[]; total: number }> {
  const query: Record<string, string | number> = {};
  if (options.listingId) query.listing_id = options.listingId;
  if (options.offset) query.offset = options.offset;
  if (options.limit) query.limit = options.limit;
  const answer = await api.request<Conversation[]>("GET", "/conversations", { query });
  const total = Number(answer.headers.get("X-Total-Count") ?? answer.data.length);
  return { conversations: answer.data, total: Number.isFinite(total) ? total : answer.data.length };
}

/** Unread messages across every conversation, for a badge. */
export async function unreadMessages(api: ApiClient): Promise<number> {
  return (await api.request<{ unread: number }>("GET", "/conversations/unread")).data.unread;
}

/** A conversation with its latest messages, or only those after message number `after`. */
export async function getConversation(api: ApiClient, id: string, after?: number): Promise<ConversationDetail> {
  const query = after ? { after } : undefined;
  return (await api.request<ConversationDetail>("GET", `/conversations/${encodeURIComponent(id)}`, { query })).data;
}

export async function sendMessage(api: ApiClient, id: string, body: string): Promise<Message> {
  return (await api.request<Message>("POST", `/conversations/${encodeURIComponent(id)}/messages`, { json: { body: body.trim() } })).data;
}

export async function markRead(api: ApiClient, id: string, upTo: number): Promise<Conversation> {
  return (await api.request<Conversation>("POST", `/conversations/${encodeURIComponent(id)}/read`, { json: { up_to: upTo } })).data;
}

// Orders (phase 4d, PRD M6). Payment and handover are agreed between the two, outside the app.

export type OrderStatus = "requested" | "accepted" | "declined" | "cancelled" | "completed";
export type OrderAction = "accept" | "decline" | "cancel" | "complete";

export type Rating = { stars: number; comment: string | null; created_at: string; updated_at: string };

export type Order = {
  id: string;
  listing_id: string | null;
  title: string;
  /** A decimal string: the listing's price when the order was made. */
  price: string;
  currency: string;
  note: string | null;
  status: OrderStatus;
  role: Role;
  /** Who cancelled a cancelled order; market: a reviewer removed the listing after a report. */
  cancelled_by: Role | "market" | null;
  created_at: string;
  updated_at: string;
  /** The buyer's rating of the seller, shown to the buyer only. */
  rating?: Rating | null;
};

export const NOTE_MAX = 300;

export async function placeOrder(api: ApiClient, listingId: string, note?: string): Promise<Order> {
  const json: { listing_id: string; note?: string } = { listing_id: listingId };
  if (note?.trim()) json.note = note.trim();
  return (await api.request<Order>("POST", "/orders", { json })).data;
}

export async function listOrders(
  api: ApiClient, options: { role?: Role; listingId?: string; offset?: number; limit?: number } = {},
): Promise<{ orders: Order[]; total: number }> {
  const query: Record<string, string | number> = {};
  if (options.role) query.role = options.role;
  if (options.listingId) query.listing_id = options.listingId;
  if (options.offset) query.offset = options.offset;
  if (options.limit) query.limit = options.limit;
  const answer = await api.request<Order[]>("GET", "/orders", { query });
  const total = Number(answer.headers.get("X-Total-Count") ?? answer.data.length);
  return { orders: answer.data, total: Number.isFinite(total) ? total : answer.data.length };
}

export async function orderAction(api: ApiClient, id: string, action: OrderAction): Promise<Order> {
  return (await api.request<Order>("POST", `/orders/${encodeURIComponent(id)}/${action}`)).data;
}

// Ratings (phase 4d, PRD M7): the buyer rates the seller after a completed order.

export const COMMENT_MAX = 300;

/** Creates or changes the order's one rating; answers with the order, rating included. */
export async function rateOrder(api: ApiClient, id: string, stars: number, comment?: string): Promise<Order> {
  const json: { stars: number; comment?: string } = { stars };
  if (comment?.trim()) json.comment = comment.trim();
  return (await api.request<Order>("PUT", `/orders/${encodeURIComponent(id)}/rating`, { json })).data;
}

export async function removeRating(api: ApiClient, id: string): Promise<void> {
  await api.request<void>("DELETE", `/orders/${encodeURIComponent(id)}/rating`);
}

// Reports (phase 4d, PRD M7, X1).

export const REPORT_REASONS = ["not_clothing", "offensive", "fraud", "duplicate", "other"] as const;
export type ReportReason = (typeof REPORT_REASONS)[number];

export type Report = {
  id: string;
  listing_id: string;
  reason: ReportReason;
  details: string | null;
  status: "open" | "dismissed" | "upheld";
  created_at: string;
};

/** An open report for a reviewer, with the listing in full and nothing about the reporter. */
export type ReportForReview = Report & { listing: Listing };

export const DETAILS_MAX = 300;

export async function reportListing(api: ApiClient, listingId: string, reason: ReportReason, details?: string): Promise<Report> {
  const json: { reason: ReportReason; details?: string } = { reason };
  if (details?.trim()) json.details = details.trim();
  return (await api.request<Report>("POST", `/listings/${encodeURIComponent(listingId)}/report`, { json })).data;
}

/** Open reports, oldest first (403 for anyone who is not a reviewer). */
export async function reportQueue(api: ApiClient): Promise<ReportForReview[]> {
  return (await api.request<ReportForReview[]>("GET", "/admin/reports")).data;
}

export async function decideReport(api: ApiClient, id: string, result: "dismiss" | "remove", reason?: string): Promise<Report> {
  const json: { result: "dismiss" | "remove"; reason?: string } = { result };
  if (result === "remove" && reason?.trim()) json.reason = reason.trim();
  return (await api.request<Report>("POST", `/admin/reports/${encodeURIComponent(id)}`, { json })).data;
}
