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
import { decideReport, reportQueue, type ReportForReview } from "../../../../lib/api/market.ts";
import { textDir } from "../../../../lib/i18n/direction.ts";
import { fill } from "../../../../lib/i18n/messages.ts";
import { LIMITS } from "../../../../lib/market.ts";

// Reports on published listings, for market reviewers (phase 4d, PRD M7, X1): oldest first, with
// nothing about who reported. Keep the listing, or remove it with a reason its seller sees.
export default function ReportsPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [queue, setQueue] = useState<ReportForReview[] | null>(null);
  const [state, setState] = useState<"ok" | "closed" | "forbidden">("ok");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [reasonErrors, setReasonErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError("");
    try {
      setQueue(await reportQueue(api));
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

  async function decide(report: ReportForReview, result: "dismiss" | "remove") {
    const reason = (reasons[report.id] ?? "").trim();
    if (result === "remove" && !reason) {
      setReasonErrors((all) => ({ ...all, [report.id]: t.market.removeReasonNeeded }));
      document.getElementById(`reason-${report.id}`)?.focus();
      return;
    }
    setReasonErrors((all) => ({ ...all, [report.id]: "" }));
    setBusy(report.id);
    setError("");
    setNotice("");
    try {
      await decideReport(api, report.id, result, reason);
      // Removing a listing upholds every open report on it, so those leave the list too.
      setQueue((all) => (all ?? []).filter((r) => r.id !== report.id && (result === "dismiss" || r.listing_id !== report.listing_id)));
      setNotice(result === "dismiss" ? t.market.dismissed : t.market.removed);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setNotice(t.market.alreadyDecided);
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
          <h1 className="page-title">{t.market.reports}</h1>
          <p className="muted">{t.market.reportsIntro}</p>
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
          <p className="muted">{t.market.reportsNone}</p>
        ) : (
          <ul className="review-list">
            {queue.map((report) => (
              <li key={report.id} className="review-row">
                <ListingCard listing={report.listing} />
                <div className="review-decision">
                  <p><strong>{fill(t.market.reportOf, { reason: t.market.reasons[report.reason] })}</strong></p>
                  {report.details ? <p className="listing-description" dir={textDir(report.details)}>{report.details}</p> : null}
                  <TextAreaField id={`reason-${report.id}`} label={t.market.removeReason} hint={t.market.removeReasonHint}
                    rows={2} maxLength={LIMITS.reason} value={reasons[report.id] ?? ""} dir={textDir(reasons[report.id])}
                    error={reasonErrors[report.id] || null}
                    onChange={(e) => setReasons((all) => ({ ...all, [report.id]: e.target.value }))} />
                  <div className="outfit-actions">
                    <button type="button" className="btn btn-secondary" disabled={busy === report.id}
                      onClick={() => void decide(report, "dismiss")}>{t.market.dismiss}</button>
                    <button type="button" className="btn btn-primary" disabled={busy === report.id}
                      onClick={() => void decide(report, "remove")}>{t.market.remove}</button>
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
