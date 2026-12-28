"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { useCan, useMe } from "@/components/session";
import { Bar, Dialog, Empty, Failure, Loading, Page, Select, Status, Tabs, Text, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { PROJECT } from "@/lib/format";

function ClientForm({ c, done }: { c?: any; done: (c: any) => void }) {
  const { run, busy } = useAction();
  return <form className="space-y-4" onSubmit={async (e) => { e.preventDefault(); e.stopPropagation(); const f = Object.fromEntries(new FormData(e.currentTarget)); const r = await run(() => api(c ? `/clients/${c.id}` : "/clients", { method: c ? "PUT" : "POST", body: { ...f, email: f.email || null, phone: f.phone || null } }), "Cliente salvo."); if (r) done(r); }}>
    <Text label="Nome" name="name" defaultValue={c?.name} required minLength={2} /><Text label="E-mail" name="email" type="email" defaultValue={c?.email ?? ""} /><Text label="Telefone" name="phone" defaultValue={c?.phone ?? ""} /><Text label="Observações" name="notes" area defaultValue={c?.notes} />
    <button className="btn btn-main" disabled={busy}>Salvar cliente</button></form>;
}

function NewProject() {
  const { data: clients, mutate } = useApi<any[]>("/clients"), router = useRouter(), { run, busy } = useAction(), [add, setAdd] = useState(false), [cid, setCid] = useState("");
  if (!clients) return <Loading />;
  if (add || !clients.length) return <><p className="mb-5 text-muted">{clients.length ? "Cadastre o cliente e continue o projeto." : "Comece pelo cliente. O projeto vem em seguida."}</p><ClientForm done={async (c) => { await mutate(); setCid(c.id); setAdd(false); }} /></>;
  return <form className="space-y-4" onSubmit={async (e) => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.currentTarget)) as any; const n = (v: string) => (v === "" ? null : Number(v.replace(",", "."))); const p = await run(() => api("/projects", { body: { name: f.name, client_id: f.client_id, address: f.address || null, latitude: n(f.latitude), longitude: n(f.longitude), start_date: f.start_date || null } }), "Projeto criado."); if (p) router.push(`/projects/${p.id}?tab=briefing`); }}>
    <Text label="Nome do projeto" name="name" required minLength={3} />
    <Select label="Cliente" name="client_id" required value={cid} onChange={(e) => setCid(e.target.value)}><option value="">Escolha</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</Select>
    <button type="button" className="link text-sm" onClick={() => setAdd(true)}>Cadastrar outro cliente</button>
    <Text label="Endereço do terreno" name="address" hint="Visível só para perfis autorizados. Nunca é enviado aos agentes." />
    <div className="grid grid-cols-2 gap-4"><Text label="Latitude" name="latitude" inputMode="decimal" pattern="-?\d{1,2}([.,]\d+)?" placeholder="-23.55" /><Text label="Longitude" name="longitude" inputMode="decimal" pattern="-?\d{1,3}([.,]\d+)?" placeholder="-46.63" /></div>
    <p className="text-sm text-muted">As coordenadas alimentam o estudo solar e a luz do passeio virtual.</p>
    <Text label="Início previsto" name="start_date" type="date" /><button className="btn btn-main" disabled={busy}>Criar projeto</button></form>;
}

function Clients() {
  const { data, error, mutate } = useApi<any[]>("/clients"), [edit, setEdit] = useState<any>(null);
  return <><Failure error={error} />{!data ? !error && <Loading /> : <><button className="btn mb-6" onClick={() => setEdit({})}>Novo cliente</button>{data.length ? data.map((c) => <button key={c.id} onClick={() => setEdit(c)} className="row-hover grid w-full gap-x-8 row text-left sm:grid-cols-[1fr_1fr_12rem]"><span className="font-semibold">{c.name}</span><span className="text-muted">{c.email ?? "Sem e-mail"}</span><span className="text-muted">{c.phone ?? "Sem telefone"}</span></button>) : <Empty>Nenhum cliente cadastrado.</Empty>}</>}
    <Dialog open={!!edit} onClose={() => setEdit(null)} title={edit?.id ? "Editar cliente" : "Novo cliente"}><ClientForm c={edit?.id ? edit : undefined} done={() => { setEdit(null); mutate(); }} /></Dialog></>;
}

function Projects() {
  const { data, error } = useApi<any[]>("/projects"), q = useSearchParams(), router = useRouter(), can = useCan(), me = useMe(), tab = q.get("tab") ?? "projects";
  return (
    <Page title="Projetos" intro={me.role_id === "client" ? "Acompanhe as entregas aprovadas e a experiência da sua residência." : undefined} actions={can("projects.manage") && <Link className="btn btn-main" href="/projects?new=1" scroll={false}>Novo projeto</Link>}>
      {can("clients.manage") && <Tabs label="Projetos e clientes" value={tab} onChange={(t) => router.replace(`/projects?tab=${t}`)} items={[["projects", "Projetos"], ["clients", "Clientes"]]} />}
      {tab === "clients" && can("clients.manage") ? <Clients /> : <><Failure error={error} />{!data ? !error && <Loading /> : data.length ? data.map((p) => (
        <Link key={p.id} href={`/projects/${p.id}`} className="row-hover grid items-center gap-x-10 gap-y-2 row md:grid-cols-[1.5fr_1fr_9rem]">
          <span><span className="text-xl font-semibold tracking-tight">{p.name}</span><span className="block text-muted">{p.client}, {p.code}</span></span>
          {me.role_id !== "client" ? <span><span className="mb-2 flex justify-between text-sm text-muted"><span>{p.phase_name}</span><span>{p.total ? `${p.done} de ${p.total}` : "Sem tarefas"}</span></span><Bar value={p.done} max={p.total} label="Progresso" /></span> : <span className="text-muted">{p.phase_name}</span>}<Status of={p.status} map={PROJECT} /></Link>)) : <Empty>{can("projects.manage") ? "Nenhum projeto ainda. Crie o primeiro para preencher o briefing e chamar o NEXUS." : "Você ainda não participa de nenhum projeto. Peça acesso à gestão."}</Empty>}</>}
      <Dialog open={q.get("new") === "1" && can("projects.manage")} onClose={() => router.replace("/projects", { scroll: false })} title="Novo projeto"><NewProject /></Dialog>
    </Page>
  );
}
export default () => <Suspense><Projects /></Suspense>;
