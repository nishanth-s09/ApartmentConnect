export class ApiError extends Error {
  code: string;
  status: number;
  details: Record<string, unknown>;

  constructor(message: string, code: string, status: number, details: Record<string, unknown> = {}) {
    super(message);
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

let cachedCsrfToken: string | null = null;

export function setCsrfToken(token: string | null) {
  cachedCsrfToken = token;
}

async function ensureCsrfToken(): Promise<string> {
  if (cachedCsrfToken) return cachedCsrfToken;
  const res = await fetch("/api/v1/auth/csrf", { credentials: "include" });
  if (!res.ok) {
    throw new ApiError("Could not initialize security token.", "CSRF_INIT_FAILED", res.status);
  }
  const data = (await res.json()) as { csrf_token: string };
  cachedCsrfToken = data.csrf_token;
  return data.csrf_token;
}

interface RequestOptions extends RequestInit {
  json?: unknown;
  skipCsrf?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");

  if (options.json !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method) && !options.skipCsrf) {
    const token = await ensureCsrfToken();
    headers.set("X-CSRF-Token", token);
  }

  const res = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: "include",
    body: options.json !== undefined ? JSON.stringify(options.json) : options.body,
  });

  let data: unknown = null;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await res.json();
  }

  if (!res.ok) {
    const errObj = (data as { error?: { message?: string; code?: string; details?: Record<string, unknown> } })?.error;
    // If CSRF expired once, refresh and let caller retry cleanly next time
    if (errObj?.code === "CSRF_EXPIRED" || errObj?.code === "CSRF_INVALID") {
      cachedCsrfToken = null;
    }
    throw new ApiError(
      errObj?.message || `Request failed (${res.status})`,
      errObj?.code || "REQUEST_FAILED",
      res.status,
      errObj?.details || {}
    );
  }

  return data as T;
}

export function formatPaiseToINR(paise: number): string {
  const rupees = Math.round(paise) / 100;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(rupees);
}

export function formatIST(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Kolkata",
  }).format(d);
}
