import type { ApiClient } from "./client.ts";
import type { Dashboard, Locale, Profile, ProfileFields, User } from "./types.ts";

export async function updateAccount(
  api: ApiClient,
  patch: { locale?: Locale; timezone?: string; unworn_days?: number; country?: string },
): Promise<User> {
  return (await api.request<User>("PATCH", "/me", { json: patch })).data;
}

export async function getProfile(api: ApiClient): Promise<Profile> {
  return (await api.request<Profile>("GET", "/me/profile")).data;
}

/**
 * Saving replaces every field: send the whole profile, with null for what is left out, and the
 * version it was based on. Throws ApiError 409 with code "profile_version_conflict" if the profile
 * changed meanwhile (another tab, a deletion): read it again before saving.
 */
export async function saveProfile(api: ApiClient, profile: ProfileFields, baseVersion: string): Promise<Profile> {
  return (await api.request<Profile>("PUT", "/me/profile", { json: { ...profile, base_version: baseVersion } })).data;
}

export const PROFILE_VERSION_CONFLICT = "profile_version_conflict";
export const PROFILE_DELETION_PENDING = "profile_deletion_pending";

export async function getDashboard(api: ApiClient): Promise<Dashboard> {
  return (await api.request<Dashboard>("GET", "/me/dashboard")).data;
}
