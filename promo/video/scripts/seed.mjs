// Fill a demo account on the local demo stack with the drawn wardrobe (test data only).
import { readFile } from "node:fs/promises";
import path from "node:path";
import { ACCOUNTS, PHOTOS_DIR, api, readManifest } from "./lib.mjs";

async function signIn(lang) {
  const acc = ACCOUNTS[lang];
  const login = await api("/auth/login", { method: "POST", json: acc, ok: [401, 400, 404] });
  if (login.status === 200) return login.data.access_token;
  await api("/auth/register", { method: "POST", json: { ...acc, locale: lang, timezone: "Africa/Khartoum" } });
  return (await api("/auth/login", { method: "POST", json: acc })).data.access_token;
}

/** Dates of `n` distinct past days spread over the last 60 days, newest first (YYYY-MM-DD). */
export function wearDates(n, today = new Date()) {
  return Array.from({ length: n }, (_, i) => {
    const d = new Date(today);
    d.setUTCDate(d.getUTCDate() - 1 - Math.floor((i * 59) / Math.max(n, 1)));
    return d.toISOString().slice(0, 10);
  });
}

export async function seed(lang) {
  const token = await signIn(lang);
  const existing = (await api("/items?limit=100", { token })).data;
  for (const it of existing.items ?? existing) await api(`/items/${it.id}`, { token, method: "DELETE" });
  const items = [];
  for (const e of await readManifest()) {
    const it = (await api("/items", { token, method: "POST", json: {
      name: e[`name_${lang}`], category: e[`category_${lang}`], primary_color: e[`color_${lang}`], color_confirmed: true,
    } })).data;
    const form = new FormData();
    form.append("file", new Blob([await readFile(path.join(PHOTOS_DIR, e.file))], { type: "image/jpeg" }), e.file);
    await api(`/items/${it.id}/photos`, { token, method: "POST", form });
    for (const day of wearDates(e.wears)) await api(`/items/${it.id}/wear`, { token, method: "POST", json: { worn_on: day } });
    if (e.status !== "available") {
      const cur = (await api(`/items/${it.id}`, { token })).data;
      await api(`/items/${it.id}`, { token, method: "PATCH", json: { status: e.status, base_version: cur.version } });
    }
    items.push({ id: it.id, file: e.file });
  }
  return { token, items };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  for (const lang of (process.argv[2] ?? "ar").split(",")) {
    const r = await seed(lang);
    console.log(`${lang}: ${r.items.length} items`);
  }
}
