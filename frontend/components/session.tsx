"use client";
import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useSWRConfig } from "swr";
import { useApi } from "@/lib/api";
import { Failure } from "./ui";

export type Me = { id: string; name: string; email: string; role_id: string; role: string; professional_registration: string | null; permissions: string[]; desktop: boolean };
const Ctx = createContext<Me | null>(null);
export const useMe = () => useContext(Ctx)!;
export const useCan = () => { const me = useMe(); return (p: string) => me.permissions.includes(p); };

/** Mantém a tela atualizada: cada evento do NEXUS revalida os dados visíveis, no máximo uma vez por segundo. */
function Live() {
  const { mutate } = useSWRConfig();
  useEffect(() => {
    let ws: WebSocket | null = null, stop = false, wait = 1000, pend: ReturnType<typeof setTimeout> | null = null, re: ReturnType<typeof setTimeout>;
    const refresh = () => { pend ??= setTimeout(() => { pend = null; mutate((k) => typeof k === "string" && !k.includes("/scene") && !k.startsWith("/auth")); }, 1000); };
    const open = () => {
      const base = process.env.NEXT_PUBLIC_WS_URL || (process.env.NODE_ENV === "production" ? `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}` : `ws://${location.hostname}:8000`);
      ws = new WebSocket(`${base}/api/ws`);
      ws.onopen = () => { if (wait > 1000) refresh(); wait = 1000; };
      ws.onmessage = refresh;
      ws.onclose = (e) => { if (!stop && e.code !== 4401) { re = setTimeout(open, wait); wait = Math.min(wait * 2, 30000); } };
    };
    open();
    return () => { stop = true; clearTimeout(re); if (pend) clearTimeout(pend); ws?.close(); };
  }, [mutate]);
  return null;
}

export function Session({ children }: { children: ReactNode }) {
  const { data, error } = useApi<Me>("/auth/me", { keepPreviousData: false });
  useEffect(() => { if (error?.status === 401) location.href = `/login?next=${encodeURIComponent(location.pathname + location.search)}`; }, [error]);
  if (error && !data && error.status !== 401) return <div className="p-10"><Failure error={error} /></div>;
  if (!data) return <div role="status" aria-label="Carregando" className="min-h-dvh" />;
  return <Ctx.Provider value={data}><Live />{children}</Ctx.Provider>;
}
