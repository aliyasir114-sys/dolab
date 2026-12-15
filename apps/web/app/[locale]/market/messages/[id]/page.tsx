"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { useApp } from "../../../../../components/app-context.tsx";
import { Shell } from "../../../../../components/shell.tsx";
import { FormError, TextAreaField, generalError } from "../../../../../components/ui.tsx";
import { useRequireSession } from "../../../../../components/use-require-session.ts";
import { ApiError } from "../../../../../lib/api/errors.ts";
import { getConversation, markRead, sendMessage, type Conversation, type Message } from "../../../../../lib/api/market.ts";
import { formatMoment } from "../../../../../lib/format.ts";
import { textDir } from "../../../../../lib/i18n/direction.ts";
import { fill } from "../../../../../lib/i18n/messages.ts";
import { LIMITS, messageError } from "../../../../../lib/market.ts";

/** New messages are fetched this often while the page is open and shown. */
const POLL_MS = 20_000;

// One conversation about a listing (phase 4d, PRD M6): its messages, oldest first, and a box to
// answer while the listing is still in the market.
export default function ConversationPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const id = String(useParams<{ id: string }>().id ?? "");
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState("");
  const [body, setBody] = useState("");
  const [bodyError, setBodyError] = useState("");
  const [sending, setSending] = useState(false);
  const last = useRef(0);

  const fail = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else if (e instanceof ApiError && e.status === 404) setMissing(true);
    else setError(generalError(t, e));
  }, [locale, router, t]);

  // Fetches the conversation (only what came after the last message shown), and marks it read.
  const load = useCallback(async () => {
    try {
      const detail = await getConversation(api, id, last.current || undefined);
      const { messages: fresh, ...summary } = detail;
      setConversation(summary);
      if (fresh.length) {
        setMessages((old) => [...old.filter((m) => m.n < fresh[0].n), ...fresh]);
        last.current = fresh[fresh.length - 1].n;
      }
      setError("");
      if (summary.unread > 0) setConversation(await markRead(api, id, summary.message_count));
    } catch (e) {
      fail(e);
    }
  }, [api, id, fail]);

  useEffect(() => {
    if (!ready) return;
    void load();
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void load();
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [ready, load]);

  async function send(event: FormEvent) {
    event.preventDefault();
    const problem = messageError(body);
    if (problem) {
      setBodyError(problem === "required" ? t.market.messageRequired : fill(t.market.tooLong, { max: LIMITS.message }));
      document.getElementById("message")?.focus();
      return;
    }
    setBodyError("");
    setSending(true);
    try {
      await sendMessage(api, id, body);
      setBody("");
      await load();
    } catch (e) {
      // 409: the listing ended meanwhile; reloading shows that no more messages can be sent.
      if (e instanceof ApiError && e.status === 409) await load();
      else fail(e);
    } finally {
      setSending(false);
    }
  }

  const back = <Link className="back-link" href={`/${locale}/market/messages`}>{t.market.messagesBack}</Link>;

  if (missing) {
    return (
      <Shell signedIn>
        {back}
        <p className="muted">{t.market.notFound}</p>
      </Shell>
    );
  }

  return (
    <Shell signedIn>
      <div className="market conversation">
        {back}
        {conversation === null ? (
          error ? <FormError message={error} /> : <p className="muted">{t.common.loading}</p>
        ) : (
          <>
            <div>
              <p className="muted">{t.market.yourSide[conversation.role]}</p>
              <h1 className="page-title">{conversation.title}</h1>
              {conversation.listing_id && conversation.open ? (
                <Link href={`/${locale}/market/${encodeURIComponent(conversation.listing_id)}`}>{t.market.openListing}</Link>
              ) : (
                <p className="muted">{t.market.listingGone}</p>
              )}
            </div>
            <ol className="message-list" aria-label={t.market.messages}>
              {messages.map((m) => (
                <li key={m.n} className="message" data-mine={m.mine ? "true" : undefined}>
                  <span className="message-who">{m.mine ? t.market.you : t.market.otherSide[conversation.role]}</span>
                  <p className="message-body" dir={textDir(m.body)}>{m.body}</p>
                  <span className="muted message-when">{formatMoment(m.created_at, locale)}</span>
                </li>
              ))}
            </ol>
            <FormError message={error} />
            {conversation.open ? (
              <form className="card" onSubmit={send} noValidate aria-label={t.market.sendMessage}>
                <TextAreaField id="message" label={t.market.message} hint={t.market.messageHint} rows={3} maxLength={LIMITS.message}
                  value={body} dir={textDir(body)} error={bodyError || null} onChange={(e) => setBody(e.target.value)} />
                <div className="outfit-actions">
                  <button type="submit" className="btn btn-primary" disabled={sending}>{t.market.sendMessage}</button>
                  <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.market.refresh}</button>
                </div>
              </form>
            ) : (
              <p className="muted">{t.market.conversationClosed}</p>
            )}
          </>
        )}
      </div>
    </Shell>
  );
}
