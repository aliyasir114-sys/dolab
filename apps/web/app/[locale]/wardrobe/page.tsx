"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { Shell } from "../../../components/shell.tsx";
import { FormError, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { getDashboard } from "../../../lib/api/account.ts";
import { listItems } from "../../../lib/api/items.ts";
import type { Item, ItemStatus } from "../../../lib/api/types.ts";
import { fill, plural } from "../../../lib/i18n/messages.ts";

type Filter = ItemStatus | "all" | "unworn";

// The pilot shows the wardrobe's own statuses; for_sale (market) and donated (hidden) come later.
// "unworn": available items not worn for the account's period (PRD W10), shown while it is on.
const FILTERS: Filter[] = ["all", "available", "laundry", "repair", "stored", "lost"];
const PAGE = 48;

export default function WardrobePage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [filter, setFilter] = useState<Filter>("all");
  const [items, setItems] = useState<Item[]>([]);
  const [total, setTotal] = useState(0);
  const [summary, setSummary] = useState<{ total: number; available: number; unworn: number; days: number } | null>(null);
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
      setLoading(true);
      setError("");
      try {
        const page = await listItems(api, filter === "unworn"
          ? { unworn: true, limit: PAGE, offset }
          : { status: filter === "all" ? undefined : filter, limit: PAGE, offset });
        setItems((previous) => (offset === 0 ? page.items : [...previous, ...page.items]));
        setTotal(page.total);
      } catch (e) {
        fail(e);
      }
      setLoading(false);
    },
    [api, filter, fail],
  );

  useEffect(() => {
    if (ready) void load(0);
  }, [ready, load]);

  useEffect(() => {
    if (!ready) return;
    getDashboard(api)
      .then((d) => setSummary({ total: d.total_items, available: d.by_status.available ?? 0, unworn: d.unworn_items, days: d.unworn_days }))
      .catch(() => setSummary(null));
  }, [ready, api]);

  // The dashboard links here with ?filter=unworn.
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("filter") === "unworn") setFilter("unworn");
  }, []);

  const unwornOn = (summary?.days ?? 0) > 0;
  const days = summary ? plural(t.profile.unwornDays, summary.days, locale) : "";
  const filters: Filter[] = unwornOn || filter === "unworn" ? [...FILTERS, "unworn"] : FILTERS;

  return (
    <Shell signedIn>
      <div className="wardrobe">
        <aside className="wardrobe-aside">
          <h1 className="page-title">{t.wardrobe.title}</h1>
          <p className="muted" aria-live="polite">
            {summary ? fill(t.wardrobe.summary, { items: plural(t.wardrobe.itemCount, summary.total, locale), available: summary.available }) : ""}
          </p>
          {summary && unwornOn && summary.unworn > 0 && filter !== "unworn" ? (
            <p className="unworn-note">
              {fill(t.wardrobe.unwornNote, { items: plural(t.wardrobe.itemCount, summary.unworn, locale), days })}{" "}
              <button type="button" className="link-btn" onClick={() => setFilter("unworn")}>{t.wardrobe.unwornShow}</button>
            </p>
          ) : null}
          <div className="filter-group" role="group" aria-label={t.wardrobe.statusGroup}>
            {filters.map((value) => (
              <button key={value} type="button" className="filter-btn" aria-pressed={filter === value}
                onClick={() => setFilter(value)}>
                {value === "all" ? t.wardrobe.all : value === "unworn" ? t.wardrobe.unworn : t.status[value]}
              </button>
            ))}
          </div>
          <Link className="btn btn-primary" href={`/${locale}/wardrobe/new`}>
            {t.wardrobe.add}
          </Link>
        </aside>

        <section className="wardrobe-main" aria-busy={loading}>
          <FormError message={error} />
          {error ? (
            <button type="button" className="btn btn-secondary" onClick={() => load(0)}>
              {t.common.retry}
            </button>
          ) : null}
          {!loading && !error && items.length === 0 ? (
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
            {items.map((item) => (
              <li key={item.id}>
                <Link className="item-link" href={`/${locale}/wardrobe/${encodeURIComponent(item.id)}`}>
                <article className="card item-card">
                  <div className="item-photo">
                    {item.cover_thumb_url ? (
                      // Signed links from the API, shown as they are (no image optimisation).
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={api.mediaUrl(item.cover_thumb_url)} alt="" loading="lazy" />
                    ) : (
                      <span>{t.wardrobe.noPhoto}</span>
                    )}
                  </div>
                  <div className="item-body">
                    <h2 className="item-name">{item.name}</h2>
                    <span className="status-pill" data-status={item.status}>
                      {t.status[item.status]}
                    </span>
                  </div>
                </article>
                </Link>
              </li>
            ))}
          </ul>
          {loading ? <p className="muted">{t.common.loading}</p> : null}
          {!loading && items.length < total ? (
            <button type="button" className="btn btn-secondary" onClick={() => load(items.length)}>
              {t.wardrobe.more}
            </button>
          ) : null}
        </section>
      </div>
    </Shell>
  );
}
