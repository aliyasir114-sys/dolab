import assert from "node:assert/strict";
import { test } from "node:test";
import { UNWORN_CHOICES, UNWORN_DEFAULT, unwornChoices } from "../lib/unworn.ts";

test("the default period is one of the usual choices, and 0 turns the list off", () => {
  assert.ok((UNWORN_CHOICES as readonly number[]).includes(UNWORN_DEFAULT));
  assert.equal(UNWORN_CHOICES[0], 0);
});

test("the usual choices are offered as they are when the saved value is one of them", () => {
  assert.deepEqual(unwornChoices(60), [...UNWORN_CHOICES]);
  assert.deepEqual(unwornChoices(0), [...UNWORN_CHOICES]);
});

test("a value set elsewhere that is not a usual choice is kept, in order", () => {
  assert.deepEqual(unwornChoices(45), [0, 14, 30, 45, 60, 90, 180, 365]);
});
