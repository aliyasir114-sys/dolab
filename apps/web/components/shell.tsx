"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { marketStatus, type MarketStatus } from "../lib/api/market.ts";
import { useApp } from "./app-context.tsx";
import { GarmentGreys } from "./garment.tsx";
import { Logo } from "./logo.tsx";
import { NavIcon } from "./nav-icon.tsx";

/** The same page in the other language: /ar/x <-> /en/x. */
function otherLanguageHref(pathname: string, locale: string): string {
  const other = locale === "ar" ? "en" : "ar";
  const rest = pathname.split("/").slice(2).join("/");
  return `/${other}${rest ? `/${rest}` : ""}`;
}

// Whether the server has opened the market (phase 4): asked once per page load, and the market
// shows only when it has. Until then the market is not mentioned anywhere.
const CLOSED: MarketStatus = { open: false, reviewer: false };
let marketKnown: MarketStatus | null = null;
let marketAsking: Promise<MarketStatus> | null = null;

/** The person chose their country (phase 4e): the market answer now carries it. */
export function rememberCountry(country: string) {
  if (marketKnown) marketKnown = { ...marketKnown, country };
}

/** Forget the market answer: the next account to sign in may get another one. */
export function forgetMarket() {
  marketKnown = null;
  marketAsking = null;
}

/**
 * The market answer once the server gave it, or null until then (phase 4e: a page that needs the
 * person's country waits for it). A failed request reads as a closed market.
 */
export function useMarketAnswer(enabled = true): MarketStatus | null {
  const { api, session } = useApp();
  const [known, setKnown] = useState<MarketStatus | null>(marketKnown);
  useEffect(() => {
    if (!enabled) return;
    if (marketKnown !== null) {
      setKnown(marketKnown);
      return;
    }
    let live = true;
    // Ask only once signed in, so the first request never meets a 401 while the page restores the
    // session (both share the one refresh).
    marketAsking ??= (session.isSignedIn() ? Promise.resolve(true) : session.restore()).then(
      async (signedIn) => {
        if (!signedIn) {
          marketAsking = null; // not known until someone signs in
          return CLOSED;
        }
        marketKnown = await marketStatus(api);
        return marketKnown;
      },
    ).catch((error: unknown) => {
      marketAsking = null; // asked again on the next page
      throw error;
    });
    marketAsking.then((answer) => live && setKnown(answer), () => live && setKnown(CLOSED));
    return () => {
      live = false;
    };
  }, [api, session, enabled]);
  return known;
}

export function useMarket(enabled = true): MarketStatus {
  return useMarketAnswer(enabled) ?? CLOSED;
}

export function useMarketOpen(enabled = true): boolean {
  return useMarket(enabled).open;
}

export function Shell({ children, signedIn = false }: { children: ReactNode; signedIn?: boolean }) {
  const { t, locale, session } = useApp();
  const market = useMarketOpen(signedIn);
  const pathname = usePathname() ?? `/${locale}`;
  const router = useRouter();
  const wardrobe = `/${locale}/wardrobe`;

  async function signOut() {
    forgetMarket();
    await session.signOut();
    router.replace(`/${locale}/sign-in`);
  }

  return (
    <div className="shell" data-signed-in={signedIn || undefined}>
      <GarmentGreys />
      <header className="app-header surface-dark">
        <Link className="app-brand" href={signedIn ? wardrobe : `/${locale}/sign-in`} aria-label={t.appName}>
          <Logo />
          <span>{t.appName}</span>
        </Link>
        <nav className="app-nav" aria-label={t.nav.main}>
          {signedIn ? (
            // On a phone these sections sit in a bar at the bottom of the screen (app.css).
            <span className="app-sections">
              {([["wardrobe", t.nav.wardrobe], ["stylist", t.nav.stylist], ...(market ? [["market", t.nav.market] as const] : []),
                ["heritage", t.nav.heritage], ["dashboard", t.nav.dashboard], ["profile", t.nav.profile]] as const).map(([page, label]) => {
                const href = `/${locale}/${page}`;
                // The item pages belong to the wardrobe: marked as its section, not as the page.
                const current = pathname === href ? "page" : pathname.startsWith(`${href}/`) ? "true" : undefined;
                return (
                  <Link key={page} href={href} aria-current={current} data-page={page}>
                    <NavIcon page={page} />
                    {label}
                  </Link>
                );
              })}
            </span>
          ) : null}
          <span className="app-tools">
          {signedIn ? (
            // On a phone the bar at the bottom has room for five sections: heritage is one of them,
            // as in design/Heritage.dc.html, and the profile is this icon up here.
            <Link className="tools-profile" href={`/${locale}/profile`} aria-label={t.nav.profile} title={t.nav.profile}
              aria-current={pathname === `/${locale}/profile` ? "page" : undefined}>
              <NavIcon page="profile" />
            </Link>
          ) : null}
          {signedIn ? (
            <button type="button" onClick={signOut}>
              {t.nav.signOut}
            </button>
          ) : null}
          <a
            className="lang-switch"
            href={otherLanguageHref(pathname, locale)}
            hrefLang={locale === "ar" ? "en" : "ar"}
            lang={locale === "ar" ? "en" : "ar"}
            aria-label={t.nav.otherLanguageName}
          >
            {t.nav.otherLanguage}
          </a>
          </span>
        </nav>
      </header>
      <main className="page">
        <div className="page-inner">{children}</div>
      </main>
    </div>
  );
}
