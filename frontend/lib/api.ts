"use client";
import useSWR, { type SWRConfiguration } from "swr";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const r = await fetch(`/api${path}`, {
    method: opts.method ?? (opts.body !== undefined || opts.form ? "POST" : "GET"),
    headers: { "x-aae": "1", ...(opts.body !== undefined ? { "content-type": "application/json" } : {}) },
    body: opts.form ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
  }).catch(() => { throw new ApiError(0, "O AAE Corporation está fechado ou sem conexão. Abra o programa de novo pelo ícone."); });
  if (r.status === 204) return undefined as T;
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    if (r.status === 401 && !path.startsWith("/auth/") && location.pathname !== "/login") location.href = `/login?next=${encodeURIComponent(location.pathname + location.search)}`;
    throw new ApiError(r.status, data?.detail ?? "O servidor não respondeu. Tente de novo em instantes.");
  }
  return data;
}

export const useApi = <T = any>(path: string | null, opts?: SWRConfiguration) => useSWR<T, ApiError>(path, (p: string) => api<T>(p), { revalidateOnFocus: true, shouldRetryOnError: false, keepPreviousData: true, ...opts });
