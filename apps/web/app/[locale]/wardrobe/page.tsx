"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { Garment, Rail, type RailPiece } from "../../../components/garment.tsx";
import { Shell } from "../../../components/shell.tsx";
import { Field, FormError, SelectField, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { getDashboard } from "../../../lib/api/account.ts";
import { me } from "../../../lib/api/auth.ts";
import { listItems, wearItem } from "../../../lib/api/items.ts";
import type { Item, ItemStatus } from "../../../lib/api/types.ts";
import { todayIn } from "../../../lib/format.ts";
import { textDir } from "../../../lib/i18n/direction.ts";
import { fill, plural } from "../../../lib/i18n/messages.ts";
import { ITEM_TYPES, typeName } from "../../../lib/item-types.ts";
import { canWear } from "../../../lib/status.ts";
import { PALETTE_NAMES } from "../../../lib/stylist.ts";

type Filter = ItemStatus | "all" | "unworn";

// The wardrobe's own statuses, and donated items (PRD 4.8); for_sale has its own market pages.
// "unworn": available items not worn for the account's period (PRD W10), shown while it is on.
const FILTERS: Filter[] = ["all", "available", "laundry", "repair", "stored", "lost", "donated"];
const PAGE = 48;
// Words in the name or type, a type and a colour (PRD W9), together with the filter above. The
// server searches the whole wardrobe, not only the items on screen.
const NO_SEARCH = { q: "", type: "", colour: "" };
const TYPING_PAUSE_MS = 300;

export default function WardrobePage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [filter, setFilter] = useState<Filter>("all");
  const [form, setForm] = useState(NO_SEARCH);
  const [search, setSearch] = useState(NO_SEARCH);
  const latest = useRef(0);
  const [items, setItems] = useState<Item[]>([]);
  const [total, setTotal] = useState(0);
  const [summary, setSummary] = useState<{ total: number; available: number; unworn: number; days: number; byStatus: Partial<Record<ItemStatus, number>> } | null>(null);
  // The rail at the top: the first pieces of the whole wardrobe, whatever the filter shows.
  const [rail, setRail] = useState<RailPiece[] | null>(null);
  const [today, setToday] = useState(() => todayIn());
  const [wearing, setWearing] = useState("");
  const [toast, setToast] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fail = useCallback(
    (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else setError(generalError(t, e));
    },
    [locale, router, t],
  );

  const load = useCallback(
    async (offset: number) => {
      // An answer that comes after a newer question is dropped, so the list always fits the filters.
      const asked = ++latest.current;
      setLoading(true);
      setError("");
      try {
        const page = await listItems(api, {
          ...search, limit: PAGE, offset,
          ...(filter === "unworn" ? { unworn: true } : { status: filter === "all" ? undefined : filter }),
        });
        if (asked !== latest.current) return;
        setItems((previous) => (offset === 0 ? page.items : [...previous, ...page.items]));
        setTotal(page.total);
        if (offset === 0) {
          const whole = filter === "all" && !search.q && !search.type && !search.colour;
          const pieces = page.items.map((i) => ({ type: i.category, colour: i.primary_color }));
          setRail((shown) => (whole || shown === null ? pieces : shown));
        }
      } catch (e) {
        if (asked !== latest.current) return;
        fail(e);
      }
      setLoading(false);
    },
    [api, filter, search, fail],
  );

  useEffect(() => {
    if (ready) void load(0);
  }, [ready, load]);

  // A list choice searches at once; typing, after a short pause.
  useEffect(() => {
    const q = form.q.trim();
    const next = { ...form, q };
    if (next.q === search.q && next.type === search.type && next.colour === search.colour) return;
    const timer = setTimeout(() => setSearch(next), q === search.q ? 0 : TYPING_PAUSE_MS);
    return () => clearTimeout(timer);
  }, [form, search]);

  const loadSummary = useCallback(() => {
    getDashboard(api)
      .then((d) => setSummary({ total: d.total_items, available: d.by_status.available ?? 0, unworn: d.unworn_items, days: d.unworn_days, byStatus: d.by_status }))
      .catch(() => setSummary(null));
  }, [api]);

  useEffect(() => {
    if (!ready) return;
    loadSummary();
    // "Today" is the account's day, as on the server.
    me(api).then((account) => setToday(todayIn(account.timezone))).catch(() => undefined);
  }, [ready, api, loadSummary]);

  // The dashboard links here with ?filter=unworn.
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("filter") === "unworn") setFilter("unworn");
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(""), 3000);
    return () => clearTimeout(timer);
  }, [toast]);

  /** Record today's wear from the card. The server counts an item once a day. */
  async function wear(item: Item) {
    if (wearing) return;
    setWearing(item.id);
    try {
      const worn = await wearItem(api, item.id);
      setItems((list) => list.map((i) => (i.id === worn.id ? worn : i)));
      setToast(`${item.name}: ${t.itemPage.wornToday}`);
      loadSummary(); // it may have been one of the pieces not worn lately
    } catch (e) {
      // Said where the button is: the page's own error line may be far above the card.
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else setToast(e instanceof ApiError && e.status === 409 ? t.itemPage.cannotWear : generalError(t, e));
    }
    setWearing("");
  }

  const count = (value: Filter) =>
    !summary ? null : value === "all" ? summary.total : value === "unworn" ? summary.unworn : summary.byStatus[value] ?? 0;
  const unwornOn = (summary?.days ?? 0) > 0;
  const searching = Boolean(search.q || search.type || search.colour);
  const set = (field: keyof typeof NO_SEARCH) => (event: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [field]: event.target.value }));
  const days = summary ? plural(t.profile.unwornDays, summary.days, locale) : "";
  // "Donated" only once there is a donated item (or it is the filter on screen).
  const own = FILTERS.filter((f) => f !== "donated" || filter === "donated" || (summary?.byStatus.donated ?? 0) > 0);
  const filters: Filter[] = unwornOn || filter === "unworn" ? [...own, "unworn"] : own;

  return (
    <Shell signedIn>
      <div className="wardrobe-hero">
        <div className="wardrobe-hero-text">
          <h1 className="page-title">{t.wardrobe.title}</h1>
          <p className="wardrobe-summary" aria-live="polite">
            {summary ? fill(t.wardrobe.summary, { items: plural(t.wardrobe.itemCount, summary.total, locale), available: summary.available }) : ""}
          </p>
        </div>
        <Rail pieces={rail ?? []} loading={rail === null} />
      </div>
      <div className="wardrobe">
        <aside className="wardrobe-aside">
          {summary && unwornOn && summary.unworn > 0 && filter !== "unworn" ? (
            <p className="unworn-note">
              {fill(t.wardrobe.unwornNote, { items: plural(t.wardrobe.itemCount, summary.unworn, locale), days })}{" "}
              <button type="button" className="link-btn" onClick={() => setFilter("unworn")}>{t.wardrobe.unwornShow}</button>
            </p>
          ) : null}
          <div className="filter-group" data-scroll-row role="group" aria-label={t.wardrobe.statusGroup}>
            {filters.map((value) => (
              <button key={value} type="button" className="filter-btn" aria-pressed={filter === value}
                onClick={() => setFilter(value)}>
                {value === "all" ? t.wardrobe.all : value === "unworn" ? t.wardrobe.unworn : t.status[value]}
                {count(value) === null ? null : <span className="filter-count" aria-hidden="true">{count(value)}</span>}
              </button>
            ))}
          </div>
          <Link className="btn btn-primary" href={`/${locale}/wardrobe/new`}>
            {t.wardrobe.add}
          </Link>
          {summary && summary.total > 0 ? (
            <Link className="btn btn-secondary" href={`/${locale}/donate`}>{t.donate.fromWardrobe}</Link>
          ) : null}
        </aside>

        <section className="wardrobe-main" aria-busy={loading}>
          {summary?.total === 0 ? null : (
            <form className="wardrobe-search" role="search" aria-label={t.wardrobe.search} noValidate
              onSubmit={(e) => { e.preventDefault(); setSearch({ ...form, q: form.q.trim() }); }}>
              <Field id="q" label={t.wardrobe.q} value={form.q} maxLength={80} dir={textDir(form.q)} onChange={set("q")} />
              <SelectField id="type" label={t.wardrobe.type} value={form.type} onChange={set("type")}>
                <option value="">{t.wardrobe.any}</option>
                {ITEM_TYPES.map((type) => <option key={type.key} value={type.key}>{typeName(type, locale)}</option>)}
              </SelectField>
              <SelectField id="colour" label={t.wardrobe.colour} value={form.colour} onChange={set("colour")}>
                <option value="">{t.wardrobe.any}</option>
                {Object.entries(PALETTE_NAMES).map(([key, name]) => <option key={key} value={key}>{name[locale]}</option>)}
              </SelectField>
            </form>
          )}
          {searching ? (
            <p className="wardrobe-found">
              <span role="status">
                {loading || error ? "" : total === 0 ? t.wardrobe.noneFound
                  : fill(t.wardrobe.found, { items: plural(t.wardrobe.itemCount, total, locale) })}
              </span>
              <button type="button" className="link-btn" onClick={() => { setForm(NO_SEARCH); setSearch(NO_SEARCH); }}>
                {t.wardrobe.clearSearch}
              </button>
            </p>
          ) : null}
          <FormError message={error} />
          {error ? (
            <button type="button" className="btn btn-secondary" onClick={() => load(0)}>
              {t.common.retry}
            </button>
          ) : null}
          {!loading && !error && !searching && items.length === 0 ? (
            <div className="card empty-state">
              <p>
                {filter === "all" ? t.wardrobe.empty
                  : filter === "unworn" ? fill(t.wardrobe.emptyUnworn, { days }) : t.wardrobe.emptyFilter}
              </p>
              {filter === "all" ? (
                <Link className="btn btn-primary" href={`/${locale}/wardrobe/new`}>
                  {t.wardrobe.addFirst}
                </Link>
              ) : null}
            </div>
          ) : null}
          <ul className="item-grid">
            {items.map((item) => {
              const worn = item.last_worn_at !== null && item.last_worn_at >= today;
              return (
              <li key={item.id}>
                <article className="card item-card">
                <Link className="item-link" href={`/${locale}/wardrobe/${encodeURIComponent(item.id)}`}>
                  <div className="item-photo">
                    {item.cover_thumb_url ? (
                      // Signed links from the API, shown as they are (no image optimisation).
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={api.mediaUrl(item.cover_thumb_url)} alt="" loading="lazy" />
                    ) : (
                      <>
                        <Garment type={item.category} colour={item.primary_color} />
                        <span className="visually-hidden">{t.wardrobe.noPhoto}</span>
                      </>
                    )}
                  </div>
                  <div className="item-body">
                    <h2 className="item-name">{item.name}</h2>
                    <span className="status-pill" data-status={item.status}>
                      {t.status[item.status]}
                    </span>
                  </div>
                </Link>
                {canWear(item.status) ? (
                  <button type="button" className="wear-btn" data-worn={worn || undefined} aria-disabled={worn || undefined}
                    aria-busy={wearing === item.id} aria-label={`${worn ? t.itemPage.wearToday : t.stylist.wear}: ${item.name}`}
                    onClick={() => { if (!worn) void wear(item); }}>
                    {worn ? (
                      <svg className="tick" viewBox="0 0 18 18" aria-hidden="true" focusable="false"><path pathLength="1" d="M3 9.5l4 4 8-9" /></svg>
                    ) : null}
                    {worn ? t.itemPage.wearToday : t.stylist.wear}
                  </button>
                ) : null}
                </article>
              </li>
              );
            })}
          </ul>
          {loading ? <p className="muted">{t.common.loading}</p> : null}
          {!loading && items.length < total ? (
            <button type="button" className="btn btn-secondary" onClick={() => load(items.length)}>
              {t.wardrobe.more}
            </button>
          ) : null}
        </section>
      </div>
      <p className="toast" aria-live="polite">{toast}</p>
    </Shell>
  );
}
