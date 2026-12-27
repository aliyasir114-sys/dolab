"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { CountryForm } from "../../../components/country-form.tsx";
import { ListingCard } from "../../../components/listing-card.tsx";
import { Shell, useMarketAnswer } from "../../../components/shell.tsx";
import { Field, FormError, SelectField, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { COUNTRY_NEEDED, KINDS, PAGE_SIZE, reportQueue, reviewQueue, searchListings, unreadMessages, type Listing, type ListingKind, type ListingSearch } from "../../../lib/api/market.ts";
import { textDir } from "../../../lib/i18n/direction.ts";
import { fill } from "../../../lib/i18n/messages.ts";
import { ITEM_TYPES, typeName } from "../../../lib/item-types.ts";
import { PALETTE_NAMES } from "../../../lib/stylist.ts";

const EMPTY = { q: "", type: "", colour: "", size: "", kind: "", currency: "", price_min: "", price_max: "" };

// The market (phase 4, parts 4b and 4d): published listings, newest first, with search (PRD M4),
// and links to the person's listings, messages and orders (and, for reviewers, the queues).
export default function MarketPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [form, setForm] = useState(EMPTY);
  const [search, setSearch] = useState<ListingSearch>({});
  const [listings, setListings] = useState<Listing[] | null>(null);
  const [total, setTotal] = useState(0);
  const [closed, setClosed] = useState(false);
  // The person has not chosen their country yet (phase 4e): the market asks for it first.
  const [needCountry, setNeedCountry] = useState(false);
  const [error, setError] = useState("");
  const [priceError, setPriceError] = useState("");
  const [busy, setBusy] = useState(false);
  // How many listings wait for review, for market reviewers only.
  const [waiting, setWaiting] = useState<number | null>(null);
  const [reports, setReports] = useState<number | null>(null);
  const [unread, setUnread] = useState(0);

  const load = useCallback(async (which: ListingSearch, offset: number) => {
    setError("");
    setBusy(true);
    try {
      const page = await searchListings(api, { ...which, offset, limit: PAGE_SIZE });
      setListings((old) => (offset && old ? [...old, ...page.listings] : page.listings));
      setTotal(page.total);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setClosed(true);
      else if (e instanceof ApiError && e.status === 409 && e.code === COUNTRY_NEEDED) setNeedCountry(true);
      else setError(generalError(t, e));
    } finally {
      setBusy(false);
    }
  }, [api, locale, router, t]);

  // The search waits for the market answer: someone who has not chosen their country yet is asked
  // for it first, without a refused search.
  const answer = useMarketAnswer(ready);
  const [chosen, setChosen] = useState("");
  const noCountry = answer !== null && answer.open && !answer.country && !chosen;
  useEffect(() => {
    if (!ready || answer === null) return;
    if (noCountry) setNeedCountry(true);
    else void load(search, 0);
  }, [ready, answer, noCountry, load, search]);

  // Only reviewers ask for the queue, and only those who decide reports (reviewers and the team's
  // report followers, notice #206) for the reports, so nobody gets a refused request.
  const reviewer = answer?.reviewer ?? false;
  const followsReports = answer?.reports ?? reviewer;
  useEffect(() => {
    if (!ready || !reviewer) return;
    reviewQueue(api).then((queue) => setWaiting(queue.length), () => setWaiting(null));
  }, [ready, reviewer, api]);
  useEffect(() => {
    if (!ready || !followsReports) return;
    reportQueue(api).then((queue) => setReports(queue.length), () => setReports(null));
  }, [ready, followsReports, api]);

  // Unread messages, for the link to the conversations. A failure leaves the plain link.
  useEffect(() => {
    if (!ready || closed) return;
    unreadMessages(api).then(setUnread, () => setUnread(0));
  }, [ready, closed, api]);

  function submit(event: FormEvent) {
    event.preventDefault();
    const priced = form.price_min.trim() || form.price_max.trim();
    if (priced && !form.currency.trim()) {
      setPriceError(t.market.priceNeedsCurrency);
      return;
    }
    setPriceError("");
    setSearch({ ...form, kind: (form.kind || undefined) as ListingKind | undefined });
  }

  const set = (field: keyof typeof EMPTY) => (value: string) => setForm((f) => ({ ...f, [field]: value }));

  return (
    <Shell signedIn>
      <div className="market">
        <div>
          <p className="muted">{t.market.caption}</p>
          <h1 className="page-title">{t.market.title}</h1>
          <p className="muted">{t.market.intro}</p>
        </div>

        {closed ? (
          <p className="muted">{t.market.closed}</p>
        ) : needCountry ? (
          <CountryForm onChosen={(country) => {
            setNeedCountry(false);
            setChosen(country); // the search runs again, now in that country
          }} />
        ) : (
          <>
            <p className="market-links">
              <Link href={`/${locale}/market/mine`}>{t.market.mine}</Link>
              <Link href={`/${locale}/market/messages`}>
                {unread ? fill(t.market.messagesLink, { count: unread }) : t.market.messages}
              </Link>
              <Link href={`/${locale}/market/orders`}>{t.market.orders}</Link>
              {waiting !== null ? (
                <Link href={`/${locale}/market/review`}>{fill(t.market.reviewLink, { count: waiting })}</Link>
              ) : null}
              {reports !== null ? (
                <Link href={`/${locale}/market/reports`}>{fill(t.market.reportsLink, { count: reports })}</Link>
              ) : null}
            </p>
            <form className="card market-search" onSubmit={submit} aria-label={t.market.search} noValidate>
              <Field id="q" label={t.market.q} value={form.q} maxLength={80} dir={textDir(form.q)} onChange={(e) => set("q")(e.target.value)} />
              <SelectField id="type" label={t.market.type} value={form.type} onChange={(e) => set("type")(e.target.value)}>
                <option value="">{t.market.any}</option>
                {ITEM_TYPES.map((type) => <option key={type.key} value={type.key}>{typeName(type, locale)}</option>)}
              </SelectField>
              <SelectField id="colour" label={t.market.colour} value={form.colour} onChange={(e) => set("colour")(e.target.value)}>
                <option value="">{t.market.any}</option>
                {Object.entries(PALETTE_NAMES).map(([key, name]) => <option key={key} value={key}>{name[locale]}</option>)}
              </SelectField>
              <Field id="size" label={t.market.size} value={form.size} maxLength={20} onChange={(e) => set("size")(e.target.value)} />
              <SelectField id="kind" label={t.market.kind} value={form.kind} onChange={(e) => set("kind")(e.target.value)}>
                <option value="">{t.market.any}</option>
                {KINDS.map((kind) => <option key={kind} value={kind}>{t.market.kinds[kind]}</option>)}
              </SelectField>
              <Field id="currency" label={t.market.currency} hint={t.market.currencyHint} value={form.currency} maxLength={3}
                dir="ltr" error={priceError} onChange={(e) => set("currency")(e.target.value)} />
              <Field id="price_min" label={t.market.priceMin} value={form.price_min} inputMode="decimal" dir="ltr"
                onChange={(e) => set("price_min")(e.target.value)} />
              <Field id="price_max" label={t.market.priceMax} value={form.price_max} inputMode="decimal" dir="ltr"
                onChange={(e) => set("price_max")(e.target.value)} />
              <div className="market-search-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>{t.market.find}</button>
              </div>
            </form>

            <FormError message={error} />
            {listings === null ? (
              error ? (
                <button type="button" className="btn btn-secondary" onClick={() => void load(search, 0)}>{t.common.retry}</button>
              ) : (
                <p className="muted">{t.common.loading}</p>
              )
            ) : (
              <>
                <p className="muted" role="status">{listings.length ? fill(t.market.found, { count: total }) : t.market.none}</p>
                <ul className="listing-grid">
                  {listings.map((listing) => <li key={listing.id}><ListingCard listing={listing} /></li>)}
                </ul>
                {listings.length < total ? (
                  <button type="button" className="btn btn-secondary" disabled={busy}
                    onClick={() => void load(search, listings.length)}>{t.market.more}</button>
                ) : null}
              </>
            )}
          </>
        )}
      </div>
    </Shell>
  );
}
