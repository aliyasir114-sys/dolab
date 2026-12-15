/**
 * Unworn items (PRD W10; phase 2, part 2f). An available item is unworn when it has not been worn
 * for the account's `unworn_days` or more: since the last day it was worn or, if never, since the
 * day it was added to DOLAB, in the account's time zone. The server applies the rule
 * (services/api/app/unworn.py); the website asks it (GET /items?unworn=true, /me/dashboard).
 */

/** The periods the settings offer, in days; 0 turns the list off. */
export const UNWORN_CHOICES = [0, 14, 30, 60, 90, 180, 365] as const;

export const UNWORN_DEFAULT = 60;

/** The choices to show: the usual ones, and the saved value if another device set one not among them. */
export function unwornChoices(current: number): number[] {
  const list: number[] = [...UNWORN_CHOICES];
  return list.includes(current) ? list : [...list, current].sort((a, b) => a - b);
}
