import type { AppLocale } from "./i18n/messages.ts";

/**
 * The quick-pick list of item types (phase 2, W2; decision D2-Q1 by Ali on 2026-12-13: a list
 * to pick from now, automatic recognition can come later). The item keeps the name in the screen's
 * language, as typed types always have; the same list is in apps/mobile/lib/items/item_types.dart.
 */
export type ItemType = { key: string; ar: string; en: string };

export const ITEM_TYPES: readonly ItemType[] = [
  { key: "shirt", ar: "قميص", en: "Shirt" },
  { key: "tshirt", ar: "تيشيرت", en: "T-shirt" },
  { key: "trousers", ar: "بنطلون", en: "Trousers" },
  { key: "jeans", ar: "جينز", en: "Jeans" },
  { key: "jalabiya", ar: "جلابية", en: "Jalabiya" },
  { key: "toob", ar: "توب", en: "Toob" },
  { key: "abaya", ar: "عباية", en: "Abaya" },
  { key: "dress", ar: "فستان", en: "Dress" },
  { key: "skirt", ar: "تنورة", en: "Skirt" },
  { key: "jacket", ar: "جاكيت", en: "Jacket" },
  { key: "sweater", ar: "سويتر", en: "Sweater" },
  { key: "headscarf", ar: "طرحة", en: "Headscarf" },
  { key: "imma", ar: "عِمّة", en: "Imma" },
  { key: "cap", ar: "طاقية", en: "Cap" },
  { key: "shoes", ar: "حذاء", en: "Shoes" },
  { key: "sandals", ar: "صندل", en: "Sandals" },
  { key: "bag", ar: "شنطة", en: "Bag" },
];

export function typeName(type: ItemType, locale: AppLocale): string {
  return locale === "ar" ? type.ar : type.en;
}
