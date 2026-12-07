import type { Metadata } from "next";
import { Logo } from "../components/logo.tsx";
import { StatusPage } from "../components/status-page.tsx";
import { ar, en } from "../lib/i18n/messages.ts";
import "./theme.css";
import "./app.css";

// 404 for an address with no language (e.g. /no-such-page): we cannot tell which language the
// visitor reads, so the page is in both. Next.js returns it with status 404 and noindex.
export const metadata: Metadata = {
  title: `${ar.errors.notFoundCode} · ${ar.appName} · ${en.appName}`,
};

export default function GlobalNotFound() {
  return (
    <html lang="ar" dir="rtl">
      <body>
        <div className="shell">
          <header className="app-header surface-dark">
            <a className="app-brand" href="/ar">
              <Logo />
              <span>{ar.appName}</span>
            </a>
          </header>
          <main className="page">
            <div className="page-inner status-pages">
              <StatusPage lang="ar" code={ar.errors.notFoundCode} title={ar.errors.notFoundTitle} body={ar.errors.notFoundBody}>
                <a className="btn btn-primary" href="/ar/wardrobe">{ar.errors.home}</a>
              </StatusPage>
              <StatusPage lang="en" level={2} title={en.errors.notFoundTitle} body={en.errors.notFoundBody}>
                <a className="btn btn-primary" href="/en/wardrobe">{en.errors.home}</a>
              </StatusPage>
            </div>
          </main>
        </div>
      </body>
    </html>
  );
}
