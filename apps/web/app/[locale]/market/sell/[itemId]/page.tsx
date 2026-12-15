"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useApp } from "../../../../../components/app-context.tsx";
import { CountryForm } from "../../../../../components/country-form.tsx";
import { Shell, useMarketAnswer } from "../../../../../components/shell.tsx";
import { ChoiceChips, Field, FormError, TextAreaField, generalError } from "../../../../../components/ui.tsx";
import { useRequireSession } from "../../../../../components/use-require-session.ts";
import { ApiError } from "../../../../../lib/api/errors.ts";
import { getItem } from "../../../../../lib/api/items.ts";
import { COUNTRY_NEEDED, KINDS, createListing, type ListingKind } from "../../../../../lib/api/market.ts";
import { currencyOf } from "../../../../../lib/countries.ts";
import type { Item } from "../../../../../lib/api/types.ts";
import { textDir } from "../../../../../lib/i18n/direction.ts";
import { fill, type Messages } from "../../../../../lib/i18n/messages.ts";
import { LIMITS, canSell, listingInput, validateListing, type ListingFieldError, type ListingForm } from "../../../../../lib/market.ts";

function message(t: Messages, field: keyof ListingForm, code: ListingFieldError): string {
  if (code === "required") return t.common.required;
  if (code === "price") return t.market.priceError;
  if (code === "currency") return t.market.currencyError;
  return fill(t.market.tooLong, { max: LIMITS[field as keyof typeof LIMITS] ?? 80 });
}

// Put a wardrobe item up for sale (phase 4, part 4b; PRD M5). The server checks it at once; a
// reviewer then checks the content, and the seller confirms it to publish it.
export default function SellPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const itemId = String(useParams<{ itemId: string }>().itemId ?? "");
  const [item, setItem] = useState<Item | null>(null);
  const [form, setForm] = useState<ListingForm>({ title: "", description: "", price: "", currency: "", size: "", kind: "used" });
  const [errors, setErrors] = useState<Partial<Record<keyof ListingForm, string>>>({});
  const [error, setError] = useState("");
  const [missing, setMissing] = useState(false);
  const [busy, setBusy] = useState(false);
  // The seller has not chosen their country yet (phase 4e): asked for, then the listing is sent.
  const [needCountry, setNeedCountry] = useState(false);
  const answer = useMarketAnswer(ready);
  const country = answer?.country;
  // Asked before the form is filled in, not after a refused send.
  useEffect(() => {
    if (answer?.open && !answer.country) setNeedCountry(true);
  }, [answer]);

  const fail = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else if (e instanceof ApiError && e.status === 404) setMissing(true);
    else if (e instanceof ApiError && e.status === 409 && e.code === COUNTRY_NEEDED) setNeedCountry(true);
    else if (e instanceof ApiError && e.status === 409) setError(t.market.cannotSell);
    else setError(generalError(t, e));
  }, [locale, router, t]);

  useEffect(() => {
    if (!ready) return;
    getItem(api, itemId)
      .then((found) => {
        setItem(found);
        setForm((f) => ({ ...f, title: found.name.slice(0, LIMITS.title), currency: found.currency ?? f.currency }));
      })
      .catch(fail);
  }, [ready, api, itemId, fail]);

  // The usual currency of the seller's country fills an empty price currency in ahead (phase 4e).
  useEffect(() => {
    const usual = currencyOf(country);
    if (usual) setForm((f) => (f.currency ? f : { ...f, currency: usual }));
  }, [country]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const found = validateListing(form);
    const shown = Object.fromEntries(
      Object.entries(found).map(([field, code]) => [field, message(t, field as keyof ListingForm, code)]),
    );
    setErrors(shown);
    setError("");
    if (Object.keys(shown).length) return;
    setBusy(true);
    try {
      const listing = await createListing(api, listingInput(itemId, form));
      if (listing.review_status === "rejected") {
        setError(listing.reject_reason?.includes("quick-pick") ? t.market.notClothing
          : fill(t.market.rejectedNow, { reason: listing.reject_reason ?? "" }));
      } else {
        router.push(`/${locale}/market/${encodeURIComponent(listing.id)}`);
      }
    } catch (e) {
      fail(e);
    } finally {
      setBusy(false);
    }
  }

  const set = (field: keyof ListingForm) => (value: string) => setForm((f) => ({ ...f, [field]: value }));
  const back = <Link className="back-link" href={`/${locale}/wardrobe/${encodeURIComponent(itemId)}`}>{t.itemPage.back}</Link>;

  if (missing) {
    return (
      <Shell signedIn>
        {back}
        <p className="muted">{t.itemPage.notFound}</p>
      </Shell>
    );
  }

  return (
    <Shell signedIn>
      <div className="market sell">
        {back}
        <div>
          <h1 className="page-title">{t.market.sellTitle}</h1>
          <p className="muted">{t.market.sellIntro}</p>
        </div>
        {!item ? (
          error ? <FormError message={error} /> : <p className="muted">{t.common.loading}</p>
        ) : !canSell(item.status) ? (
          <p>{item.status === "for_sale" ? <Link href={`/${locale}/market/mine`}>{t.market.onSale}</Link> : t.market.cannotSell}</p>
        ) : needCountry ? (
          <CountryForm onChosen={(chosen) => {
            setNeedCountry(false);
            setForm((f) => (f.currency ? f : { ...f, currency: currencyOf(chosen) }));
          }} />
        ) : (
          <form className="card sell-form" onSubmit={(e) => void submit(e)} noValidate>
            <p>{fill(t.market.item, { name: item.name })}</p>
            <Field id="title" label={t.market.listingTitle} value={form.title} maxLength={LIMITS.title} required dir={textDir(form.title)}
              error={errors.title} onChange={(e) => set("title")(e.target.value)} />
            <Field id="price" label={t.market.price} value={form.price} inputMode="decimal" dir="ltr" required
              error={errors.price} onChange={(e) => set("price")(e.target.value)} />
            <Field id="currency" label={t.market.currency} hint={t.market.currencyHint} value={form.currency} maxLength={3}
              dir="ltr" required error={errors.currency} onChange={(e) => set("currency")(e.target.value)} />
            <Field id="size" label={t.market.size} optional={t.market.optional} value={form.size} maxLength={LIMITS.size} dir={textDir(form.size)}
              error={errors.size} onChange={(e) => set("size")(e.target.value)} />
            <ChoiceChips name="kind" legend={t.market.kind} value={form.kind}
              options={KINDS.map((k) => ({ value: k, label: t.market.kinds[k] }))}
              onChange={(v) => set("kind")(v as ListingKind)} />
            <TextAreaField id="description" label={t.market.description} optional={t.market.optional} rows={4}
              maxLength={LIMITS.description} value={form.description} dir={textDir(form.description)} error={errors.description}
              onChange={(e) => set("description")(e.target.value)} />
            <FormError message={error} />
            <div className="outfit-actions">
              <button type="submit" className="btn btn-primary" disabled={busy}>{t.market.send}</button>
            </div>
          </form>
        )}
      </div>
    </Shell>
  );
}
