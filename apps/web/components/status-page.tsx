import type { ReactNode } from "react";

type Props = {
  /** "404" or "500"; left out when the page shows it once already (the bilingual pages). */
  code?: string;
  title: string;
  body: string;
  /** Set on the bilingual pages, where each language is its own section. */
  lang?: "ar" | "en";
  /** The bilingual pages give the second language an h2, so the page has one h1. */
  level?: 1 | 2;
  children: ReactNode;
};

/**
 * The body of the error pages (404, 500). Only what the visitor can act on: no error message,
 * no stack, no code identifiers (notice #121).
 */
export function StatusPage({ code, title, body, lang, level = 1, children }: Props) {
  const Heading = level === 1 ? "h1" : "h2";
  return (
    <section className="status-page" lang={lang} dir={lang ? (lang === "ar" ? "rtl" : "ltr") : undefined}>
      {code ? <p className="status-code" dir="ltr">{code}</p> : null}
      <Heading className="page-title">{title}</Heading>
      <p className="status-body">{body}</p>
      <div className="status-actions">{children}</div>
    </section>
  );
}
