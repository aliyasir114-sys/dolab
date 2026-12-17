/**
 * How the website words the market (phase 4, part 4b) and checks a listing before sending it.
 * The rules and the publishing cycle are on the server (lib/api/market.ts).
 */
import type { ListingInput, ListingKind, Order, OrderAction, ReviewStatus } from "./api/market.ts";
import { ITEM_TYPES, typeName } from "./item-types.ts";
import { fill, type AppLocale, type Messages } from "./i18n/messages.ts";
import { paletteName } from "./stylist.ts";

/** An item can be listed only from these statuses (services/api/app/transitions.py). */
export const SELLABLE = ["available", "stored"] as const;

export function canSell(status: string): boolean {
  return (SELLABLE as readonly string[]).includes(status);
}

/** The type of a listing whose item's type is not on the quick-pick list (phase 4g). */
export const OTHER_TYPE = "other";
const OTHER_NAME: Record<AppLocale, string> = { ar: "أخرى", en: "Other" };

export function typeLabel(key: string, locale: AppLocale): string {
  if (key === OTHER_TYPE) return OTHER_NAME[locale];
  const type = ITEM_TYPES.find((t) => t.key === key);
  return type ? typeName(type, locale) : key;
}

export function colourLabel(key: string | null, locale: AppLocale): string | null {
  return key ? paletteName(key, locale) : null;
}

/** What the seller sees about a listing's step, and what they can do next. */
export function stepText(t: Messages, status: ReviewStatus): string {
  return t.market.steps[status];
}

export function kindLabel(t: Messages, kind: ListingKind): string {
  return t.market.kinds[kind];
}

export type ListingForm = {
  title: string;
  description: string;
  price: string;
  currency: string;
  size: string;
  kind: ListingKind;
};

export type ListingFieldError = "required" | "tooLong" | "price" | "currency";

const PRICE = /^\d{1,10}(\.\d{1,2})?$/;

/** The same limits as the server (services/api/app/schemas.py ListingIn). */
export function validateListing(form: ListingForm): Partial<Record<keyof ListingForm, ListingFieldError>> {
  const errors: Partial<Record<keyof ListingForm, ListingFieldError>> = {};
  const title = form.title.trim();
  if (!title) errors.title = "required";
  else if (title.length > 80) errors.title = "tooLong";
  if (form.description.trim().length > 500) errors.description = "tooLong";
  const price = form.price.trim();
  if (!price) errors.price = "required";
  else if (!PRICE.test(price) || Number(price) <= 0) errors.price = "price";
  const currency = form.currency.trim();
  if (!currency) errors.currency = "required";
  else if (!/^[A-Za-z]{3}$/.test(currency)) errors.currency = "currency";
  if (form.size.trim().length > 20) errors.size = "tooLong";
  return errors;
}

export function listingInput(itemId: string, form: ListingForm): ListingInput {
  const input: ListingInput = {
    item_id: itemId,
    title: form.title.trim(),
    price: form.price.trim(),
    currency: form.currency.trim().toUpperCase(),
    kind: form.kind,
  };
  if (form.description.trim()) input.description = form.description.trim();
  if (form.size.trim()) input.size = form.size.trim();
  return input;
}

export const LIMITS = { title: 80, description: 500, size: 20, reason: 200, message: 1000, note: 300, comment: 300, details: 300 } as const;

/**
 * What this side can do with an order now, in the order the buttons show (the server checks again):
 * the seller accepts or declines a request, then completes the sale once it is handed over; either
 * side can cancel while the order is open, the buyer a request, both an accepted order.
 */
export function orderActions(order: Pick<Order, "status" | "role">): OrderAction[] {
  if (order.status === "requested") return order.role === "seller" ? ["accept", "decline"] : ["cancel"];
  if (order.status === "accepted") return order.role === "seller" ? ["complete", "cancel"] : ["cancel"];
  return [];
}

/** The buyer can rate the seller once the sale is done. */
export function canRate(order: Pick<Order, "status" | "role">): boolean {
  return order.status === "completed" && order.role === "buyer";
}

/** How an order's state reads to this side. */
export function orderStateText(t: Messages, order: Pick<Order, "status" | "cancelled_by" | "role">): string {
  if (order.status !== "cancelled") return t.market.orderStates[order.status];
  if (order.cancelled_by === "market") return t.market.cancelledByMarket;
  return order.cancelled_by === order.role ? t.market.cancelledByYou : t.market.cancelledByOther[order.role];
}

/** A star rating as text, like «4.5 من 5 (12)», in Western digits as everywhere in DOLAB. Null when
 * nobody has rated the seller yet. */
export function ratingText(t: Messages, average: string | null | undefined, count: number | undefined): string | null {
  if (!average || !count) return null;
  return fill(t.market.sellerRating, { stars: String(Number(average)), count });
}

/** A message body is sent trimmed, 1 to 1000 characters, as on the server. */
export function messageError(body: string): "required" | "tooLong" | null {
  const trimmed = body.trim();
  if (!trimmed) return "required";
  return trimmed.length > 1000 ? "tooLong" : null;
}
