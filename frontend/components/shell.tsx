"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, useApi } from "@/lib/api";
import { Glass } from "./glass";
import { Icon, type IconName } from "./icon";
import { useCan, useMe } from "./session";
import { Dialog, Failure, Text, useAction } from "./ui";

export const Mark = () => <span className="text-lg font-semibold tracking-tight">AAE <span className="font-normal text-muted">Corporation</span></span>;

function Search({ open, close }: { open: boolean; close: () => void }) {
  const [q, setQ] = useState(""), router = useRouter();
  const { data, error } = useApi<{ type: string; title: string; detail: string; link: string }[]>(open && q.trim().length > 1 ? `/search?q=${encodeURIComponent(q)}` : null);
  return (
    <Dialog open={open} onClose={close} title="Buscar">
      <Text label="Projeto, agente ou skill" autoFocus value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="mt-5" role="list">{q.trim().length > 1 && data?.map((x) => <div role="listitem" key={x.link} className="row row-hover !p-0"><button className="flex w-full justify-between gap-4 px-4 py-3.5 text-left" onClick={() => { close(); router.push(x.link); }}><span>{x.title}</span><span className="shrink-0 text-sm text-muted">{x.type}</span></button></div>)}
        {q.trim().length > 1 && <Failure error={error} />}
        {q.trim().length > 1 && !error && data?.length === 0 && <p className="row text-muted">Nada encontrado para “{q}”.</p>}</div>
    </Dialog>
  );
}

function Account({ open, close }: { open: boolean; close: () => void }) {
  const me = useMe(), { run, busy } = useAction();
  return (
    <Dialog open={open} onClose={close} title={me.name}>
      <p className="text-muted">{me.role}, {me.email}</p>
      {me.professional_registration && <p className="text-muted">Registro {me.professional_registration}</p>}
      {me.desktop ? <p className="card mt-6">A entrada usa a sua conta do Claude Code. Para trocar de conta, saia daqui e entre com a outra no Claude Code.</p> : <form className="card mt-6 space-y-4" onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget); run(() => api("/auth/password", { body: { current: f.get("current"), new: f.get("new") } }).then(close), "Senha trocada."); }}>
        <h3>Trocar senha</h3>
        <Text label="Senha atual" name="current" type="password" required autoComplete="current-password" />
        <Text label="Nova senha" name="new" type="password" required minLength={12} autoComplete="new-password" hint="Ao menos 12 caracteres." />
        <button className="btn btn-main" disabled={busy}>Trocar senha</button>
      </form>}
      <button type="button" className="btn btn-danger mt-5 w-full" onClick={() => run(() => api("/auth/logout", { method: "POST" }).then(() => { location.href = "/login"; }))}>Sair</button>
    </Dialog>
  );
}

