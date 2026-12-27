import type { ApiClient } from "./client.ts";
import type { Item } from "./types.ts";

/**
 * Donations (PRD 4.8, D1–D3, D5, D7). The server moves the items to "donated" and out of outfit
 * suggestions in one step (services/api/app/routers/donations.py). There is no undo on the
 * A donation can be taken back for 24 hours (Ali, 2026-12-27): `cancellable_until` says until when.
 */
export type RecipientType = "charity" | "person";

export type Donation = {
  id: string;
  recipient_type: RecipientType;
  recipient_name: string | null;
  confirmed_at: string;
  item_ids: string[];
  /** Until when cancelDonation takes it back: 24 hours after confirmed_at. */
  cancellable_until: string;
};

/** 409 when the 24 hours are over. */
export const UNDO_WINDOW_PASSED = "undo_window_passed";

/** The most items in one donation, as the server allows (DonationIn.item_ids). */
export const MAX_DONATION_ITEMS = 100;
/** The longest recipient name the server keeps. */
export const MAX_RECIPIENT_NAME = 120;

export async function donate(
  api: ApiClient,
  itemIds: string[],
  recipientType: RecipientType,
  recipientName: string,
): Promise<Donation> {
  const name = recipientName.trim();
  return (await api.request<Donation>("POST", "/donations", {
    json: { item_ids: itemIds, recipient_type: recipientType, recipient_name: name || null },
  })).data;
}

export async function listDonations(api: ApiClient): Promise<Donation[]> {
  return (await api.request<Donation[]>("GET", "/donations")).data;
}

/** Take a donation back: each item returns to the status it had. Returns the items. */
export async function cancelDonation(api: ApiClient, id: string): Promise<Item[]> {
  return (await api.request<Item[]>("POST", `/donations/${encodeURIComponent(id)}/cancel`)).data;
}

/** Whether a donation can still be taken back at this moment. */
export function canCancel(donation: Donation, now: Date = new Date()): boolean {
  return now.getTime() < Date.parse(donation.cancellable_until);
}
