"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { ListingCard } from "../../../../components/listing-card.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { FormError, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { myListings, type Listing } from "../../../../lib/api/market.ts";
import { fill } from "../../../../lib/i18n/messages.ts";

// The person's own listings at every step (phase 4, part 4b).
export default function MyListingsPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [listings, setListings] = useState<Listing[] | null>(null);
  const [closed, setClosed] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      setListings(await myListings(api));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setClosed(true);
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  return (
    <Shell signedIn>
      <div className="market">
        <Link className="back-link" href={`/${locale}/market`}>{t.market.back}</Link>
        <div>
          <h1 className="page-title">{t.market.mine}</h1>
          <p className="muted">{t.market.mineIntro}</p>
        </div>
        <FormError message={error} />
        {closed ? (
          <p className="muted">{t.market.closed}</p>
        ) : listings === null ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : listings.length === 0 ? (
          <p className="muted">{t.market.mineNone}</p>
        ) : (
          <ul className="listing-grid">
            {listings.map((listing) => (
              <li key={listing.id}>
                <ListingCard listing={listing} showStep />
                {listing.reject_reason ? (
                  <p className="listing-reason">{fill(t.market.reason, { reason: listing.reject_reason })}</p>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
    </Shell>
  );
}
