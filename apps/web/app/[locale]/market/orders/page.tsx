"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { ConfirmDialog } from "../../../../components/dialog.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { ChoiceChips, FormError, FormStatus, TextAreaField, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import {
  listOrders, orderAction, rateOrder, removeRating, type Order, type OrderAction, type Role,
} from "../../../../lib/api/market.ts";
import { formatMoment, formatPrice } from "../../../../lib/format.ts";
import { textDir } from "../../../../lib/i18n/direction.ts";
import { fill } from "../../../../lib/i18n/messages.ts";
import { LIMITS, canRate, orderActions, orderStateText } from "../../../../lib/market.ts";

const PAGE = 50;

// The person's orders (phase 4d, PRD M6, M7): what they ask to buy and what others ask to buy from
// them. The seller accepts, declines or completes; either side cancels; the buyer rates the seller
// after the sale. Payment and handover are agreed between them, outside the app.
export default function OrdersPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [role, setRole] = useState<Role>("buyer");
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [total, setTotal] = useState(0);
  const [closed, setClosed] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [completing, setCompleting] = useState<Order | null>(null);
  const [dialogError, setDialogError] = useState("");

  const load = useCallback(async (which: Role, offset: number) => {
    setError("");
    try {
      const page = await listOrders(api, { role: which, offset, limit: PAGE });
      setOrders((old) => (offset && old ? [...old, ...page.orders] : page.orders));
      setTotal(page.total);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setClosed(true);
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load(role, 0);
  }, [ready, load, role]);

  function replace(order: Order) {
    setOrders((all) => (all ?? []).map((o) => (o.id === order.id ? order : o)));
  }

  async function act(order: Order, action: OrderAction, where: (m: string) => void = setError) {
    setBusy(order.id);
    setError("");
    setNotice("");
    try {
      replace(await orderAction(api, order.id, action));
      setNotice(t.market.actionDone[action]);
      setCompleting(null);
      // Accepting or completing one order changes the others on the same listing.
      if (action === "accept" || action === "complete") void load(role, 0);
    } catch (e) {
      if (e instanceof ApiError && (e.status === 409 || e.status === 404)) {
        setCompleting(null);
        setNotice(t.market.orderChanged);
        void load(role, 0);
      } else where(generalError(t, e));
    } finally {
      setBusy(null);
    }
  }

  function pick(which: Role) {
    if (which === role) return;
    setOrders(null);
    setNotice("");
    setRole(which);
  }

  return (
    <Shell signedIn>
      <div className="market">
        <Link className="back-link" href={`/${locale}/market`}>{t.market.back}</Link>
        <div>
          <h1 className="page-title">{t.market.orders}</h1>
          <p className="muted">{t.market.ordersIntro}</p>
          <p className="muted">{t.market.outside}</p>
        </div>
        {closed ? (
          <p className="muted">{t.market.closed}</p>
        ) : (
          <>
            <div className="filter-group" role="group" aria-label={t.market.orders}>
              {(["buyer", "seller"] as const).map((which) => (
                <button key={which} type="button" className="filter-btn" aria-pressed={role === which}
                  onClick={() => pick(which)}>
                  {which === "buyer" ? t.market.buying : t.market.selling}
                </button>
              ))}
            </div>
            <FormError message={error} />
            <FormStatus message={notice} />
            {orders === null ? (
              error ? (
                <button type="button" className="btn btn-secondary" onClick={() => void load(role, 0)}>{t.common.retry}</button>
              ) : (
                <p className="muted">{t.common.loading}</p>
              )
            ) : orders.length === 0 ? (
              <p className="muted">{t.market.ordersNone}</p>
            ) : (
              <>
                <ul className="order-list">
                  {orders.map((order) => (
                    <li key={order.id} className="card order-row" data-status={order.status}>
                      <div className="order-head">
                        {order.listing_id ? (
                          <Link className="listing-title" href={`/${locale}/market/${encodeURIComponent(order.listing_id)}`}>{order.title}</Link>
                        ) : (
                          <span className="listing-title">{order.title}</span>
                        )}
                        <span className="listing-price">{formatPrice(order.price, order.currency, locale)}</span>
                      </div>
                      <p className="order-state"><strong>{orderStateText(t, order)}</strong></p>
                      {order.note ? <p className="listing-description" dir={textDir(order.note)}>{fill(t.market.orderNote, { note: order.note })}</p> : null}
                      <p className="muted order-when">{fill(t.market.orderedAt, { when: formatMoment(order.created_at, locale) })}</p>
                      {orderActions(order).length ? (
                        <div className="outfit-actions">
                          {orderActions(order).map((action) => (
                            <button key={action} type="button" disabled={busy === order.id}
                              className={action === "accept" || action === "complete" ? "btn btn-primary" : "btn btn-secondary"}
                              onClick={() => {
                                if (action === "complete") {
                                  setDialogError("");
                                  setCompleting(order);
                                } else void act(order, action);
                              }}>
                              {t.market.actions[action]}
                            </button>
                          ))}
                        </div>
                      ) : null}
                      {canRate(order) ? <RatingForm order={order} onSaved={replace} /> : null}
                    </li>
                  ))}
                </ul>
                {orders.length < total ? (
                  <button type="button" className="btn btn-secondary" onClick={() => void load(role, orders.length)}>{t.market.more}</button>
                ) : null}
              </>
            )}
          </>
        )}
      </div>
      <ConfirmDialog
        open={completing !== null}
        title={t.market.completeTitle}
        body={<p>{t.market.completeBody}</p>}
        confirmLabel={t.market.actions.complete}
        cancelLabel={t.common.cancel}
        closeLabel={t.common.closeDialog}
        busy={busy !== null}
        error={dialogError}
        onConfirm={() => { if (completing) void act(completing, "complete", setDialogError); }}
        onCancel={() => { if (busy === null) setCompleting(null); }}
      />
    </Shell>
  );
}

/** The buyer's rating of the seller after a completed order: stars and an optional comment. */
function RatingForm({ order, onSaved }: { order: Order; onSaved: (order: Order) => void }) {
  const { t, api } = useApp();
  const [stars, setStars] = useState(order.rating ? String(order.rating.stars) : "");
  const [comment, setComment] = useState(order.rating?.comment ?? "");
  const [starsError, setStarsError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!stars) {
      setStarsError(t.market.starsNeeded);
      return;
    }
    setStarsError("");
    setError("");
    setNotice("");
    setBusy(true);
    try {
      onSaved(await rateOrder(api, order.id, Number(stars), comment));
      setNotice(t.market.ratingSaved);
    } catch (e) {
      setError(generalError(t, e));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await removeRating(api, order.id);
      onSaved({ ...order, rating: null });
      setStars("");
      setComment("");
      setNotice(t.market.ratingRemoved);
    } catch (e) {
      setError(generalError(t, e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="order-rating" onSubmit={save} noValidate aria-label={t.market.rate}>
      <h2 className="subsection-title">{t.market.rate}</h2>
      {order.rating ? <p className="muted">{fill(t.market.yourRating, { stars: order.rating.stars })}</p> : null}
      <ChoiceChips name={`stars-${order.id}`} legend={t.market.stars} value={stars} onChange={setStars}
        options={[1, 2, 3, 4, 5].map((n) => ({ value: String(n), label: fill(t.market.starsOf, { stars: n }) }))} />
      {starsError ? <FormError message={starsError} /> : null}
      <TextAreaField id={`comment-${order.id}`} label={t.market.comment} hint={t.market.commentHint} optional={t.market.optional}
        rows={2} maxLength={LIMITS.comment} value={comment} dir={textDir(comment)} onChange={(e) => setComment(e.target.value)} />
      <FormError message={error} />
      <FormStatus message={notice} />
      <div className="outfit-actions">
        <button type="submit" className="btn btn-primary" disabled={busy}>{t.market.saveRating}</button>
        {order.rating ? (
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void remove()}>{t.market.removeRating}</button>
        ) : null}
      </div>
    </form>
  );
}
