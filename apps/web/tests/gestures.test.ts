import { test } from "node:test";
import assert from "node:assert/strict";
import { PULL_TRIGGER, SWIPE_MIN, pullDistance, swipeStep } from "../lib/gestures.ts";

test("a swipe goes to the next thing in reading order", () => {
  // English: the finger moves left to bring in what is on the right.
  assert.equal(swipeStep(-80, 5, false), "next");
  assert.equal(swipeStep(80, 5, false), "previous");
  // Arabic: the other way round.
  assert.equal(swipeStep(80, 5, true), "next");
  assert.equal(swipeStep(-80, 5, true), "previous");
});

test("short or mostly vertical moves are not swipes", () => {
  assert.equal(swipeStep(SWIPE_MIN - 1, 0, false), null);
  assert.equal(swipeStep(-100, 80, false), null);
  assert.equal(swipeStep(-100, 60, false), "next");
});

test("the pull is slowed and has a ceiling", () => {
  assert.equal(pullDistance(-20), 0);
  assert.equal(pullDistance(PULL_TRIGGER), PULL_TRIGGER / 2);
  assert.equal(pullDistance(1000), 120);
});
