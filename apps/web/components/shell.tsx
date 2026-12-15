"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { marketOpen } from "../lib/api/market.ts";
import { useApp } from "./app-context.tsx";
import { Logo } from "./logo.tsx";

/** The same page in the other language: /ar/x <-> /en/x. */
function otherLanguageHref(pathname: string, locale: string): string {
  const other = locale === "ar" ? "en" : "ar";
  const rest = pathname.split("/").slice(2).join("/");
  return `/${other}${rest ? `/${rest}` : ""}`;
}

// Whether the server has opened the market (phase 4): asked once per page load, and the market
// shows only when it has. Until then the market is not mentioned anywhere.
let marketKnown: boolean | null = null;
let marketAsking: Promise<boolean> | null = null;

export function useMarketOpen(enabled = true): boolean {
  const { api } = useApp();
  const [open, setOpen] = useState(marketKnown === true);
  useEffect(() => {
    if (!enabled) return;
    if (marketKnown !== null) {
      setOpen(marketKnown);
      return;
    }
    let live = true;
    marketAsking ??= marketOpen(api).then(
      (answer) => {
        marketKnown = answer;
        return answer;
      },
      (error: unknown) => {
        marketAsking = null; // asked again on the next page
        throw error;
      },
    );
    marketAsking.then((answer) => live && setOpen(answer), () => undefined);
    return () => {
      live = false;
    };
  }, [api, enabled]);
  return open;
}

export function Shell({ children, signedIn = false }: { children: ReactNode; signedIn?: boolean }) {
  const { t, locale, session } = useApp();
  const market = useMarketOpen(signedIn);
  const pathname = usePathname() ?? `/${locale}`;
  const router = useRouter();
  const wardrobe = `/${locale}/wardrobe`;

  async function signOut() {
    await session.signOut();
    router.replace(`/${locale}/sign-in`);
  }

  return (
    <div className="shell">
      <header className="app-header surface-dark">
        <Link className="app-brand" href={signedIn ? wardrobe : `/${locale}/sign-in`}>
          <Logo />
          <span>{t.appName}</span>
        </Link>
        <nav className="app-nav" aria-label={t.nav.main}>
          {signedIn
            ? ([["wardrobe", t.nav.wardrobe], ["stylist", t.nav.stylist], ...(market ? [["market", t.nav.market] as const] : []),
                ["dashboard", t.nav.dashboard], ["profile", t.nav.profile]] as const).map(([page, label]) => {
                const href = `/${locale}/${page}`;
                // The item pages belong to the wardrobe: marked as its section, not as the page.
                const current = pathname === href ? "page" : pathname.startsWith(`${href}/`) ? "true" : undefined;
                return (
                  <Link key={page} href={href} aria-current={current}>
                    {label}
                  </Link>
                );
              })
            : null}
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
        </nav>
      </header>
      <main className="page">
        <div className="page-inner">{children}</div>
      </main>
    </div>
  );
}
