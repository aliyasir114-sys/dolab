"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { AdminNav } from "../../../../components/admin-nav.tsx";
import { useApp } from "../../../../components/app-context.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { Field, FormError, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { USERS_PAGE, adminUsers, type AdminUser } from "../../../../lib/api/admin.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { countryName } from "../../../../lib/countries.ts";
import { formatMoment } from "../../../../lib/format.ts";
import { fill } from "../../../../lib/i18n/messages.ts";

// The admin panel's list of accounts (phase 4f, PRD X1): how much each holds, never what.
export default function AdminUsersPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<{ users: AdminUser[]; total: number } | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      setPage(await adminUsers(api, search, offset));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
      else if (e instanceof ApiError && e.status === 403) setForbidden(true);
      else setError(generalError(t, e));
    }
  }, [api, locale, router, t, search, offset]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  function find(event: FormEvent) {
    event.preventDefault();
    setOffset(0);
    setSearch(typed);
  }

  return (
    <Shell signedIn>
      <div className="dashboard admin">
        <div>
          <h1 className="page-title">{t.admin.users}</h1>
          <p className="muted">{t.admin.usersIntro}</p>
        </div>
        {forbidden ? (
          <p className="muted">{t.admin.adminOnly}</p>
        ) : (
          <>
            <AdminNav />
            <form className="admin-search" role="search" onSubmit={find}>
              <Field id="admin-search" label={t.admin.search} type="search" dir="ltr" maxLength={254} value={typed}
                onChange={(e) => setTyped(e.target.value)} />
              <div className="form-actions">
                <button type="submit" className="btn btn-secondary">{t.admin.searchButton}</button>
              </div>
            </form>
            <FormError message={error} />
            {page === null ? (
              error ? (
                <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
              ) : (
                <p className="muted">{t.common.loading}</p>
              )
            ) : page.users.length === 0 ? (
              <p className="muted">{t.admin.noUsers}</p>
            ) : (
              <>
                <p className="muted" aria-live="polite">
                  {fill(t.admin.shown, { from: offset + 1, to: offset + page.users.length, total: page.total })}
                </p>
                <ul className="admin-users">
                  {page.users.map((user) => (
                    <li key={user.id} className="card admin-user">
                      <p className="admin-user-email" dir="ltr">{user.email}</p>
                      <dl className="admin-count-list">
                        <div><dt>{t.admin.joined}</dt><dd>{formatMoment(user.created_at, locale)}</dd></div>
                        <div><dt>{t.admin.country}</dt><dd>{user.country ? countryName(user.country, locale) : t.common.notSet}</dd></div>
                        <div><dt>{t.admin.language}</dt><dd>{t.admin.languages[user.locale] ?? user.locale}</dd></div>
                        <div><dt>{t.admin.itemsCount}</dt><dd>{user.items}</dd></div>
                        <div><dt>{t.admin.listingsCount}</dt><dd>{user.listings}</dd></div>
                        <div><dt>{t.admin.reportsCount}</dt><dd>{user.open_reports}</dd></div>
                      </dl>
                    </li>
                  ))}
                </ul>
                <div className="form-actions">
                  <button type="button" className="btn btn-secondary" disabled={offset === 0}
                    onClick={() => setOffset(Math.max(0, offset - USERS_PAGE))}>{t.admin.previous}</button>
                  <button type="button" className="btn btn-secondary" disabled={offset + page.users.length >= page.total}
                    onClick={() => setOffset(offset + USERS_PAGE)}>{t.admin.next}</button>
                </div>
              </>
            )}
          </>
        )}
      </div>
    </Shell>
  );
}
