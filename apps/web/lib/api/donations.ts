import type { ApiClient } from "./client.ts";

/**
 * Donations (PRD 4.8, D1–D3, D5, D7). The server moves the items to "donated" and out of outfit
 * suggestions in one step (services/api/app/routers/donations.py). There is no undo on the
 * server yet, so the page asks before it sends.
 */
export type RecipientType = "charity" | "person";

export type Donation = {
  id: string;
  recipient_type: RecipientType;
  recipient_name: string | null;
  confirmed_at: string;
  item_ids: string[];
};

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
