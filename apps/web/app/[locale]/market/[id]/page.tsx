"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { ConfirmDialog } from "../../../../components/dialog.tsx";
import { Garment } from "../../../../components/garment.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { ListingBuyer } from "../../../../components/listing-buyer.tsx";
import { FormError, FormStatus, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { OPEN_STEPS, VISIBLE_STEPS, confirmListing, getListing, withdrawListing, type Listing } from "../../../../lib/api/market.ts";
import { formatPrice } from "../../../../lib/format.ts";
import { fill } from "../../../../lib/i18n/messages.ts";
import { colourLabel, kindLabel, ratingText, stepText, typeLabel } from "../../../../lib/market.ts";

// One listing (phase 4, parts 4b and 4d). Its seller also sees its step, and confirms or withdraws
// it; anyone else writes to the seller, asks to buy it, or reports it.
export default function ListingPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const id = String(useParams<{ id: string }>().id ?? "");
  const [listing, setListing] = useState<Listing | null>(null);
  const [shown, setShown] = useState(0);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [asking, setAsking] = useState(false);
  const [dialogError, setDialogError] = useState("");

  const fail = useCallback((e: unknown, where: (m: string) => void = setError) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else if (e instanceof ApiError && e.status === 404) setMissing(true);
    else if (e instanceof ApiError && e.status === 409) {
      where(generalError(t, e));
      void getListing(api, id).then(setListing).catch(() => undefined);
    } else where(generalError(t, e));
  }, [api, id, locale, router, t]);

  useEffect(() => {
    if (!ready) return;
    getListing(api, id).then(setListing).catch(fail);
  }, [ready, api, id, fail]);

  async function confirm() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      setListing(await confirmListing(api, id));
      setNotice(t.market.confirmed);
    } catch (e) {
      fail(e);
    } finally {
      setBusy(false);
    }
  }

  async function withdraw() {
    setBusy(true);
    setDialogError("");
    try {
      setListing(await withdrawListing(api, id));
      setAsking(false);
      setNotice(t.market.withdrawn);
    } catch (e) {
      fail(e, setDialogError);
    } finally {
      setBusy(false);
    }
  }

  const reload = useCallback(() => {
    getListing(api, id).then(setListing).catch(fail);
  }, [api, id, fail]);

  const back = <Link className="back-link" href={`/${locale}/market`}>{t.market.back}</Link>;

  if (missing) {
    return (
      <Shell signedIn>
        {back}
        <p className="muted">{t.market.notFound}</p>
      </Shell>
    );
  }

  const photo = listing?.photos[shown] ?? listing?.photos[0];
  const facts = listing
    ? [
        [t.market.type, typeLabel(listing.type, locale)],
        [t.market.colour, colourLabel(listing.colour, locale)],
        [t.market.size, listing.size],
        [t.market.kind, kindLabel(t, listing.kind)],
      ].filter((pair): pair is [string, string] => Boolean(pair[1]))
    : [];

  return (
    <Shell signedIn>
      <div className="listing-page">
        {back}
        {!listing ? (
          error ? <FormError message={error} /> : <p className="muted">{t.common.loading}</p>
        ) : (
          <>
            <div className="listing-gallery">
              <span className="listing-photo listing-photo-large">
                {photo ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={api.mediaUrl(photo.url)} alt="" />
                ) : (
                  <>
                    <Garment type={listing.type} colour={listing.colour} />
                    <span className="photo-note">{t.market.noPhoto}</span>
                  </>
                )}
              </span>
              {listing.photos.length > 1 ? (
                <ul className="listing-thumbs">
                  {listing.photos.map((p, n) => (
                    <li key={p.thumb_url}>
                      <button type="button" className="thumb" aria-pressed={n === shown} aria-label={fill(t.itemPage.showPhoto, { n: n + 1 })}
                        onClick={() => setShown(n)}>
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={api.mediaUrl(p.thumb_url)} alt="" loading="lazy" />
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
            <div className="listing-info">
              <h1 className="page-title">{listing.title}</h1>
              <p className="listing-price listing-price-large">{formatPrice(listing.price, listing.currency, locale)}</p>
              {listing.mine ? null : (
                <p className="muted">{ratingText(t, listing.seller_rating, listing.seller_ratings) ?? t.market.noRatings}</p>
              )}
              <dl className="listing-facts-list">
                {facts.map(([label, value]) => (
                  <div key={label}>
                    <dt className="muted">{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
              {listing.description ? (
                <>
                  <h2 className="subsection-title">{t.market.description}</h2>
                  <p className="listing-description">{listing.description}</p>
                </>
              ) : null}

              <FormStatus message={notice} />
              <FormError message={error} />

              {listing.mine && listing.review_status ? (
                <div className="card listing-owner">
                  <p>
                    <span className="muted">{t.market.step}: </span>
                    <strong>{stepText(t, listing.review_status)}</strong>
                  </p>
                  {listing.reject_reason ? <p>{fill(t.market.reason, { reason: listing.reject_reason })}</p> : null}
                  {listing.auto_flagged && listing.review_status === "auto_checked" ? (
                    <p className="muted listing-flag">{t.market.flaggedForSeller}</p>
                  ) : null}
                  <div className="outfit-actions">
                    {listing.review_status === "content_reviewed" ? (
                      <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void confirm()}>
                        {t.market.confirm}
                      </button>
                    ) : null}
                    {VISIBLE_STEPS.includes(listing.review_status) ? (
                      <Link className="btn btn-secondary" href={`/${locale}/market/orders`}>{t.market.orders}</Link>
                    ) : null}
                    {OPEN_STEPS.includes(listing.review_status) ? (
                      <button type="button" className="btn btn-secondary" disabled={busy}
                        onClick={() => { setDialogError(""); setAsking(true); }}>
                        {t.market.withdraw}
                      </button>
                    ) : null}
                  </div>
                </div>
              ) : listing.mine ? (
                <p className="muted">{t.market.ownListing}</p>
              ) : (
                <ListingBuyer listing={listing} refresh={reload} />
              )}
            </div>
          </>
        )}
      </div>
      <ConfirmDialog
        open={asking}
        title={t.market.withdrawTitle}
        body={<p>{t.market.withdrawBody}</p>}
        confirmLabel={t.market.withdraw}
        cancelLabel={t.common.cancel}
        closeLabel={t.common.closeDialog}
        busy={busy}
        error={dialogError}
        onConfirm={() => void withdraw()}
        onCancel={() => { if (!busy) setAsking(false); }}
      />
    </Shell>
  );
}
