import type { AppLocale } from "./i18n/messages.ts";
import type { ItemInput, PhotoAnalysis, SuggestedColor } from "./api/types.ts";

/** How the app words a confidence (phase 2, W4). */
export type ConfidenceLevel = "high" | "medium" | "low";

export function confidenceLevel(confidence: number | null): ConfidenceLevel {
  if (confidence === null) return "low";
  if (confidence >= 0.75) return "high";
  return confidence >= 0.5 ? "medium" : "low";
}

/** The colour's name in the screen's language: what the colour field shows and saves. */
export function colourName(colour: SuggestedColor, locale: AppLocale): string {
  return locale === "ar" ? colour.name_ar : colour.name_en;
}

/**
 * The colour to put in an empty colour field: the main suggestion, unless the reading is too unsure
 * to be worth showing as an answer (the chips still offer it).
 */
export function colourToFill(analysis: PhotoAnalysis, locale: AppLocale): string | null {
  const main = analysis.colors[0];
  if (!main || confidenceLevel(analysis.color_confidence) === "low") return null;
  return colourName(main, locale);
}

/**
 * The colour fields to send with the item, once the user has seen the suggestion. The colour is
 * confirmed: the user kept it or changed it. The reading's confidence only applies to its own main
 * colour; a colour the user picked or typed has none.
 */
export function colourFields(
  colour: string | null,
  analysis: PhotoAnalysis | null,
  locale: AppLocale,
): Pick<ItemInput, "color_confidence" | "color_confirmed" | "secondary_colors"> {
  if (!analysis || !colour) return {};
  const names = analysis.colors.map((c) => colourName(c, locale));
  const chosen = names.indexOf(colour);
  if (chosen === -1) return { color_confirmed: true, color_confidence: null };
  return {
    color_confirmed: true,
    color_confidence: chosen === 0 ? analysis.color_confidence : null,
    secondary_colors: names.filter((_, i) => i !== chosen),
  };
}
