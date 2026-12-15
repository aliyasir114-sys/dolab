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
  | "uploaded" | "auto_checked" | "content_reviewed" | "seller_confirmed" | "published" | "rejected" | "withdrawn";

/** Steps in which the listing is still going: its item is for sale. */
export const OPEN_STEPS: readonly ReviewStatus[] = ["uploaded", "auto_checked", "content_reviewed", "seller_confirmed", "published"];

export type Listing = {
  id: string;
  title: string;
  description: string | null;
  /** A decimal string, in the seller's currency. */
  price: string;
  currency: string;
  size: string | null;
  kind: ListingKind;
  /** A quick-pick type key (lib/item-types.ts). */
  type: string;
  /** A palette key (lib/stylist.ts PALETTE_NAMES), or null. */
  colour: string | null;
  photos: { url: string; thumb_url: string }[];
  published_at: string | null;
  mine: boolean;
  /** Filled on the person's own listings, and for a reviewer. */
  item_id?: string | null;
  review_status?: ReviewStatus | null;
  reject_reason?: string | null;
  created_at?: string | null;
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

/** True when the market answers; false when the server keeps it closed (404). */
export type MarketStatus = { open: boolean; reviewer: boolean };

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
