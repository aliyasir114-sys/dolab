import type { ApiClient } from "./client.ts";

/**
 * The admin panel (phase 4f, PRD X1; services/api/app/routers/admin.py). Only accounts in the
 * server's DOLAB_ADMINS see it; everyone else gets 403. GET /admin answers anyone signed in.
 */
export type AdminOverview = {
  market_open: boolean;
  users: number;
  users_new_7_days: number;
  users_new_30_days: number;
  items: number;
  /** Listings by review status; a status with none is left out. */
  listings: Record<string, number>;
  approved_today: number;
  rejected_today: number;
  open_reports: number;
  /** Orders by status; a status with none is left out. */
  orders: Record<string, number>;
  donations: number;
  donated_items: number;
};

export type AdminUser = {
  id: string;
  email: string;
  created_at: string;
  country: string | null;
  locale: string;
  items: number;
  listings: number;
  open_reports: number;
};

export const USERS_PAGE = 50;

export async function isAdmin(api: ApiClient): Promise<boolean> {
  return (await api.request<{ admin: boolean }>("GET", "/admin")).data.admin;
}

export async function adminOverview(api: ApiClient): Promise<AdminOverview> {
  return (await api.request<AdminOverview>("GET", "/admin/overview")).data;
}

export async function adminUsers(api: ApiClient, q: string, offset: number): Promise<{ users: AdminUser[]; total: number }> {
  const query: Record<string, string | number> = { offset, limit: USERS_PAGE };
  if (q.trim()) query.q = q.trim();
  const answer = await api.request<AdminUser[]>("GET", "/admin/users", { query });
  const total = Number(answer.headers.get("X-Total-Count") ?? answer.data.length);
  return { users: answer.data, total: Number.isFinite(total) ? total : answer.data.length };
}

/** The roles an admin gives from the panel (notice #206). Admins themselves are set on the server. */
export const STAFF_ROLES = ["market_reviewer", "reports_follower", "heritage_reviewer"] as const;
export type StaffRole = (typeof STAFF_ROLES)[number];

export type StaffMember = {
  user_id: string | null;
  email: string;
  role: StaffRole | "admin";
  /** panel: given here, and taken back here; config: set in the server's settings. */
  source: "panel" | "config";
  granted_at: string | null;
  granted_by: string | null;
};

/** 404 when no account has the address; 409 when it has the role already. */
export const NO_ACCOUNT = "no_account";
export const ALREADY_HAS_ROLE = "already_has_role";

export async function staffList(api: ApiClient): Promise<StaffMember[]> {
  return (await api.request<StaffMember[]>("GET", "/admin/staff")).data;
}

export async function addStaff(api: ApiClient, email: string, role: StaffRole): Promise<StaffMember> {
  return (await api.request<StaffMember>("POST", "/admin/staff", { json: { email: email.trim(), role } })).data;
}

export async function removeStaff(api: ApiClient, userId: string, role: StaffRole): Promise<void> {
  await api.request<unknown>("DELETE", `/admin/staff/${encodeURIComponent(userId)}/${encodeURIComponent(role)}`);
}
