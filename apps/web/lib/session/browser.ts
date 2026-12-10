import { ApiError, detailFrom, retryAfterFrom } from "../api/errors.ts";
import type { TokenSource } from "../api/client.ts";
import type { AccessToken } from "../api/types.ts";

/**
 * The browser side of the session (plan 4.1). The access token lives in this object's memory
 * only: never in localStorage, sessionStorage, IndexedDB or a readable cookie (P10). The refresh
 * token is an HttpOnly cookie that only the web's /api/session/* routes can read.
 */
export type Session = TokenSource & {
  signIn(email: string, password: string): Promise<void>;
  signOut(): Promise<void>;
  /** Restore the session after a page load, using the refresh cookie. */
  restore(): Promise<boolean>;
  isSignedIn(): boolean;
  /** Change the password; other sessions end and this one gets new tokens (refresh in the cookie). */
  changePassword(currentPassword: string, newPassword: string): Promise<void>;
};

/**
 * The name of the lock that lets one tab at a time refresh the session (notice #142). All of the
 * site's tabs share the refresh cookie, and the server ends the whole sign-in when a used refresh
 * token comes back (#20). Two tabs refreshing at once would send the same token, so the second
 * would sign the user out everywhere. Inside the lock, each tab sends the cookie the tab before
 * it renewed.
 */
export const REFRESH_LOCK = "dolab-session-refresh";

/** The part of the Web Locks API (navigator.locks) the session uses. */
export type Locks = { request(name: string, callback: () => Promise<string | null>): Promise<unknown> };

type Options = {
  fetch?: typeof fetch;
  base?: string;
  /** Default: navigator.locks. null: no lock (browsers without the Web Locks API). */
  locks?: Locks | null;
};

function browserLocks(): Locks | null {
  // Missing in very old browsers and on pages served over plain HTTP from another computer
  // (not a secure context). There the tabs refresh as before, without coordination.
  const locks = (globalThis.navigator as { locks?: unknown } | undefined)?.locks;
  return locks ? (locks as Locks) : null;
}

export function createSession(options: Options = {}): Session {
  const doFetch = options.fetch ?? globalThis.fetch.bind(globalThis);
  const base = options.base ?? "/api/session";
  let token: string | null = null;
  let refreshing: Promise<string | null> | null = null;

  async function post(action: string, json?: unknown, accessToken?: string | null): Promise<Response> {
    const headers: Record<string, string> = json === undefined ? {} : { "Content-Type": "application/json" };
    if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
    try {
      return await doFetch(`${base}/${action}`, {
        method: "POST",
        headers,
        body: json === undefined ? undefined : JSON.stringify(json),
        credentials: "same-origin",
        cache: "no-store",
      });
    } catch {
      throw new ApiError(0, "network");
    }
  }

  async function fail(response: Response): Promise<never> {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      body = null;
    }
    throw new ApiError(response.status, detailFrom(body), retryAfterFrom(response.headers));
  }

  async function exchange(): Promise<string | null> {
    const response = await post("refresh");
    if (!response.ok) {
      token = null;
      return null;
    }
    token = ((await response.json()) as AccessToken).access_token;
    return token;
  }

  async function doRefresh(): Promise<string | null> {
    // One tab at a time across the site (REFRESH_LOCK). The lock is held until this tab has read
    // the response, so its new cookie is in place before the next tab sends one.
    const locks = options.locks === undefined ? browserLocks() : options.locks;
    if (!locks) return exchange();
    return (await locks.request(REFRESH_LOCK, exchange)) as string | null;
  }

  return {
    get: () => token,
    // Several requests can get a 401 at once: they share one refresh, so the refresh token is
    // used once (a reused refresh token would end the whole session family on the server).
    // Other tabs wait for the same lock (doRefresh).
    refresh() {
      refreshing ??= doRefresh().finally(() => {
        refreshing = null;
      });
      return refreshing;
    },
    async signIn(email, password) {
      const response = await post("login", { email, password });
      if (!response.ok) await fail(response);
      token = ((await response.json()) as AccessToken).access_token;
    },
    async signOut() {
      token = null;
      await post("logout").catch(() => undefined);
    },
    async restore() {
      return (await this.refresh()) !== null;
    },
    isSignedIn: () => token !== null,
    async changePassword(currentPassword, newPassword) {
      const body = { current_password: currentPassword, new_password: newPassword };
      let response = await post("password", body, token);
      if (response.status === 401) {
        // The access token may just have expired: refresh once and try again.
        const fresh = await this.refresh();
        if (fresh) response = await post("password", body, fresh);
      }
      if (!response.ok) await fail(response);
      token = ((await response.json()) as AccessToken).access_token;
    },
  };
}
