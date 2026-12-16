"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ApiError } from "../lib/api/errors.ts";
import {
  COUNTRY_NEEDED, OTHER_COUNTRY, REPORT_REASONS, placeOrder, reportListing, startConversation, type Listing, type ReportReason,
} from "../lib/api/market.ts";
import { textDir } from "../lib/i18n/direction.ts";
import { fill } from "../lib/i18n/messages.ts";
import { LIMITS, messageError } from "../lib/market.ts";
import { useApp } from "./app-context.tsx";
import { FormError, FormStatus, SelectField, TextAreaField, generalError } from "./ui.tsx";

/**
 * What a buyer can do on someone else's listing (phase 4d, PRD M6, M7): write to the seller, ask
 * to buy, and report the listing. Payment and handover are agreed between them, outside the app.
 * `refresh` reloads the listing after the server says it changed (reserved, reported).
 */
export function ListingBuyer({ listing, refresh }: { listing: Listing; refresh: () => void }) {
  const { t, locale, api } = useApp();
  // The buyer's country (phase 4e): not chosen yet, or not the listing's.
  const countryError = (e: unknown) => !(e instanceof ApiError) ? null
    : e.code === COUNTRY_NEEDED ? t.market.countryFirst : e.code === OTHER_COUNTRY ? t.market.otherCountry : null;

  const [body, setBody] = useState("");
  const [bodyError, setBodyError] = useState("");
  const [writeError, setWriteError] = useState("");
  const [conversation, setConversation] = useState<string | null>(null);
  const [writing, setWriting] = useState(false);

  const [note, setNote] = useState("");
  const [orderError, setOrderError] = useState("");
  const [ordered, setOrdered] = useState(false);
  const [ordering, setOrdering] = useState(false);

  const [reason, setReason] = useState<ReportReason | "">("");
  const [details, setDetails] = useState("");
  const [reasonError, setReasonError] = useState("");
  const [reportError, setReportError] = useState("");
  const [reported, setReported] = useState<"no" | "sent" | "already">(listing.reported ? "already" : "no");
  const [reporting, setReporting] = useState(false);

  async function write(event: FormEvent) {
    event.preventDefault();
    const problem = messageError(body);
    if (problem) {
      setBodyError(problem === "required" ? t.market.messageRequired : fill(t.market.tooLong, { max: LIMITS.message }));
      document.getElementById("message")?.focus();
      return;
    }
    setBodyError("");
    setWriteError("");
    setWriting(true);
    try {
      const started = await startConversation(api, listing.id, body);
      setConversation(started.id);
      setBody("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) refresh();
      setWriteError(countryError(e) ?? generalError(t, e));
    } finally {
      setWriting(false);
    }
  }

  async function order(event: FormEvent) {
    event.preventDefault();
    setOrderError("");
    setOrdering(true);
    try {
      await placeOrder(api, listing.id, note);
      setOrdered(true);
      setNote("");
    } catch (e) {
      if (countryError(e)) {
        setOrderError(countryError(e) ?? "");
      } else if (e instanceof ApiError && e.status === 409) {
        setOrderError(listing.reserved ? t.market.reservedNow : t.market.alreadyOrdered);
        refresh();
      } else {
        if (e instanceof ApiError && e.status === 404) refresh();
        setOrderError(generalError(t, e));
      }
    } finally {
      setOrdering(false);
    }
  }

  async function report(event: FormEvent) {
    event.preventDefault();
    if (!reason) {
      setReasonError(t.market.reasonNeeded);
      document.getElementById("report-reason")?.focus();
      return;
    }
    setReasonError("");
    setReportError("");
    setReporting(true);
    try {
      await reportListing(api, listing.id, reason, details);
      setReported("sent");
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setReported("already");
      else setReportError(generalError(t, e));
    } finally {
      setReporting(false);
    }
  }

  return (
    <>
      <p className="muted">{t.market.outside}</p>

      <form className="card listing-action" onSubmit={write} noValidate aria-label={t.market.write}>
        <h2 className="subsection-title">{t.market.write}</h2>
        <TextAreaField id="message" label={t.market.message} hint={t.market.messageHint} rows={3} maxLength={LIMITS.message}
          value={body} dir={textDir(body)} error={bodyError || null} onChange={(e) => setBody(e.target.value)} />
        <FormError message={writeError} />
        <FormStatus message={conversation ? t.market.messageSent : ""} />
        <div className="outfit-actions">
          <button type="submit" className="btn btn-primary" disabled={writing}>{t.market.sendMessage}</button>
          {conversation ? (
            <Link href={`/${locale}/market/messages/${encodeURIComponent(conversation)}`}>{t.market.openConversation}</Link>
          ) : null}
        </div>
      </form>

      <form className="card listing-action" onSubmit={order} noValidate aria-label={t.market.buy}>
        <h2 className="subsection-title">{t.market.buy}</h2>
        {listing.reserved && !ordered ? (
          <p className="muted">{t.market.reservedNow}</p>
        ) : (
          <>
            <p className="muted">{t.market.buyIntro}</p>
            <TextAreaField id="note" label={t.market.note} optional={t.market.optional} rows={2} maxLength={LIMITS.note}
              value={note} dir={textDir(note)} onChange={(e) => setNote(e.target.value)} />
            <FormError message={orderError} />
            <FormStatus message={ordered ? t.market.ordered : ""} />
            <div className="outfit-actions">
              {ordered ? (
                <Link href={`/${locale}/market/orders`}>{t.market.orders}</Link>
              ) : (
                <button type="submit" className="btn btn-primary" disabled={ordering}>{t.market.buy}</button>
              )}
            </div>
          </>
        )}
      </form>

      <details className="listing-report">
        <summary>{t.market.report}</summary>
        <FormStatus message={reported === "sent" ? t.market.reported : ""} />
        {reported === "already" ? <p className="muted">{t.market.alreadyReported}</p> : null}
        {reported !== "no" ? null : (
          <form className="listing-report-form" onSubmit={report} noValidate aria-label={t.market.report}>
            <p className="muted">{t.market.reportIntro}</p>
            <SelectField id="report-reason" label={t.market.reportReason} value={reason} error={reasonError || null}
              onChange={(e) => setReason(e.target.value as ReportReason | "")}>
              <option value="" disabled>{t.market.reportReason}</option>
              {REPORT_REASONS.map((r) => <option key={r} value={r}>{t.market.reasons[r]}</option>)}
            </SelectField>
            <TextAreaField id="report-details" label={t.market.reportDetails} optional={t.market.optional} rows={2} maxLength={LIMITS.details}
              value={details} dir={textDir(details)} onChange={(e) => setDetails(e.target.value)} />
            <FormError message={reportError} />
            <div className="outfit-actions">
              <button type="submit" className="btn btn-secondary" disabled={reporting}>{t.market.reportSend}</button>
            </div>
          </form>
        )}
      </details>
    </>
  );
}
