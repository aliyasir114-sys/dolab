"use client";

import Link from "next/link";
import type { Listing } from "../lib/api/market.ts";
import { formatPrice } from "../lib/format.ts";
import { colourLabel, kindLabel, stepText, typeLabel } from "../lib/market.ts";
import { useApp } from "./app-context.tsx";
import { Garment } from "./garment.tsx";

/** One listing in a grid: photo, title, price, and what it is. Shows its step on the seller's own. */
export function ListingCard({ listing, showStep = false }: { listing: Listing; showStep?: boolean }) {
  const { t, locale, api } = useApp();
  const cover = listing.photos[0]?.thumb_url;
  const facts = [typeLabel(listing.type, locale), colourLabel(listing.colour, locale), listing.size, kindLabel(t, listing.kind)]
    .filter(Boolean)
    .join(" · ");
  return (
    <Link className="card listing-card" href={`/${locale}/market/${encodeURIComponent(listing.id)}`}>
      <span className="listing-photo">
        {cover ? (
          // Signed links from the API, shown as they are (no image optimisation).
          // eslint-disable-next-line @next/next/no-img-element
          <img src={api.mediaUrl(cover)} alt="" loading="lazy" />
        ) : (
          <>
            <Garment type={listing.type} colour={listing.colour} />
            <span className="photo-note">{t.market.noPhoto}</span>
          </>
        )}
      </span>
      <span className="listing-body">
        <span className="listing-title">{listing.title}</span>
        <span className="listing-price">{formatPrice(listing.price, listing.currency, locale)}</span>
        <span className="muted listing-facts">{facts}</span>
        {showStep && listing.review_status ? (
          <span className="listing-step" data-step={listing.review_status}>{stepText(t, listing.review_status)}</span>
        ) : null}
      </span>
    </Link>
  );
}
