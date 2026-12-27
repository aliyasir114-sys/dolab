import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createApiClient } from "../lib/api/client.ts";
import { MAX_DONATION_ITEMS, MAX_RECIPIENT_NAME, canCancel, cancelDonation, donate, listDonations, type Donation } from "../lib/api/donations.ts";
import { ar, en } from "../lib/i18n/messages.ts";
import { canDonate } from "../lib/status.ts";
import { fakeFetch, json } from "./fake-fetch.ts";

const BASE = "https://api.dolab.test/v1";
const tokens = { get: () => "t", refresh: async () => null };
const DONATION: Donation = { id: "d1", recipient_type: "person", recipient_name: null, confirmed_at: "2026-12-27T10:00:00Z", item_ids: ["i1"], cancellable_until: "2026-12-28T10:00:00Z" };

test("donate sends the items and recipient, a blank name as null", async () => {
  const f = fakeFetch([() => json(201, DONATION), () => json(200, [DONATION])]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await donate(api, ["i1", "i2"], "charity", "  ");
  assert.deepEqual([f.sent[0].method, f.sent[0].url, f.sent[0].body],
    ["POST", `${BASE}/donations`, { item_ids: ["i1", "i2"], recipient_type: "charity", recipient_name: null }]);
  assert.equal((await listDonations(api))[0].id, "d1");
  assert.deepEqual([f.sent[1].method, f.sent[1].url], ["GET", `${BASE}/donations`]);
});

test("a name is trimmed", async () => {
  const f = fakeFetch([() => json(201, DONATION)]);
  await donate(createApiClient({ baseUrl: BASE, tokens, fetch: f.fn }), ["i1"], "person", "  سارة ");
  assert.equal((f.sent[0].body as { recipient_name: string }).recipient_name, "سارة");
});

test("only the wardrobe's own statuses can be donated, as on the server", () => {
  assert.deepEqual(
    (["available", "laundry", "repair", "stored", "lost", "for_sale", "donated", "sold"] as const).filter(canDonate),
    ["available", "laundry", "repair", "stored"],
  );
  const transitions = readFileSync(new URL("../../../services/api/app/transitions.py", import.meta.url), "utf8");
  assert.match(transitions, /_EDITABLE = \("available", "laundry", "repair", "stored"\)/);
  assert.match(transitions, /ALLOWED\[\(_from, "donated"\)\] = "donation"/);
});

test("the limits match the server's schema", () => {
  const schemas = readFileSync(new URL("../../../services/api/app/schemas.py", import.meta.url), "utf8");
  const block = schemas.slice(schemas.indexOf("class DonationIn"), schemas.indexOf("class DonationOut"));
  assert.match(block, new RegExp(`item_ids: list\\[str\\] = Field\\(min_length=1, max_length=${MAX_DONATION_ITEMS}\\)`));
  assert.match(block, new RegExp(`recipient_name: str \\| None = Field\\(default=None, max_length=${MAX_RECIPIENT_NAME}\\)`));
});

test("the history never calls a donation confirmed by its recipient (PRD D7)", () => {
  for (const m of [ar.donate, en.donate]) {
    assert.ok(m.unconfirmed.length > 0);
    for (const text of [m.toCharity, m.toPerson]) assert.doesNotMatch(text, /موثّق|موثق|verified|confirmed/i);
  }
});

test("a donation is undone by its id, until 24 hours have passed", async () => {
  const f = fakeFetch([() => json(200, [])]);
  await cancelDonation(createApiClient({ baseUrl: BASE, tokens, fetch: f.fn }), "d/1");
  assert.deepEqual([f.sent[0].method, f.sent[0].url], ["POST", `${BASE}/donations/d%2F1/cancel`]);
  assert.equal(canCancel(DONATION, new Date("2026-12-28T09:59:59Z")), true);
  assert.equal(canCancel(DONATION, new Date("2026-12-28T10:00:00Z")), false);
});

test("the server's undo window is 24 hours", () => {
  const router = readFileSync(new URL("../../../services/api/app/routers/donations.py", import.meta.url), "utf8");
  assert.match(router, /UNDO_WINDOW = timedelta\(hours=24\)/);
});
