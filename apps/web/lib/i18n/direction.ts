/**
 * The direction of a piece of text the user typed, from its first strong character as the Unicode
 * bidirectional algorithm defines it (rule P2): "rtl" for a character of class R or AL, "ltr" for
 * class L, undefined when there is none. Digits of every script (Arabic-Indic digits are class AN,
 * European ones EN), punctuation, symbols, spaces and combining marks are not strong, so "١ shirt"
 * is left-to-right and "١" alone keeps the page's direction.
 *
 * A free-text field passes this as its dir, so an Arabic name on the English page (or an English
 * one on the Arabic page) starts at its own edge and its beginning stays in view. With no strong
 * character the field keeps the page's direction, unlike dir="auto", which turns an empty field
 * left-to-right and moves the Arabic placeholder to the wrong side.
 *
 * JavaScript has no Bidi_Class property, so strong characters are approximated as letters
 * (\p{L}; spacing marks and other rare class-L characters are not needed for names), with the
 * right-to-left scripts' letters as R/AL, plus the explicit marks LRM, RLM and ALM.
 */
const RTL_LETTER = /[\p{Script=Arabic}\p{Script=Hebrew}\p{Script=Syriac}\p{Script=Thaana}\p{Script=Nko}\p{Script=Adlam}\p{Script=Samaritan}\p{Script=Mandaic}]/u;
const LETTER = /\p{L}/u;
const LRM = "‎";
const RLM = "‏";
const ALM = "؜";

export function textDir(text: string | undefined | null): "rtl" | "ltr" | undefined {
  for (const ch of text ?? "") {
    if (ch === LRM) return "ltr";
    if (ch === RLM || ch === ALM) return "rtl";
    if (LETTER.test(ch)) return RTL_LETTER.test(ch) ? "rtl" : "ltr";
  }
  return undefined;
}
