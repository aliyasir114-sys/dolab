import type { ApiClient } from "./client.ts";
import type { Item, ItemInput, ItemPatch, ItemStatus, ItemUpdate, StatusChange } from "./types.ts";

export type ItemPage = { items: Item[]; total: number };

export async function listItems(
  api: ApiClient,
  filter: { status?: ItemStatus; unworn?: boolean; q?: string; type?: string; colour?: string; limit?: number; offset?: number } = {},
): Promise<ItemPage> {
  const { data, headers } = await api.request<Item[]>("GET", "/items", {
    query: {
      status: filter.status,
      // Available items not worn for the account's unworn_days or more (PRD W10).
      unworn: filter.unworn ? "true" : undefined,
      // Words in the name or type, a quick-pick type key and a palette colour key (PRD W9).
      q: filter.q?.trim() || undefined,
      type: filter.type || undefined,
      colour: filter.colour || undefined,
      limit: filter.limit ?? 50,
      offset: filter.offset ?? 0,
    },
  });
  // Readable cross-origin only because the API exposes it (CORS expose_headers). If it is ever
  // missing, do not read it as 0.
  const raw = headers.get("X-Total-Count");
  const total = raw === null || raw.trim() === "" ? Number.NaN : Number(raw);
  return { items: data, total: Number.isFinite(total) ? total : data.length };
}

export async function createItem(api: ApiClient, input: ItemInput): Promise<Item> {
  return (await api.request<Item>("POST", "/items", { json: input })).data;
}

export async function getItem(api: ApiClient, id: string): Promise<Item> {
  return (await api.request<Item>("GET", `/items/${encodeURIComponent(id)}`)).data;
}

/**
 * Change some fields, based on the item's version as last read. If another device changed one of
 * the same fields meanwhile, this change still wins and `conflicts` names the field. Throws
 * ApiError 409 with code "stale_generation" or "unknown_version" if the version cannot be used
 * (a restore, or a version the server never handed out): read the item again first.
 */
export async function updateItem(api: ApiClient, id: string, baseVersion: string, patch: ItemPatch): Promise<ItemUpdate> {
  return (await api.request<ItemUpdate>("PATCH", `/items/${encodeURIComponent(id)}`, {
    json: { ...patch, base_version: baseVersion },
  })).data;
}

export const STALE_GENERATION = "stale_generation";
export const UNKNOWN_VERSION = "unknown_version";

/** Record a wear (today in the user's time zone unless a day is given). Counts once per day. */
export async function wearItem(api: ApiClient, id: string, wornOn?: string): Promise<Item> {
  return (await api.request<Item>("POST", `/items/${encodeURIComponent(id)}/wear`, { json: wornOn ? { worn_on: wornOn } : {} })).data;
}

/** Take back a wear recorded by mistake: the item's latest day only (409 for an earlier one). Safe to repeat. */
export async function undoWear(api: ApiClient, id: string, day: string): Promise<Item> {
  return (await api.request<Item>("DELETE", `/items/${encodeURIComponent(id)}/wear/${encodeURIComponent(day)}`)).data;
}

export async function itemHistory(api: ApiClient, id: string): Promise<StatusChange[]> {
  return (await api.request<StatusChange[]>("GET", `/items/${encodeURIComponent(id)}/history`)).data;
}