type Item = [string, string, IconName];
export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname(), can = useCan(), me = useMe(), [menu, setMenu] = useState(false), [search, setSearch] = useState(false), [account, setAccount] = useState(false);
  const client = me.role_id === "client", { data: pend } = useApi<{ blocked_reason: string | null }[]>("/approvals");
  const mine = pend?.filter((a) => !a.blocked_reason).length ?? 0;
  const main: Item[] = [...(client ? [] : [["/", "Início", "home"] as Item]), ["/projects", "Projetos", "folder"], ["/visualization", "Visualização", "cube"], ["/approvals", "Aprovações", "check"]];
  const more: Item[] = client ? [] : [["/agents", "Agentes", "people"], ["/skills", "Skills", "spark"], ...(can("operations.view") ? [["/operations", "Operações", "chart"] as Item] : []), ...(can("settings.manage") || can("users.manage") ? [["/settings", "Configurações", "gear"] as Item] : [])];
  useEffect(() => setMenu(false), [path]);
  useEffect(() => { const k = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key === "k" && !client) { e.preventDefault(); setSearch(true); } }; addEventListener("keydown", k); return () => removeEventListener("keydown", k); }, [client]);
  const on = (h: string) => (h === "/" ? path === "/" : path.startsWith(h));
  const Badge = ({ h }: { h: string }) => h === "/approvals" && mine > 0 ? <span aria-label={`${mine} pendentes`} className="ml-auto grid h-5 min-w-5 place-items-center rounded-full bg-[#d70015] px-1.5 text-xs font-semibold text-white">{mine}</span> : null;
  const row = ([h, n, i]: Item) => <Link key={h} href={h} aria-current={on(h) ? "page" : undefined} className={`flex min-h-11 items-center gap-3 rounded-lg px-3 text-[15px] font-medium transition-colors ${on(h) ? "bg-fill text-white" : "hover:bg-(--quiet)"}`}><Icon name={i} />{n}<Badge h={h} /></Link>;
  const tab = "flex min-w-0 flex-col items-center justify-center gap-0.5 rounded-full py-1.5 text-[11px] font-medium";
  return (
    <>
      <a href="#conteudo" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-ink focus:px-5 focus:py-3 focus:text-[1rem]">Ir para o conteúdo</a>
      <div aria-hidden className="ambient" />
      <Glass as="nav" aria-label="Principal" className="!fixed bottom-4 left-4 top-4 z-30 hidden w-60 flex-col rounded-2xl p-3 lg:flex">
        <Link href={client ? "/projects" : "/"} className="px-3 pb-5 pt-3"><Mark /></Link>
        {!client && <button className="mb-4 flex min-h-11 items-center gap-3 rounded-full bg-(--quiet) px-3.5 text-[15px] text-ink" onClick={() => setSearch(true)} aria-keyshortcuts="Control+K"><Icon name="search" size={19} />Buscar</button>}
        <div className="space-y-0.5">{main.map(row)}</div>
        {more.length > 0 && <div className="mt-5 space-y-0.5 border-t border-line pt-5">{more.map(row)}</div>}
        <button className="mt-auto flex min-h-12 items-center gap-3 rounded-lg px-3 text-left hover:bg-(--quiet)" onClick={() => setAccount(true)}><span aria-hidden className="grid size-8 place-items-center rounded-full bg-raised text-sm font-semibold">{me.name[0].toUpperCase()}</span><span className="min-w-0 leading-tight"><span className="block truncate text-[15px] font-medium">{me.name}</span><span className="block truncate text-xs text-muted">{me.role}</span></span></button>
      </Glass>
      <div className="lg:pl-64">{children}</div>
      <Glass as="nav" aria-label="Atalhos" className="!fixed inset-x-3 bottom-[max(.75rem,env(safe-area-inset-bottom))] z-30 mx-auto grid max-w-md rounded-full p-1.5 lg:hidden" style={{ gridTemplateColumns: `repeat(${main.length + 1},minmax(0,1fr))` }}>
        {main.map(([h, n, i]) => <Link key={h} href={h} aria-current={on(h) ? "page" : undefined} className={`${tab} relative ${on(h) ? "bg-(--quiet) text-accent" : ""}`}><Icon name={i} /><span className="max-w-full truncate px-0.5">{n}</span>{h === "/approvals" && mine > 0 && <i aria-hidden className="absolute right-[26%] top-1 size-2.5 rounded-full bg-[#d70015]" />}</Link>)}
        <button className={tab} aria-expanded={menu} onClick={() => setMenu(true)}><Icon name="more" />Menu</button>
      </Glass>
      <Dialog open={menu} onClose={() => setMenu(false)} title="Menu"><nav aria-label="Principal" className="space-y-0.5">{[...main, ...more].map(row)}</nav>
        <div className="mt-6 grid gap-3">{!client && <button className="btn" onClick={() => { setMenu(false); setSearch(true); }}>Buscar</button>}<button className="btn" onClick={() => { setMenu(false); setAccount(true); }}>Sua conta</button></div></Dialog>
      <Search open={search} close={() => setSearch(false)} /><Account open={account} close={() => setAccount(false)} />
    </>
  );
}
