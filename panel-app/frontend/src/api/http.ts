/**
 * Mərkəzi HTTP qatı: tipli xətalar, request-id, timeout, credentials.
 * Bütün API çağırışları buradan keçir.
 */

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId?: string;

  constructor(status: number, code: string, message: string, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }

  get isAuth(): boolean {
    return this.status === 401;
  }

  get isRateLimited(): boolean {
    return this.status === 429;
  }
}

import { STATIC_MODE, staticRequest } from "@/api/static";

export type RequestOptions = RequestInit & { timeoutMs?: number };

const DEFAULT_TIMEOUT_MS = 20_000;

function newRequestId(): string {
  const cryptoObj = globalThis.crypto as Crypto | undefined;
  if (cryptoObj?.randomUUID) return cryptoObj.randomUUID().slice(0, 16);
  return Math.random().toString(16).slice(2, 18);
}

async function parseError(response: Response): Promise<ApiError> {
  let code = `http_${response.status}`;
  let message = response.statusText || `HTTP ${response.status}`;
  let requestId: string | undefined;
  try {
    const body = (await response.json()) as {
      detail?: unknown;
      error?: { code?: string; message?: string; request_id?: string };
    };
    if (body?.error?.message) message = body.error.message;
    else if (typeof body?.detail === "string") message = body.detail;
    if (body?.error?.code) code = body.error.code;
    requestId = body?.error?.request_id;
  } catch {
    // cavab JSON deyil
  }
  return new ApiError(
    response.status,
    code,
    message,
    requestId ?? response.headers.get("X-Request-ID") ?? undefined,
  );
}

export async function requestText(path: string, init: RequestOptions = {}): Promise<string> {
  if (STATIC_MODE && path.startsWith("/api/")) {
    throw new ApiError(404, "static_unavailable", "Statik rejimdə mətn cavabı yoxdur");
  }
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...rest } = init;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const headers = new Headers(rest.headers);
  headers.set("Accept", "text/calendar, text/plain");
  headers.set("X-Request-ID", newRequestId());
  try {
    const response = await fetch(path, {
      ...rest,
      headers,
      credentials: "same-origin",
      signal: controller.signal,
    });
    if (!response.ok) throw await parseError(response);
    return await response.text();
  } finally {
    clearTimeout(timer);
  }
}

export async function request<T>(path: string, init: RequestOptions = {}): Promise<T> {
  if (STATIC_MODE && path.startsWith("/api/")) {
    return staticRequest<T>(path, init);
  }
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...rest } = init;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const headers = new Headers(rest.headers);
  headers.set("Accept", "application/json");
  if (rest.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  headers.set("X-Request-ID", newRequestId());

  try {
    const response = await fetch(path, {
      ...rest,
      headers,
      credentials: "same-origin",
      signal: controller.signal,
    });
    if (!response.ok) throw await parseError(response);
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}
