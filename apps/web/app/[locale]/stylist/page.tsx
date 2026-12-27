"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { Garment } from "../../../components/garment.tsx";
import { PullToRefresh } from "../../../components/gestures.tsx";
import { Shell } from "../../../components/shell.tsx";
import { ChoiceChips, FormError, FormStatus, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { OCCASIONS, dismissOutfit, todaysOutfits, wearOutfit, type Occasion, type Outfit, type Outfits } from "../../../lib/api/stylist.ts";
import { fill } from "../../../lib/i18n/messages.ts";
import { outfitBadge, reasonTexts } from "../../../lib/stylist.ts";

// The stylist (phase 3, part 3b): today's outfits for an occasion, with why, and "I'll wear it
// today" / "Not for me". The rules are on the server (docs/proposals/phase-3-stylist.md).
export default function StylistPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [occasion, setOccasion] = useState<Occasion>("daily");
  const [data, setData] = useState<Outfits | null>(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState("");
  // On a phone the outfits are one row to swipe; the dots say which one is on screen.
  const row = useRef<HTMLOListElement>(null);
  const [onScreen, setOnScreen] = useState(0);
  useEffect(() => {
    const list = row.current;
    if (!list || !data?.outfits.length) return;
    const watch = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) setOnScreen(Number((entry.target as HTMLElement).dataset.index));
      }
    }, { root: list, threshold: 0.6 });
    for (const li of Array.from(list.children)) watch.observe(li);
    return () => watch.disconnect();
  }, [data]);

  function showOutfit(n: number) {
    const li = row.current?.children[n] as HTMLElement | undefined;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    li?.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "nearest", inline: "center" });
  }

  const fail = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else setError(generalError(t, e));
  }, [locale, router, t]);

  const load = useCallback(async (which: Occasion) => {
    setError("");
    try {
      setData(await todaysOutfits(api, which));
    } catch (e) {
      fail(e);
    }
  }, [api, fail]);

  useEffect(() => {
    if (ready) void load(occasion);
  }, [ready, load, occasion]);

  async function act(outfit: Outfit, action: "wear" | "dismiss") {
    setBusy(outfit.id);
    setError("");
    setStatus("");
    try {
      if (action === "wear") await wearOutfit(api, outfit.items.map((i) => i.id));
      else await dismissOutfit(api, outfit.id);
      setStatus(action === "wear" ? t.stylist.worn : t.stylist.dismissed);
      await load(occasion);
    } catch (e) {
      fail(e);
    } finally {
      setBusy("");
    }
  }

  return (
    <Shell signedIn>
      <div className="stylist">
        <div>
          <p className="muted">{t.stylist.caption}</p>
          <h1 className="page-title">{t.stylist.title}</h1>
          <p className="muted">{t.stylist.intro}</p>
        </div>

        <ChoiceChips
          name="occasion"
          legend={t.stylist.occasion}
          options={OCCASIONS.map((o) => ({ value: o, label: t.stylist.occasions[o] }))}
          value={occasion}
          onChange={(v) => {
            setStatus("");
            setOccasion(v as Occasion);
          }}
        />

        <FormStatus message={status} />
        <FormError message={error} />

        {!ready || !data ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load(occasion)}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : (
          <>
            {data.outfits.length === 0 ? <p className="muted">{t.stylist.none}</p> : null}
            <ol ref={row} className="outfit-list" data-scroll-row>
              {data.outfits.map((outfit, n) => (
                <li key={outfit.id} data-index={n}>
                  <article className="card outfit-card" aria-labelledby={`outfit-${outfit.id}`}>
                    <div className="outfit-head">
                      <h2 id={`outfit-${outfit.id}`} className="section-title">{fill(t.stylist.outfit, { n: n + 1 })}</h2>
                      <span className="outfit-badge" data-complete={outfit.complete ? "true" : "false"}>{outfitBadge(t, outfit)}</span>
                    </div>
                    <ul className="outfit-items">
                      {outfit.items.map((item) => (
                        <li key={item.id}>
                          <Link className="outfit-item" href={`/${locale}/wardrobe/${encodeURIComponent(item.id)}`}>
                            <span className="outfit-photo">
                              {item.cover_thumb_url ? (
                                // Signed links from the API, shown as they are (no image optimisation).
                                // eslint-disable-next-line @next/next/no-img-element
                                <img src={api.mediaUrl(item.cover_thumb_url)} alt="" loading="lazy" />
                              ) : (
                                <>
                                  <Garment type={item.category} colour={item.primary_color} />
                                  <span className="visually-hidden">{t.stylist.noPhoto}</span>
                                </>
                              )}
                            </span>
                            <span className="outfit-item-name">{item.name}</span>
                            <span className="muted outfit-item-type">{item.category}</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                    <h3 className="subsection-title">{t.stylist.why}</h3>
                    <ul className="outfit-reasons">
                      {reasonTexts(t, outfit, locale).map((text) => <li key={text}>{text}</li>)}
                    </ul>
                    <div className="outfit-actions">
                      <button type="button" className="btn btn-primary" disabled={busy !== ""} onClick={() => void act(outfit, "wear")}>
                        {t.stylist.wear}
                      </button>
                      <button type="button" className="btn btn-secondary" disabled={busy !== ""} onClick={() => void act(outfit, "dismiss")}>
                        {t.stylist.dismiss}
                      </button>
                    </div>
                  </article>
                </li>
              ))}
            </ol>
            {data.outfits.length > 1 ? (
              <div className="swipe-dots" role="group" aria-label={t.stylist.title}>
                {data.outfits.map((outfit, n) => (
                  <button key={outfit.id} type="button" className="swipe-dot" aria-current={n === onScreen || undefined}
                    aria-label={fill(t.gestures.outfitOf, { n: n + 1, total: data.outfits.length })} onClick={() => showOutfit(n)} />
                ))}
              </div>
            ) : null}
            {data.left_out > 0 ? <p className="unworn-note">{fill(t.stylist.leftOut, { count: data.left_out })}</p> : null}
          </>
        )}
      </div>
      <PullToRefresh onRefresh={() => load(occasion)} />
    </Shell>
  );
}
