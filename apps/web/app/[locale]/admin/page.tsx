"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AdminNav } from "../../../components/admin-nav.tsx";
import { useApp } from "../../../components/app-context.tsx";
import { Shell } from "../../../components/shell.tsx";
import { FormError, generalError } from "../../../components/ui.tsx";
import { useRequireSession } from "../../../components/use-require-session.ts";
import { adminOverview, type AdminOverview } from "../../../lib/api/admin.ts";
import { ApiError } from "../../../lib/api/errors.ts";

// The admin panel's overview (phase 4f, PRD X1; design/Admin.dc.html): numbers only.
export default function AdminPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [data, setData] = useState<AdminOverview | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      setData(await adminOverview(api));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 403) setForbidden(true);
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  const steps = t.market.steps as Record<string, string>;
  const orderStates = t.market.orderStates as Record<string, string>;

  return (
    <Shell signedIn>
      <div className="dashboard admin">
        <div>
          <h1 className="page-title">{t.admin.title}</h1>
          <p className="muted">{t.admin.intro}</p>
        </div>
        {forbidden ? (
          <p className="muted">{t.admin.adminOnly}</p>
        ) : !data ? (
          <>
            <FormError message={error} />
            {error ? (
              <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
            ) : (
              <p className="muted">{t.common.loading}</p>
            )}
          </>
        ) : (
          <>
            <AdminNav />
            <section aria-labelledby="admin-users" className="dashboard-section">
              <h2 id="admin-users" className="section-title">{t.admin.users}</h2>
              <Stats rows={[[t.admin.usersTotal, data.users], [t.admin.usersNew7, data.users_new_7_days],
                [t.admin.usersNew30, data.users_new_30_days], [t.admin.items, data.items]]} />
            </section>

            <section aria-labelledby="admin-market" className="dashboard-section">
              <h2 id="admin-market" className="section-title">{t.admin.market}</h2>
              {data.market_open ? null : <p className="muted">{t.admin.marketClosed}</p>}
              <Stats rows={[[t.admin.waiting, data.listings.auto_checked ?? 0], [t.admin.approvedToday, data.approved_today],
                [t.admin.rejectedToday, data.rejected_today], [t.admin.openReports, data.open_reports]]} />
              <Counts title={t.admin.listings} counts={data.listings} labels={steps} none={t.admin.none} />
              <Counts title={t.admin.orders} counts={data.orders} labels={orderStates} none={t.admin.none} />
            </section>

            <section aria-labelledby="admin-donations" className="dashboard-section">
              <h2 id="admin-donations" className="section-title">{t.admin.donations}</h2>
              <Stats rows={[[t.admin.donationsCount, data.donations], [t.admin.donatedItems, data.donated_items]]} />
            </section>

            <section aria-labelledby="admin-stores" className="dashboard-section">
              <h2 id="admin-stores" className="section-title">{t.admin.stores}</h2>
              <p className="muted">{t.admin.storesLater}</p>
            </section>
          </>
        )}
      </div>
    </Shell>
  );
}

function Stats({ rows }: { rows: Array<[string, number]> }) {
  return (
    <ul className="stat-grid">
      {rows.map(([label, value]) => (
        <li key={label} className="card stat-card">
          <span className="stat-label">{label}</span>
          <span className="stat-value">{value}</span>
        </li>
      ))}
    </ul>
  );
}

function Counts({ title, counts, labels, none }: { title: string; counts: Record<string, number>; labels: Record<string, string>; none: string }) {
  const entries = Object.entries(counts).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  return (
    <div className="admin-counts">
      <h3 className="admin-counts-title">{title}</h3>
      {entries.length ? (
        <dl className="admin-count-list">
          {entries.map(([key, n]) => (
            <div key={key}>
              <dt>{labels[key] ?? key}</dt>
              <dd>{n}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="muted">{none}</p>
      )}
    </div>
  );
}
