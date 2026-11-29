import { LTR, RTL, WEAK_LETTERS } from "./bidi-strong.ts";

/**
 * The direction of a piece of text the user typed, by rule P2 of the Unicode bidirectional
 * algorithm: its first strong character (class L, or R or AL), skipping whatever lies between an
 * isolate initiator (LRI, RLI, FSI) and its matching PDI. "rtl" for R or AL, "ltr" for L, undefined
 * when there is none. Digits of every script are weak or neutral except where Unicode makes them
 * class L (the Devanagari digits, for example), so "١ shirt" is left-to-right and "١" alone keeps
 * the page's direction.
 *
 * A free-text field passes this as its dir, so an Arabic name on the English page (or an English
 * one on the Arabic page) starts at its own edge and its beginning stays in view. With no strong
 * character the field keeps the page's direction, unlike dir="auto", which turns an empty field
 * left-to-right and moves the Arabic placeholder to the wrong side.
 *
 * The classes come from the Unicode Character Database in bidi-strong.ts (its UNICODE_VERSION;
 * scripts/gen-bidi-strong.py writes it). The one limit left: a character added to Unicode after
 * that version has no class in the table. If it is a letter (\p{L}, which the JavaScript engine
 * knows from its own, newer data), it counts as right-to-left inside the blocks Unicode reserves
 * for right-to-left scripts and left-to-right elsewhere, which is Unicode's default for unassigned
 * code points; any other new character counts as not strong.
 */
const LRI = 0x2066, RLI = 0x2067, FSI = 0x2068, PDI = 0x2069;
const LETTER = /\p{L}/u;
// Unicode's default class for code points not yet assigned in these blocks is R or AL.
const RTL_BLOCKS = [0x0590, 0x08ff, 0xfb1d, 0xfdff, 0xfe70, 0xfeff, 0x10800, 0x10fff, 0x1e800, 0x1efff];

function inRanges(ranges: readonly number[], cp: number): boolean {
  let lo = 0, hi = ranges.length / 2 - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (cp < ranges[mid * 2]) hi = mid - 1;
    else if (cp > ranges[mid * 2 + 1]) lo = mid + 1;
    else return true;
  }
  return false;
}

export function strongClass(cp: number): "rtl" | "ltr" | undefined {
  if (inRanges(RTL, cp)) return "rtl";
  if (inRanges(LTR, cp)) return "ltr";
  // A letter the table does not know at all is newer than the table.
  if (!inRanges(WEAK_LETTERS, cp) && LETTER.test(String.fromCodePoint(cp))) return inRanges(RTL_BLOCKS, cp) ? "rtl" : "ltr";
  return undefined;
}

export function textDir(text: string | undefined | null): "rtl" | "ltr" | undefined {
  let isolates = 0;
  for (const ch of text ?? "") {
    const cp = ch.codePointAt(0)!;
    if (cp === LRI || cp === RLI || cp === FSI) isolates++;
    else if (cp === PDI) isolates = Math.max(0, isolates - 1);
    else if (isolates === 0) {
      const strong = strongClass(cp);
      if (strong) return strong;
    }
  }
  return undefined;
}
