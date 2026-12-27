/** The arithmetic of the phone gestures (notice #204), kept apart so it can be tested. */

/** How far a finger must travel, in CSS pixels, before a swipe counts. */
export const SWIPE_MIN = 48;
/** How far the page must be pulled down before letting go refreshes it. */
export const PULL_TRIGGER = 72;
/** How long a press must last to open the quick actions. */
export const LONG_PRESS_MS = 500;
/** A finger that moves more than this is scrolling, not pressing. */
export const PRESS_SLOP = 10;

export type SwipeStep = "next" | "previous" | null;

/**
 * Which way a horizontal swipe goes, in reading order. In English the next thing is on the right,
 * so the finger moves left to bring it in; in Arabic it is on the left, so the finger moves right.
 * A swipe that is short, or more up-and-down than sideways, is no swipe.
 */
export function swipeStep(dx: number, dy: number, rtl: boolean): SwipeStep {
  if (Math.abs(dx) < SWIPE_MIN || Math.abs(dx) < Math.abs(dy) * 1.5) return null;
  const towardStart = rtl ? dx > 0 : dx < 0;
  return towardStart ? "next" : "previous";
}

/** The pull shown on screen: the finger's travel, slowed down, so the page feels held back. */
export function pullDistance(dy: number): number {
  if (dy <= 0) return 0;
  return Math.min(120, dy * 0.5);
}
