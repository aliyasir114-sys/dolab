/**
 * The direction of a piece of text the user typed, from its first strong letter: "rtl" for Arabic
 * and the other right-to-left scripts, "ltr" for any other letter, undefined when it has no letter
 * yet. A free-text field passes this as its dir, so an Arabic name on the English page (or an
 * English one on the Arabic page) starts at its own edge and its beginning stays in view. With no
 * letter the field keeps the page's direction, unlike dir="auto", which turns an empty field
 * left-to-right and moves the Arabic placeholder to the wrong side.
 */
const RTL = /[\p{Script=Arabic}\p{Script=Hebrew}\p{Script=Syriac}\p{Script=Thaana}\p{Script=Nko}\p{Script=Adlam}]/u;
const LETTER = /\p{L}/u;

export function textDir(text: string | undefined | null): "rtl" | "ltr" | undefined {
  for (const ch of text ?? "") {
    if (RTL.test(ch)) return "rtl";
    if (LETTER.test(ch)) return "ltr";
  }
  return undefined;
}
