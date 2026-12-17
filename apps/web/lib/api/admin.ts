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
