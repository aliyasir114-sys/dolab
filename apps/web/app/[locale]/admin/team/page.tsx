"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { AdminNav } from "../../../../components/admin-nav.tsx";
import { useApp } from "../../../../components/app-context.tsx";
import { ConfirmDialog } from "../../../../components/dialog.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { Field, FormError, FormStatus, SelectField, generalError } from "../../../../components/ui.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import {
  ALREADY_HAS_ROLE, NO_ACCOUNT, STAFF_ROLES, addStaff, removeStaff, staffList, type StaffMember, type StaffRole,
} from "../../../../lib/api/admin.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { formatMoment } from "../../../../lib/format.ts";
import { fill } from "../../../../lib/i18n/messages.ts";

// The DOLAB team (notice #206): an admin gives an account a role by its email address and takes it
// back. Roles from the server's settings show too, and change only there.
export default function AdminTeamPage() {
  const { t, locale, api } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const [team, setTeam] = useState<StaffMember[] | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<StaffRole>("market_reviewer");
  const [emailError, setEmailError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState<StaffMember | null>(null);
  const [dialogError, setDialogError] = useState("");

  const fail = useCallback((e: unknown, where: (m: string) => void = setError) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/${locale}/sign-in`);
    else if (e instanceof ApiError && e.status === 403) setForbidden(true);
    else where(generalError(t, e));
  }, [locale, router, t]);

  const load = useCallback(async () => {
    setError("");
    try {
      setTeam(await staffList(api));
    } catch (e) {
      fail(e);
    }
  }, [api, fail]);

  useEffect(() => {
    if (ready) void load();
  }, [ready, load]);

  async function add(event: FormEvent) {
    event.preventDefault();
    setNotice("");
    setEmailError("");
    if (!email.trim()) return setEmailError(t.common.required);
    setBusy(true);
    try {
      await addStaff(api, email, role);
      setEmail("");
      await load();
      setNotice(t.admin.teamAdded);
    } catch (e) {
      if (e instanceof ApiError && e.code === NO_ACCOUNT) setEmailError(t.admin.teamNoAccount);
      else if (e instanceof ApiError && e.code === ALREADY_HAS_ROLE) setEmailError(t.admin.teamAlready);
      else fail(e);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!removing?.user_id || removing.role === "admin" || busy) return;
    setBusy(true);
    setDialogError("");
    try {
      await removeStaff(api, removing.user_id, removing.role);
      setRemoving(null);
      await load();
      setNotice(t.admin.teamRemoved);
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        setRemoving(null);
        await load();
      } else fail(e, setDialogError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Shell signedIn>
      <div className="dashboard admin">
        <div>
          <h1 className="page-title">{t.admin.team}</h1>
          <p className="muted admin-team-intro">{t.admin.teamIntro}</p>
        </div>
        {forbidden ? (
          <p className="muted">{t.admin.adminOnly}</p>
        ) : (
          <>
            <AdminNav />
            <FormStatus message={notice} />
            <FormError message={error} />
            <form className="card admin-team-form" method="post" onSubmit={(e) => void add(e)} noValidate>
              <h2 className="section-title">{t.admin.teamAdd}</h2>
              <Field id="team-email" label={t.admin.teamEmail} type="email" dir="ltr" autoComplete="off" maxLength={254}
                value={email} onChange={(e) => { setEmail(e.target.value); setEmailError(""); }} error={emailError} required />
              <SelectField id="team-role" label={t.admin.teamRole} hint={t.admin.roleHints[role]} value={role}
                onChange={(e) => setRole(e.target.value as StaffRole)}>
                {STAFF_ROLES.map((r) => <option key={r} value={r}>{t.admin.roles[r]}</option>)}
              </SelectField>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" aria-busy={busy}>{t.admin.teamAddButton}</button>
              </div>
            </form>
            {team === null ? (
              error ? (
                <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.common.retry}</button>
              ) : (
                <p className="muted">{t.common.loading}</p>
              )
            ) : team.length === 0 ? (
              <p className="muted">{t.admin.teamEmpty}</p>
            ) : (
              <ul className="admin-users">
                {team.map((member) => (
                  <li key={`${member.email}-${member.role}-${member.source}`} className="card admin-user">
                    <p className="admin-user-email" dir="ltr">{member.email}</p>
                    <p className="admin-team-role">
                      <strong>{t.admin.roles[member.role]}</strong>
                      {member.source === "config" ? (
                        <span className="muted">{t.admin.teamFromServer}</span>
                      ) : (
                        <>
                          {/* The admin's address is Latin text: kept apart so the line reads in order. */}
                          {member.granted_by ? (
                            <span className="muted">{t.admin.teamGivenBy} <bdi dir="ltr">{member.granted_by}</bdi></span>
                          ) : null}
                          {member.granted_at ? (
                            <time className="muted" dateTime={member.granted_at}>{formatMoment(member.granted_at, locale)}</time>
                          ) : null}
                        </>
                      )}
                    </p>
                    {member.source === "panel" && member.user_id ? (
                      <button type="button" className="btn btn-secondary btn-small"
                        onClick={() => { setNotice(""); setDialogError(""); setRemoving(member); }}>
                        {t.admin.teamRemove}
                      </button>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </div>
      <ConfirmDialog
        open={removing !== null}
        title={t.admin.teamRemoveTitle}
        body={<p>{removing ? fill(t.admin.teamRemoveBody, { email: removing.email, role: t.admin.roles[removing.role] }) : ""}</p>}
        confirmLabel={t.admin.teamRemove}
        cancelLabel={t.common.cancel}
        closeLabel={t.common.closeDialog}
        busy={busy}
        error={dialogError}
        onConfirm={() => void remove()}
        onCancel={() => { if (!busy) setRemoving(null); }}
      />
    </Shell>
  );
}
