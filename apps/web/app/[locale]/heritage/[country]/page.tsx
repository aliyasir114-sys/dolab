"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { FormError, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { heritageCountry, type HeritageCountry } from "../../../../lib/api/heritage.ts";
import { heritageCountryName } from "../../../../lib/heritage.ts";

// One country's traditional dress (PRD 4.6, H2): name, origin, occasions and how it is worn, with
// the published sources each entry was written from.
export default function HeritageCountryPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const params = useParams<{ country: string }>();
  const code = (params?.country ?? "").toUpperCase();
  const [entry, setEntry] = useState<HeritageCountry | null>(null);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      setEntry(await heritageCountry(api, code));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 404) setMissing(true);
      else setError(generalError(t, e));
    }
  }, [api, code, locale, router, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const back = <Link className="back-link" href={`/${locale}/heritage`}>{t.heritage.back}</Link>;
  return (
    <Shell signedIn>
      <div className="heritage">
        {back}
        <h1 className="page-title">{heritageCountryName(code, locale)}</h1>
        <FormError message={error} />
        {missing ? (
          <p className="muted">{t.heritage.notFound}</p>
        ) : entry === null ? (
          error ? (
            <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
          ) : (
            <p className="muted">{t.common.loading}</p>
          )
        ) : (
          entry.dresses.map((dress) => (
            <article key={dress.key} className="card heritage-dress" aria-labelledby={`dress-${dress.key}`}>
              <h2 id={`dress-${dress.key}`}>{dress.name[locale]}</h2>
              <dl>
                <div><dt>{t.heritage.origin}</dt><dd>{dress.origin[locale]}</dd></div>
                <div><dt>{t.heritage.occasions}</dt><dd>{dress.occasions[locale]}</dd></div>
                <div><dt>{t.heritage.howToWear}</dt><dd>{dress.how_to_wear[locale]}</dd></div>
              </dl>
              <h3>{t.heritage.sources}</h3>
              <ul className="heritage-sources">
                {dress.sources.map((source) => (
                  <li key={source.url}>
                    <a href={source.url} target="_blank" rel="noopener noreferrer" dir="auto">{source.title}</a>
                  </li>
                ))}
              </ul>
            </article>
          ))
        )}
      </div>
    </Shell>
  );
}
