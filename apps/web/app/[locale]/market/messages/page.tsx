"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { FormError, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { CONVERSATIONS_PAGE, listConversations, type Conversation } from "../../../../lib/api/market.ts";
import { formatMoment } from "../../../../lib/format.ts";
import { fill } from "../../../../lib/i18n/messages.ts";

// The person's conversations about listings (phase 4d, PRD M6), the latest first. The other side
// is only «the seller» or «the buyer» (D4-Q5).
export default function MessagesPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const [total, setTotal] = useState(0);
  const [closed, setClosed] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (offset: number) => {
    setError("");
    setBusy(true);
    try {
      const page = await listConversations(api, { offset, limit: CONVERSATIONS_PAGE });
      setConversations((old) => (offset && old ? [...old, ...page.conversations] : page.conversations));
      setTotal(page.total);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setClosed(true);
      else setError(generalError(t, e));
    } finally {
      setBusy(false);
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load(0);
  }, [ready, load]);

  return (
    <Shell signedIn>
      <div className="market">
        <Link className="back-link" href={`/${locale}/market`}>{t.market.back}</Link>
        <div>
          <h1 className="page-title">{t.market.messages}</h1>
          <p className="muted">{t.market.messagesIntro}</p>
        </div>
        <FormError message={error} />
        {closed ? (
          <p className="muted">{t.market.closed}</p>
        ) : conversations === null ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load(0)}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : conversations.length === 0 ? (
          <p className="muted">{t.market.messagesNone}</p>
        ) : (
          <>
            <ul className="conversation-list">
              {conversations.map((c) => (
                <li key={c.id}>
                  <Link className="card conversation-row" href={`/${locale}/market/messages/${encodeURIComponent(c.id)}`}
                    data-unread={c.unread > 0 ? "true" : undefined}>
                    <span className="conversation-title">{c.title}</span>
                    <span className="muted conversation-facts">
                      {t.market.yourSide[c.role]} · {formatMoment(c.last_message_at, locale)}
                      {c.open ? "" : ` · ${t.market.listingGone}`}
                    </span>
                    {c.unread > 0 ? <span className="conversation-unread">{fill(t.market.unread, { count: c.unread })}</span> : null}
                  </Link>
                </li>
              ))}
            </ul>
            {conversations.length < total ? (
              <button type="button" className="btn btn-secondary" disabled={busy}
                onClick={() => void load(conversations.length)}>{t.market.more}</button>
            ) : null}
          </>
        )}
      </div>
    </Shell>
  );
}
