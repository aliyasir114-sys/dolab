import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createApiClient } from "../lib/api/client.ts";
import {
  REPORT_REASONS, createListing, decideReport, getConversation, listConversations, listOrders, marketStatus, orderAction,
  placeOrder, rateOrder, removeRating, reportListing, reviewListing, searchListings, sendMessage, startConversation,
  type Order,
} from "../lib/api/market.ts";
import { ar, en } from "../lib/i18n/messages.ts";
import {
  LIMITS, SELLABLE, canRate, canSell, listingInput, messageError, orderActions, orderStateText, ratingText, validateListing,
  type ListingForm,
} from "../lib/market.ts";
import { fakeFetch, json } from "./fake-fetch.ts";

const BASE = "https://api.dolab.test/v1";
const tokens = { get: () => "t", refresh: async () => null };
const FORM: ListingForm = { title: " قميص أبيض ", description: "", price: "12.50", currency: "ssp", size: "", kind: "used" };

test("the site asks the one market path that answers while the market is closed", async () => {
  const f = fakeFetch([() => json(200, { open: false, reviewer: false })]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  assert.deepEqual(await marketStatus(api), { open: false, reviewer: false });
  assert.equal(f.sent[0].url, `${BASE}/market`);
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
  // The same steps as the server's ReviewStatus.
  const schemas = readFileSync(new URL("../../../services/api/app/schemas.py", import.meta.url), "utf8");
  const literal = /ReviewStatus = Literal\[([^\]]+)\]/.exec(schemas)?.[1] ?? "";
  const steps = [...literal.matchAll(/"(\w+)"/g)].map((m) => m[1]);
  assert.ok(steps.includes("sold") && steps.includes("removed"));
  for (const t of [ar, en]) {
    assert.deepEqual(Object.keys(t.market.steps).sort(), [...steps].sort());
    assert.ok(t.market.reviewLink.includes("{count}"));
  }
});

const ORDER: Order = {
  id: "o1", listing_id: "l1", title: "قميص", price: "12.50", currency: "SSP", note: null, status: "requested",
  role: "seller", cancelled_by: null, created_at: "2026-12-15T10:00:00Z", updated_at: "2026-12-15T10:00:00Z",
};

test("each side sees only the order steps the server allows it", () => {
  assert.deepEqual(orderActions({ status: "requested", role: "seller" }), ["accept", "decline"]);
  assert.deepEqual(orderActions({ status: "requested", role: "buyer" }), ["cancel"]);
  assert.deepEqual(orderActions({ status: "accepted", role: "seller" }), ["complete", "cancel"]);
  assert.deepEqual(orderActions({ status: "accepted", role: "buyer" }), ["cancel"]);
  for (const status of ["declined", "cancelled", "completed"] as const) {
    assert.deepEqual(orderActions({ status, role: "seller" }), []);
    assert.deepEqual(orderActions({ status, role: "buyer" }), []);
  }
  assert.equal(canRate({ status: "completed", role: "buyer" }), true);
  assert.equal(canRate({ status: "completed", role: "seller" }), false);
  assert.equal(canRate({ status: "accepted", role: "buyer" }), false);
});

test("a cancelled order says who cancelled it, from this side", () => {
  const cancelled = { ...ORDER, status: "cancelled" as const };
  assert.equal(orderStateText(ar, { ...cancelled, cancelled_by: "seller" }), ar.market.cancelledByYou);
  assert.equal(orderStateText(ar, { ...cancelled, cancelled_by: "buyer" }), ar.market.cancelledByOther.seller);
  assert.equal(orderStateText(en, { ...cancelled, role: "buyer", cancelled_by: "seller" }), en.market.cancelledByOther.buyer);
  assert.equal(orderStateText(en, { ...cancelled, cancelled_by: "market" }), en.market.cancelledByMarket);
  assert.equal(orderStateText(en, { ...ORDER, status: "completed" }), en.market.orderStates.completed);
});

