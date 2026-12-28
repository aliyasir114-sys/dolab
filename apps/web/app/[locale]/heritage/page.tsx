"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useApp } from "../../../components/app-context.tsx";
import { Shell } from "../../../components/shell.tsx";
import { Field, FormError, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { ApiError } from "../../../lib/api/errors.ts";
import { heritageIndex, type HeritageSummary } from "../../../lib/api/heritage.ts";
import { findCountries, heritageRows } from "../../../lib/heritage.ts";
import { textDir } from "../../../lib/i18n/direction.ts";
import { fill } from "../../../lib/i18n/messages.ts";

// World Heritage (PRD 4.6, H1; phase 6, notice #210; design/Heritage.dc.html): the countries in
// alphabetical order in the page's language, with no regions and none put first, found by name.
export default function HeritagePage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [countries, setCountries] = useState<HeritageSummary[] | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      setCountries((await heritageIndex(api)).countries);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const rows = useMemo(() => (countries ? heritageRows(countries, locale) : []), [countries, locale]);
  const shown = useMemo(() => findCountries(rows, query), [rows, query]);

  return (
    <Shell signedIn>
      <div className="heritage">
        <div>
          <h1 className="page-title">{t.heritage.title}</h1>
          <p className="muted">{t.heritage.intro}</p>
        </div>
        <div role="search">
          <Field id="heritage-search" label={t.heritage.search} type="search" maxLength={60} value={query}
            dir={textDir(query)} onChange={(e) => setQuery(e.target.value)} />
        </div>
        <FormError message={error} />
        {countries === null ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : (
          <>
            {shown.length === 0 ? <p className="muted">{t.heritage.none}</p> : (
              <ul className="heritage-list">
                {shown.map((row) => (
                  <li key={row.country}>
                    <Link className="heritage-row" href={`/${locale}/heritage/${row.country}`}>
                      <span className="heritage-country">{row.name}</span>
                      <span className="muted heritage-dresses">{row.dresses}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <p className="muted" aria-live="polite">
              {fill(t.heritage.shown, { shown: shown.length, total: rows.length })}. {t.heritage.more}
            </p>
          </>
        )}
      </div>
    </Shell>
  );
}
