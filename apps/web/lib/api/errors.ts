/** An error answer from the DOLAB API, or a network failure (status 0). */
export class ApiError extends Error {
  readonly status: number;
  readonly detail: string;
  /** Seconds to wait before trying again, from a Retry-After header (429). */
  readonly retryAfter: number | null;
  /** A machine-readable reason, when the server sends {"detail": {"code": ...}} (e.g. a 409). */
  readonly code: string | null;

  constructor(status: number, detail: string, retryAfter: number | null = null, code: string | null = null) {
    super(`${status}: ${detail || code || ""}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.retryAfter = retryAfter;
    this.code = code;
  }
}

/** The code of {"detail": {"code": "...", ...}}, or null for any other body. */
export function codeFrom(body: unknown): string | null {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (detail && typeof detail === "object" && !Array.isArray(detail) && "code" in detail) {
      const code = (detail as { code: unknown }).code;
      return typeof code === "string" ? code : null;
    }
  }
  return null;
}

/** FastAPI sends {"detail": "text"} or, for validation errors, {"detail": [{"msg": ...}, ...]}. */
export function detailFrom(body: unknown): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d) => (d && typeof d === "object" && "msg" in d ? String((d as { msg: unknown }).msg) : ""))
        .filter(Boolean)
        .join("; ");
    }
  }
  return "";
}

export function retryAfterFrom(headers: Headers): number | null {
  const value = headers.get("Retry-After");
  if (value === null) return null;
  const seconds = Number(value);
  return Number.isFinite(seconds) && seconds >= 0 ? seconds : null;
}
