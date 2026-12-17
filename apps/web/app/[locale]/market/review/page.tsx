"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { ListingCard } from "../../../../components/listing-card.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { FormError, FormStatus, TextAreaField, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { reviewListing, reviewQueue, type Listing } from "../../../../lib/api/market.ts";
import { textDir } from "../../../../lib/i18n/direction.ts";
import { fill } from "../../../../lib/i18n/messages.ts";
import { LIMITS } from "../../../../lib/market.ts";

// The content review queue for market reviewers (phase 4, part 4b): oldest first, approve or
// reject with a reason the seller sees. A listing the automatic check could not vouch for is
// marked, with the type its seller typed (phase 4g).
export default function ReviewPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [queue, setQueue] = useState<Listing[] | null>(null);
  const [state, setState] = useState<"ok" | "closed" | "forbidden">("ok");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [reasonErrors, setReasonErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError("");
    try {
      setQueue(await reviewQueue(api));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setState("closed");
      else if (e instanceof ApiError && e.status === 403) setState("forbidden");
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  async function decide(listing: Listing, result: "approve" | "reject") {
    const reason = (reasons[listing.id] ?? "").trim();
    if (result === "reject" && !reason) {
      setReasonErrors((all) => ({ ...all, [listing.id]: t.market.rejectReasonNeeded }));
      document.getElementById(`reason-${listing.id}`)?.focus();
      return;
    }
    setReasonErrors((all) => ({ ...all, [listing.id]: "" }));
    setBusy(listing.id);
    setError("");
    setNotice("");
    try {
      await reviewListing(api, listing.id, result, result === "reject" ? reason : undefined);
      setQueue((all) => (all ?? []).filter((l) => l.id !== listing.id));
      setNotice(result === "approve" ? t.market.approved : t.market.rejected);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setNotice(t.market.alreadyReviewed);
        void load();
      } else setError(generalError(t, e));
    } finally {
      setBusy(null);
    }
  }

  return (
    <Shell signedIn>
      <div className="market">
        <Link className="back-link" href={`/${locale}/market`}>{t.market.back}</Link>
        <div>
          <h1 className="page-title">{t.market.review}</h1>
          <p className="muted">{t.market.reviewIntro}</p>
        </div>
        <FormError message={error} />
        <FormStatus message={notice} />
        {state === "closed" ? (
          <p className="muted">{t.market.closed}</p>
        ) : state === "forbidden" ? (
          <p className="muted">{t.market.reviewOnly}</p>
        ) : queue === null ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : queue.length === 0 ? (
          <p className="muted">{t.market.reviewNone}</p>
        ) : (
          <ul className="review-list">
            {queue.map((listing) => (
              <li key={listing.id} className="review-row">
                <ListingCard listing={listing} />
                <div className="review-decision">
                  {listing.auto_flagged ? (
                    <p className="review-flag" role="note">
                      {listing.typed_type
                        ? fill(t.market.reviewFlag, { type: listing.typed_type })
                        : t.market.reviewFlagNoType}
                    </p>
                  ) : null}
                  {listing.description ? <p className="listing-description">{listing.description}</p> : null}
                  <TextAreaField id={`reason-${listing.id}`} label={t.market.rejectReason} hint={t.market.rejectReasonHint}
                    rows={2} maxLength={LIMITS.reason} value={reasons[listing.id] ?? ""} dir={textDir(reasons[listing.id])} error={reasonErrors[listing.id] || null}
                    onChange={(e) => setReasons((all) => ({ ...all, [listing.id]: e.target.value }))} />
                  <div className="outfit-actions">
                    <button type="button" className="btn btn-primary" disabled={busy === listing.id}
                      onClick={() => void decide(listing, "approve")}>{t.market.approve}</button>
                    <button type="button" className="btn btn-secondary" disabled={busy === listing.id}
                      onClick={() => void decide(listing, "reject")}>{t.market.reject}</button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Shell>
  );
}
