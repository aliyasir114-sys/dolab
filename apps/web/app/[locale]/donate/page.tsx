"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { ConfirmDialog } from "../../../components/dialog.tsx";
import { Garment } from "../../../components/garment.tsx";
import { Shell } from "../../../components/shell.tsx";
import { ChoiceChips, Field, FormError, FormStatus, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { MAX_DONATION_ITEMS, MAX_RECIPIENT_NAME, UNDO_WINDOW_PASSED, canCancel, cancelDonation, donate, listDonations, type Donation, type RecipientType } from "../../../lib/api/donations.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { listItems } from "../../../lib/api/items.ts";
import type { Item } from "../../../lib/api/types.ts";
import { formatMoment } from "../../../lib/format.ts";
import { textDir } from "../../../lib/i18n/direction.ts";
import { fill, plural } from "../../../lib/i18n/messages.ts";
import { canDonate } from "../../../lib/status.ts";

// Donations (PRD 4.8; design/Donate.dc.html): choose items, say who they go to, confirm. The
// server moves them to "donated" (D3). Items not worn for a while come first (D4), and the
// history (D5) says how each donation was handed over, never that a recipient confirmed it (D7).
const PAGE = 200;

/** Every item of the wardrobe, page by page (the server sends at most 200 at a time). */
async function wholeWardrobe(load: (offset: number) => Promise<{ items: Item[]; total: number }>): Promise<Item[]> {
  const all: Item[] = [];
  for (;;) {
    const page = await load(all.length);
    all.push(...page.items);
    if (page.items.length === 0 || all.length >= page.total) return all;
  }
}

export default function DonatePage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [items, setItems] = useState<Item[] | null>(null);
  const [names, setNames] = useState<Map<string, string>>(new Map());
  const [unworn, setUnworn] = useState<Set<string>>(new Set());
  const [history, setHistory] = useState<Donation[]>([]);
  const [chosen, setChosen] = useState<Set<string>>(new Set());
  const [recipient, setRecipient] = useState<RecipientType>("charity");
  const [recipientName, setRecipientName] = useState("");
  const [asking, setAsking] = useState(false);
  const [undoing, setUndoing] = useState<Donation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dialogError, setDialogError] = useState("");
  const [notice, setNotice] = useState("");
  const preselected = useRef(false);

  const fail = useCallback((e: unknown, where: (m: string) => void = setError) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else where(generalError(t, e));
  }, [locale, router, t]);

  const load = useCallback(async () => {
    setError("");
    try {
      const [all, stale, done] = await Promise.all([
        wholeWardrobe((offset) => listItems(api, { limit: PAGE, offset })),
        wholeWardrobe((offset) => listItems(api, { unworn: true, limit: PAGE, offset })),
        listDonations(api),
      ]);
      const staleIds = new Set(stale.map((i) => i.id));
      // Not worn for a while first (D4), then the rest in the wardrobe's own order.
      const givable = all.filter((i) => canDonate(i.status));
      givable.sort((a, b) => Number(staleIds.has(b.id)) - Number(staleIds.has(a.id)));
      setItems(givable);
      setNames(new Map(all.map((i) => [i.id, i.name])));
      setUnworn(staleIds);
      setHistory([...done].reverse());
      if (!preselected.current) {
        preselected.current = true;
        // From an item's page: /donate?item=<id> starts with that item chosen.
        const wanted = new URLSearchParams(window.location.search).get("item");
        if (wanted && givable.some((i) => i.id === wanted)) setChosen(new Set([wanted]));
      }
    } catch (e) {
      fail(e);
    }
  }, [api, fail]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  function toggle(id: string) {
    setNotice("");
    setChosen((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function ask(event: FormEvent) {
    event.preventDefault();
    setNotice("");
    if (chosen.size === 0) return setError(t.donate.pickOne);
    if (chosen.size > MAX_DONATION_ITEMS) return setError(fill(t.donate.tooMany, { max: MAX_DONATION_ITEMS }));
    setError("");
    setDialogError("");
    setAsking(true);
  }

  async function send() {
    if (busy) return;
    setBusy(true);
    setDialogError("");
    try {
      const done = await donate(api, [...chosen], recipient, recipientName);
      setAsking(false);
      setChosen(new Set());
      setRecipientName("");
      // The list is true again before the page says it is done.
      await load();
      setNotice(fill(t.donate.done, { items: plural(t.wardrobe.itemCount, done.item_ids.length, locale) }));
    } catch (e) {
      // 409: an item changed status meanwhile (another device). Load again so the list is true.
      if (e instanceof ApiError && (e.status === 409 || e.status === 404)) {
        setAsking(false);
        setError(t.itemPage.conflict);
        setChosen(new Set());
        await load();
      } else {
        fail(e, setDialogError);
      }
    } finally {
      setBusy(false);
    }
  }

  async function undo() {
    if (busy || !undoing) return;
    setBusy(true);
    setDialogError("");
    try {
      await cancelDonation(api, undoing.id);
      setUndoing(null);
      await load();
      setNotice(t.donate.undone);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409 && e.code === UNDO_WINDOW_PASSED) setDialogError(t.donate.undoLate);
      else if (e instanceof ApiError && e.status === 404) {
        setUndoing(null);
        await load();
      } else fail(e, setDialogError);
    } finally {
      setBusy(false);
    }
  }

  const count = plural(t.wardrobe.itemCount, chosen.size, locale);

  return (
    <Shell signedIn>
      <div className="donate">
        <div>
          <p className="muted">{t.donate.caption}</p>
          <h1 className="page-title">{t.donate.title}</h1>
          <p className="muted">{t.donate.intro}</p>
        </div>

        <FormStatus message={notice} />
        <FormError message={error} />

        {!ready || !items ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : (
          <form className="card donate-form" method="post" onSubmit={ask} noValidate>
            <fieldset className="donate-pick">
              <legend className="section-title">{t.donate.pickTitle}</legend>
              <p className="form-hint">{t.donate.pickHint}</p>
              {items.length === 0 ? (
                <p className="muted">{t.donate.none}</p>
              ) : (
                <ul className="donate-items">
                  {items.map((item) => (
                    <li key={item.id}>
                      <label className="donate-item">
                        <input type="checkbox" checked={chosen.has(item.id)} onChange={() => toggle(item.id)} />
                        <span className="donate-photo">
                          {item.cover_thumb_url ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img src={api.mediaUrl(item.cover_thumb_url)} alt="" loading="lazy" />
                          ) : (
                            <Garment type={item.category} colour={item.primary_color} />
                          )}
                        </span>
                        <span className="donate-text">
                          <span className="donate-name" dir={textDir(item.name)}>{item.name}</span>
                          <span className="muted">
                            {t.status[item.status]}
                            {unworn.has(item.id) ? ` · ${t.donate.unworn}` : ""}
                          </span>
                        </span>
                      </label>
                    </li>
                  ))}
                </ul>
              )}
              <p className="muted" aria-live="polite">{chosen.size ? fill(t.donate.selected, { items: count }) : ""}</p>
            </fieldset>

            <ChoiceChips
              name="recipient"
              legend={t.donate.recipientTitle}
              options={[{ value: "charity", label: t.donate.charity }, { value: "person", label: t.donate.person }]}
              value={recipient}
              onChange={(v) => setRecipient(v as RecipientType)}
            />
            <Field id="recipient-name" label={recipient === "charity" ? t.donate.charityName : t.donate.personName}
              optional={t.item.optional} hint={t.donate.nameHint} maxLength={MAX_RECIPIENT_NAME}
              dir={textDir(recipientName)} value={recipientName} onChange={(e) => setRecipientName(e.target.value)} />

            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={items.length === 0}>{t.donate.submit}</button>
            </div>
          </form>
        )}

        <section className="card donate-history" aria-labelledby="donate-history">
          <h2 id="donate-history" className="section-title">{t.donate.historyTitle}</h2>
          {history.length === 0 ? (
            <p className="muted">{t.donate.historyEmpty}</p>
          ) : (
            <>
              <p className="form-hint">{t.donate.unconfirmed}</p>
              <ol className="history">
                {history.map((d) => (
                  <li key={d.id}>
                    <span>
                      <strong>{d.recipient_type === "charity" ? t.donate.toCharity : t.donate.toPerson}</strong>
                      {d.recipient_name ? <>: <bdi>{d.recipient_name}</bdi></> : null}
                      {" — "}
                      {d.item_ids.map((id, n) => (
                        <span key={id}>
                          {n ? (locale === "ar" ? "، " : ", ") : ""}
                          {names.has(id) ? (
                            <Link href={`/${locale}/wardrobe/${encodeURIComponent(id)}`}><bdi>{names.get(id)}</bdi></Link>
                          ) : t.donate.gone}
                        </span>
                      ))}
                    </span>
                    <time className="muted" dateTime={d.confirmed_at}>{formatMoment(d.confirmed_at, locale)}</time>
                    {canCancel(d) ? (
                      <span className="donate-undo">
                        <span className="muted">{fill(t.donate.undoUntil, { time: formatMoment(d.cancellable_until, locale) })}</span>
                        <button type="button" className="btn btn-secondary btn-small"
                          onClick={() => { setNotice(""); setDialogError(""); setUndoing(d); }}>
                          {t.donate.undo}
                        </button>
                      </span>
                    ) : null}
                  </li>
                ))}
              </ol>
            </>
          )}
        </section>
      </div>

      <ConfirmDialog
        open={asking}
        title={fill(t.donate.confirmTitle, { items: count })}
        body={<p>{t.donate.confirmBody}</p>}
        confirmLabel={t.donate.confirm}
        cancelLabel={t.common.cancel}
        closeLabel={t.common.closeDialog}
        busy={busy}
        error={dialogError}
        onConfirm={() => void send()}
        onCancel={() => { if (!busy) setAsking(false); }}
      />
      <ConfirmDialog
        open={undoing !== null}
        title={t.donate.undoTitle}
        body={<p>{t.donate.undoBody}</p>}
        confirmLabel={t.donate.undoConfirm}
        cancelLabel={t.common.cancel}
        closeLabel={t.common.closeDialog}
        busy={busy}
        error={dialogError}
        onConfirm={() => void undo()}
        onCancel={() => { if (!busy) setUndoing(null); }}
      />
    </Shell>
  );
}
