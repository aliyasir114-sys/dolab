/**
 * How the website words the market (phase 4, part 4b) and checks a listing before sending it.
 * The rules and the publishing cycle are on the server (lib/api/market.ts).
 */
import type { ListingInput, ListingKind, ReviewStatus } from "./api/market.ts";
import { ITEM_TYPES, typeName } from "./item-types.ts";
import type { AppLocale, Messages } from "./i18n/messages.ts";
import { paletteName } from "./stylist.ts";

/** An item can be listed only from these statuses (services/api/app/transitions.py). */
export const SELLABLE = ["available", "stored"] as const;

export function canSell(status: string): boolean {
  return (SELLABLE as readonly string[]).includes(status);
}

export function typeLabel(key: string, locale: AppLocale): string {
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

export const LIMITS = { title: 80, description: 500, size: 20, reason: 200 } as const;
