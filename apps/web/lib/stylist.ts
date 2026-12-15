/**
 * How the website words the stylist's answer (phase 3, part 3b). The server picks the outfits and
 * says why by code (lib/api/stylist.ts); this file turns the codes into sentences.
 */
import type { Outfit, OutfitReason } from "./api/stylist.ts";
import { fill, plural, type AppLocale, type Messages } from "./i18n/messages.ts";

/**
 * The colour palette's names (services/api/app/photo_analysis.py PALETTE), by key. The stylist
 * names colours by these keys.
 */
export const PALETTE_NAMES: Record<string, { ar: string; en: string }> = {
  black: { ar: "أسود", en: "black" },
  grey: { ar: "رمادي", en: "grey" },
  white: { ar: "أبيض", en: "white" },
  beige: { ar: "بيج", en: "beige" },
  brown: { ar: "بني", en: "brown" },
  red: { ar: "أحمر", en: "red" },
  burgundy: { ar: "خمري", en: "burgundy" },
  pink: { ar: "وردي", en: "pink" },
  orange: { ar: "برتقالي", en: "orange" },
  yellow: { ar: "أصفر", en: "yellow" },
  green: { ar: "أخضر", en: "green" },
  olive: { ar: "زيتي", en: "olive" },
  navy: { ar: "كحلي", en: "navy" },
  blue: { ar: "أزرق", en: "blue" },
  light_blue: { ar: "أزرق فاتح", en: "light blue" },
  purple: { ar: "بنفسجي", en: "purple" },
};

export function paletteName(key: string, locale: AppLocale): string {
  return PALETTE_NAMES[key]?.[locale] ?? key;
}

/** "Needs: shoes, a top" for an outfit that lacks pieces; the complete label otherwise. */
export function outfitBadge(t: Messages, outfit: Outfit): string {
  if (outfit.complete || outfit.missing.length === 0) return t.stylist.complete;
  return fill(t.stylist.missing, { pieces: outfit.missing.map((m) => t.stylist.pieces[m]).join(t.stylist.and) });
}

/** One reason as a sentence, or null for a reason this version of the website does not know. */
export function reasonText(t: Messages, reason: OutfitReason, outfit: Outfit, locale: AppLocale): string | null {
  switch (reason.code) {
    case "occasion":
      return reason.occasion ? fill(t.stylist.reasonOccasion, { occasion: t.stylist.occasionFor[reason.occasion] }) : null;
    case "one_colour":
      return reason.colour ? fill(t.stylist.reasonOneColour, { colour: paletteName(reason.colour, locale) }) : null;
    case "same_colour": {
      if (!reason.colour) return null;
      const name = paletteName(reason.colour, locale);
      // English starts the sentence with the colour.
      return fill(t.stylist.reasonSameColour, { colour: locale === "en" ? name[0].toUpperCase() + name.slice(1) : name });
    }
    case "neutrals":
      return t.stylist.reasonNeutrals;
    case "not_worn_lately": {
      const item = outfit.items.find((i) => i.id === reason.item_id);
      if (!item || reason.days == null) return null;
      return fill(t.stylist.reasonNotWorn, { name: item.name, days: plural(t.stylist.days, reason.days, locale) });
    }
    default:
      return null;
  }
}

/** The outfit's reasons as sentences, in the server's order, without ones the website cannot word. */
export function reasonTexts(t: Messages, outfit: Outfit, locale: AppLocale): string[] {
  return outfit.reasons.map((r) => reasonText(t, r, outfit, locale)).filter((x): x is string => x !== null);
}
