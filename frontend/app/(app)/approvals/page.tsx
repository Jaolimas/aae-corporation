"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { useSWRConfig } from "swr";
import { Dialog, Empty, Failure, Loading, Page, Prose, Status, Tabs, Text, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { DOC, time } from "@/lib/format";

function Doc({ project, id }: { project: string; id: string }) {
  const { data, error } = useApi<any>(`/projects/${project}/documents/${id}`);
  return error ? <Failure error={error} /> : data ? <Prose>{data.content}</Prose> : <Loading />;
}

function Decide({ a, done }: { a: any; done: () => void }) {
  const [text, setText] = useState(""), { run, busy } = useAction(), { mutate } = useSWRConfig();
  const go = (approve: boolean) => run(() => api(`/approvals/${a.id}/decision`, { body: { approve, justification: text } }).then(() => { mutate((k) => typeof k === "string"); done(); }), approve ? "Aprovado." : "Rejeitado. O trabalho voltou para revisão.");
  if (a.blocked_reason) return <p className="note note-warn">{a.blocked_reason}</p>;
  return <div className="space-y-4"><Text label="Justificativa" area value={text} onChange={(e) => setText(e.target.value)} hint="Obrigatória para rejeitar: ela orienta a revisão." />
    <div className="flex flex-wrap gap-3"><button className="btn btn-main" disabled={busy} onClick={() => go(true)}>Aprovar</button><button className="btn btn-danger" disabled={busy || text.trim().length < 5} onClick={() => go(false)}>Rejeitar</button></div></div>;
}

function Approvals() {
  const q = useSearchParams(), router = useRouter(), tab = q.get("tab") ?? "pending", id = q.get("id"), [doc, setDoc] = useState("");
  const { data, error } = useApi<any[]>(`/approvals?status=${tab}`), cur = data?.find((a) => a.id === id);
  const go = (x?: string) => { setDoc(""); router.replace(`/approvals?tab=${tab}${x ? `&id=${x}` : ""}`, { scroll: false }); };
  return (
    <Page title="Aprovações" intro="Nada definitivo sai sem uma pessoa decidir. Cada decisão fica registrada com autor, data e justificativa.">
      <Tabs label="Situação" value={tab} onChange={(t) => router.replace(`/approvals?tab=${t}`)} items={[["pending", "Pendentes"], ["decided", "Decididas"]]} />
      <Failure error={error} />
      {!data ? !error && <Loading /> : data.length ? data.map((a) => <button key={a.id} onClick={() => go(a.id)} className="row-hover grid w-full items-baseline gap-x-8 gap-y-1 row text-left md:grid-cols-[1.6fr_1fr_11rem]"><span><span className="text-lg font-semibold">{a.title}</span><span className="block text-muted">{a.project}</span></span><span className="text-muted">{a.kind_name}</span>{tab === "decided" ? <Status of={a.status} map={DOC} /> : <time className="text-sm text-muted">{time(a.created_at)}</time>}</button>) : <Empty>{tab === "pending" ? "Nenhuma aprovação pendente." : "Nenhuma decisão registrada ainda."}</Empty>}
      <Dialog side open={!!cur} onClose={() => go()} title={cur?.title ?? ""}>{cur && <div className="space-y-7">
        <div className="text-muted"><p>{cur.kind_name}, <Link className="link" href={`/projects/${cur.project_id}`}>{cur.project}</Link></p><p>Pedido por {cur.requested_by_agent ?? cur.requested_by ?? "NEXUS"} em {time(cur.created_at)}</p></div>
        {cur.reason && <p className="whitespace-pre-wrap">{cur.reason}</p>}
        {cur.experience_id && <Link className="btn" href={`/experience/${cur.experience_id}`}>Abrir a experiência</Link>}
        {cur.assets.length > 0 && <div><h3 className="mb-2">Arquivos</h3>{cur.assets.map((f: any) => <p key={f.id} className="row"><a className="link" href={`/api/projects/${cur.project_id}/assets/${f.id}/download`}>{f.name} v{f.version}</a></p>)}</div>}
        {cur.documents.length > 0 && <div><h3 className="mb-2">Documentos</h3>{cur.documents.map((d: any) => <div key={d.id} className="row"><button className="flex w-full justify-between gap-4 text-left" aria-expanded={doc === d.id} onClick={() => setDoc(doc === d.id ? "" : d.id)}><span className="link">{d.title} v{d.version}</span><Status of={d.status} map={DOC} /></button>{doc === d.id && <div className="mt-4"><Doc project={cur.project_id} id={d.id} /></div>}</div>)}</div>}
        {cur.status === "pending" ? <Decide key={cur.id} a={cur} done={() => go()} /> : <div><Status of={cur.status} map={DOC} /><p className="mt-2 text-muted">{cur.decided_by}, {time(cur.decided_at)}</p>{cur.justification && <p className="mt-2">{cur.justification}</p>}</div>}
      </div>}</Dialog>
    </Page>
  );
}
export default () => <Suspense><Approvals /></Suspense>;