test("a seller's rating shows in Western digits, and not at all before the first one", () => {
  assert.equal(ratingText(ar, "4.5", 12), "تقييم البائع: 4.5 من 5 (12)");
  assert.equal(ratingText(en, "4.0", 1), "Seller rating: 4 of 5 (1)");
  assert.equal(ratingText(en, null, 0), null);
  assert.equal(ratingText(en, undefined, undefined), null);
});

test("a message is checked with the server's limits and sent trimmed", async () => {
  assert.equal(messageError("   "), "required");
  assert.equal(messageError("x".repeat(LIMITS.message + 1)), "tooLong");
  assert.equal(messageError(" مرحبا "), null);

  const f = fakeFetch([
    () => json(201, { id: "c1" }),
    () => json(201, { n: 2, mine: true, body: "نعم", created_at: "" }),
    () => json(200, [], { "X-Total-Count": "3" }),
    () => json(200, { id: "c1", messages: [] }),
  ]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await startConversation(api, "l1", "  هل ما زال متاحاً؟ ");
  assert.equal(f.sent[0].url, `${BASE}/conversations`);
  assert.deepEqual(f.sent[0].body, { listing_id: "l1", body: "هل ما زال متاحاً؟" });
  await sendMessage(api, "c1", " نعم ");
  assert.equal(f.sent[1].url, `${BASE}/conversations/c1/messages`);
  assert.deepEqual(f.sent[1].body, { body: "نعم" });
  assert.equal((await listConversations(api)).total, 3);
  await getConversation(api, "c1", 7);
  assert.equal(new URL(f.sent[3].url).searchParams.get("after"), "7");
});

test("orders, ratings and reports send only what was filled", async () => {
  const f = fakeFetch([
    () => json(201, ORDER),
    () => json(200, [ORDER], { "X-Total-Count": "1" }),
    () => json(200, { ...ORDER, status: "accepted" }),
    () => json(200, { ...ORDER, status: "completed", role: "buyer" }),
    () => json(204, null),
    () => json(201, {}),
    () => json(200, {}),
    () => json(200, {}),
  ]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  await placeOrder(api, "l1", "   ");
  assert.deepEqual(f.sent[0].body, { listing_id: "l1" });
  await listOrders(api, { role: "seller" });
  assert.equal(new URL(f.sent[1].url).searchParams.get("role"), "seller");
  await orderAction(api, "o1", "accept");
  assert.equal(f.sent[2].url, `${BASE}/orders/o1/accept`);
  await rateOrder(api, "o1", 4, "  ");
  assert.equal(f.sent[3].method, "PUT");
  assert.deepEqual(f.sent[3].body, { stars: 4 });
  await removeRating(api, "o1");
  assert.equal(f.sent[4].method, "DELETE");
  await reportListing(api, "l1", "fraud", " السعر غير حقيقي ");
  assert.equal(f.sent[5].url, `${BASE}/listings/l1/report`);
  assert.deepEqual(f.sent[5].body, { reason: "fraud", details: "السعر غير حقيقي" });
  await decideReport(api, "r1", "dismiss", "ignored");
  assert.deepEqual(f.sent[6].body, { result: "dismiss" });
  await decideReport(api, "r2", "remove", " مكرر ");
  assert.deepEqual(f.sent[7].body, { result: "remove", reason: "مكرر" });
});

test("the report reasons are the server's, each worded in both languages", () => {
  const schemas = readFileSync(new URL("../../../services/api/app/schemas.py", import.meta.url), "utf8");
  const literal = /ReportReason = Literal\[([^\]]+)\]/.exec(schemas)?.[1] ?? "";
  assert.deepEqual([...literal.matchAll(/"(\w+)"/g)].map((m) => m[1]), [...REPORT_REASONS]);
  for (const t of [ar, en]) assert.deepEqual(Object.keys(t.market.reasons), [...REPORT_REASONS]);
});
