"use client";

import { Logo } from "../components/logo.tsx";
import { StatusPage } from "../components/status-page.tsx";
import { ar, en } from "../lib/i18n/messages.ts";
import "./theme.css";
import "./app.css";

/**
 * The last resort: the layout itself failed, so the language is unknown and nothing of the app
 * is available. Both languages, no error details.
 */
export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="ar" dir="rtl">
      <head>
        <title>{`${ar.errors.serverCode} · ${ar.appName} · ${en.appName}`}</title>
      </head>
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
              <StatusPage lang="ar" code={ar.errors.serverCode} title={ar.errors.serverTitle} body={ar.errors.serverBody}>
                <button className="btn btn-primary" type="button" onClick={reset}>{ar.errors.retry}</button>
                <a className="btn btn-secondary" href="/ar/wardrobe">{ar.errors.home}</a>
              </StatusPage>
              <StatusPage lang="en" level={2} title={en.errors.serverTitle} body={en.errors.serverBody}>
                <button className="btn btn-primary" type="button" onClick={reset}>{en.errors.retry}</button>
                <a className="btn btn-secondary" href="/en/wardrobe">{en.errors.home}</a>
              </StatusPage>
            </div>
          </main>
        </div>
      </body>
    </html>
  );
}
