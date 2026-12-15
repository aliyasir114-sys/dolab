import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createApiClient } from "../lib/api/client.ts";
import { createListing, marketOpen, reviewListing, searchListings } from "../lib/api/market.ts";
import { ar, en } from "../lib/i18n/messages.ts";
import { LIMITS, SELLABLE, canSell, listingInput, validateListing, type ListingForm } from "../lib/market.ts";
import { fakeFetch, json } from "./fake-fetch.ts";

const BASE = "https://api.dolab.test/v1";
const tokens = { get: () => "t", refresh: async () => null };
const FORM: ListingForm = { title: " قميص أبيض ", description: "", price: "12.50", currency: "ssp", size: "", kind: "used" };

test("a closed market answers 404, and the site treats that as closed, not as an error", async () => {
  const f = fakeFetch([() => json(404, { detail: "Not Found" }), () => json(200, [])]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  assert.equal(await marketOpen(api), false);
  assert.equal(await marketOpen(api), true);
  assert.equal(f.sent[0].url, `${BASE}/listings/mine`);
});

test("search sends only the filled fields, trimmed, and reads the total from the header", async () => {
  const f = fakeFetch([() => json(200, [], { "X-Total-Count": "37" })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  const page = await searchListings(api, { q: " قميص ", type: "", colour: "  ", currency: "SSP", offset: 0, limit: 24 });
  assert.equal(page.total, 37);
  const url = new URL(f.sent[0].url);
  assert.equal(url.searchParams.get("q"), "قميص");
  assert.equal(url.searchParams.get("currency"), "SSP");
  assert.equal(url.searchParams.has("type"), false);
  assert.equal(url.searchParams.has("colour"), false);
});

test("a listing is checked here with the server's limits, and sent clean", async () => {
  assert.deepEqual(validateListing(FORM), {});
  assert.equal(validateListing({ ...FORM, title: "  " }).title, "required");
  assert.equal(validateListing({ ...FORM, title: "x".repeat(LIMITS.title + 1) }).title, "tooLong");
  assert.equal(validateListing({ ...FORM, price: "0" }).price, "price");
  assert.equal(validateListing({ ...FORM, price: "1.234" }).price, "price");
  assert.equal(validateListing({ ...FORM, currency: "SS" }).currency, "currency");
  assert.equal(validateListing({ ...FORM, description: "x".repeat(LIMITS.description + 1) }).description, "tooLong");
  const input = listingInput("item-1", FORM);
  assert.deepEqual(input, { item_id: "item-1", title: "قميص أبيض", price: "12.50", currency: "SSP", kind: "used" });

  const f = fakeFetch([({ body }) => json(201, { ...(body as object), id: "l1", review_status: "auto_checked" })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await createListing(api, input);
  assert.equal(f.sent[0].method, "POST");
  assert.deepEqual(f.sent[0].body, input);
});

test("only an available or stored item can be offered, as on the server", () => {
  assert.deepEqual([...SELLABLE], ["available", "stored"]);
  assert.equal(canSell("available"), true);
  assert.equal(canSell("for_sale"), false);
  assert.equal(canSell("donated"), false);
  const server = readFileSync(new URL("../../../services/api/app/market.py", import.meta.url), "utf8");
  assert.match(server, /for_sale/);
});

test("a rejection carries its reason; an approval sends none", async () => {
  const f = fakeFetch([() => json(200, {}), () => json(200, {})]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await reviewListing(api, "l1", "reject", "ليست ملابس");
  await reviewListing(api, "l2", "approve");
  assert.equal(f.sent[0].url, `${BASE}/admin/reviews/l1`);
  assert.deepEqual(f.sent[0].body, { result: "reject", reason: "ليست ملابس" });
  assert.deepEqual(f.sent[1].body, { result: "approve" });
});

test("every market step has words in both languages", () => {
  const steps = ["uploaded", "auto_checked", "content_reviewed", "seller_confirmed", "published", "rejected", "withdrawn"];
  for (const t of [ar, en]) {
    assert.deepEqual(Object.keys(t.market.steps).sort(), [...steps].sort());
    assert.ok(t.market.reviewLink.includes("{count}"));
  }
});
