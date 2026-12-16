import type { ApiClient } from "./client.ts";
import type { Item } from "./types.ts";

/**
 * The stylist (phase 3, PRD S1–S5, S9, S10): today's outfits from the person's available items,
 * by rules on the server (services/api/app/stylist.py, docs/proposals/phase-3-stylist.md).
 */
export const OCCASIONS = ["daily", "work", "event", "travel"] as const;
export type Occasion = (typeof OCCASIONS)[number];

/** A piece the outfit lacks: shoes, a top or a bottom. */
export type MissingPiece = "feet" | "top" | "bottom";

/**
 * Why the stylist chose an outfit. colour is a palette key (black, red…); item_id and days come
 * with not_worn_lately. None is the weather, which the stylist does not know.
 */
export type OutfitReason = {
  code: "occasion" | "one_colour" | "same_colour" | "neutrals" | "not_worn_lately";
  occasion?: Occasion | null;
  colour?: string | null;
  item_id?: string | null;
  days?: number | null;
};

export type Outfit = {
  /** Names the outfit by its main pieces; send it back to turn the outfit down. */
  id: string;
  items: Item[];
  complete: boolean;
  missing: MissingPiece[];
  reasons: OutfitReason[];
};

export type Outfits = {
  /** Today in the account's time zone (YYYY-MM-DD). */
  day: string;
  occasion: Occasion;
  outfits: Outfit[];
  /** Available items whose type is not on the quick list, which the stylist cannot place. */
  left_out: number;
};

export async function todaysOutfits(api: ApiClient, occasion: Occasion): Promise<Outfits> {
  return (await api.request<Outfits>("GET", "/outfits/today", { query: { occasion } })).data;
}

/** Record today's wear on every item of the outfit (once a day each). Returns the items. */
export async function wearOutfit(api: ApiClient, itemIds: string[]): Promise<Item[]> {
  return (await api.request<Item[]>("POST", "/outfits/wear", { json: { item_ids: itemIds } })).data;
}

/** Turn an outfit down: it is not suggested again for 30 days. */
export async function dismissOutfit(api: ApiClient, outfitId: string): Promise<void> {
  await api.request<unknown>("POST", "/outfits/dismiss", { json: { outfit_id: outfitId } });
}
