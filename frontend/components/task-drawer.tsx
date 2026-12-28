"use client";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useSWRConfig } from "swr";
import { api, useApi } from "@/lib/api";
import { TASK, time } from "@/lib/format";
import { useCan } from "./session";
import { Dialog, Failure, Loading, Prose, Select, Status, Text, useAction } from "./ui";

const lines = (v: FormDataEntryValue | null) => String(v ?? "").split("\n").map((s) => s.trim()).filter(Boolean);

function Submit({ t, done }: { t: any; done: () => void }) {
  const { run, busy } = useAction();
  return (
    <form className="card space-y-4 " onSubmit={(e) => {
      e.preventDefault();
      const f = new FormData(e.currentTarget);
      const body = { summary: f.get("summary"), deliverable: f.get("deliverable"), assumptions: lines(f.get("assumptions")), open_points: lines(f.get("open")), sources: lines(f.get("sources")), confidence: f.get("confidence"),
        criteria_check: t.acceptance_criteria.map((c: string, i: number) => ({ criterion: c, met: f.get(`c${i}`) === "on", evidence: "Conferido na entrega manual" })) };
      run(() => api(`/tasks/${t.id}/submit`, { body }).then(done), "Entrega registrada.");
    }}>
      <h3>Entregar manualmente</h3>
      <p className="text-sm text-muted">Use quando uma pessoa da equipe fez o trabalho. A entrega fica registrada em seu nome.</p>
      <Text label="Resumo" name="summary" required minLength={5} />
      <Text label="Entregável" name="deliverable" area rows={9} required minLength={40} hint="Aceita Markdown. Ao menos 40 caracteres." />
      <Text label="Premissas" name="assumptions" area rows={2} hint="Uma por linha." />
      <Text label="Pendências" name="open" area rows={2} hint="Uma por linha." />
      <Text label="Fontes" name="sources" area rows={2} hint="Uma por linha." />
      <Select label="Confiança" name="confidence" defaultValue="média"><option>baixa</option><option>média</option><option>alta</option></Select>
      <fieldset><legend className="mb-2 text-sm font-medium">Critérios de aceitação atendidos</legend>{t.acceptance_criteria.map((c: string, i: number) => <label key={c} className="flex gap-3 py-1.5"><input type="checkbox" name={`c${i}`} className="mt-1 size-4 accent-(--color-accent)" />{c}</label>)}</fieldset>
      <button className="btn btn-main" disabled={busy}>Registrar entrega</button>
    </form>
  );
}

function Body({ id }: { id: string }) {
  const { data: t, error, mutate } = useApi<any>(`/tasks/${id}`), { mutate: all } = useSWRConfig(), can = useCan(), { run, busy } = useAction(), [manual, setManual] = useState(false), [cancel, setCancel] = useState(false);
  const done = () => { setManual(false); setCancel(false); mutate(); all((k) => typeof k === "string" && !k.startsWith("/experiences")); };
  if (error) return <Failure error={error} />;
  if (!t) return <Loading />;
  const open = !["completed", "cancelled"].includes(t.status), operate = can("tasks.operate"), ready = t.dependencies.every((d: any) => d.status === "completed");
  return (
    <div className="space-y-7">
      <div className="space-y-1"><p className="flex flex-wrap items-center gap-x-5 gap-y-1"><Status of={t.status} map={TASK} /><span className="text-muted">{t.agent ? <>{t.agent} (<Link className="link" href={`/agents/${t.agent_id}`}>{t.agent_id}</Link>)</> : "Decisão humana"}</span></p>
        <p className="text-muted"><Link className="link" href={`/projects/${t.project_id}`}>{t.project}</Link></p></div>
      {t.status_reason && <p className={`note ${["failed", "rejected"].includes(t.status) ? "note-danger" : ["blocked", "waiting_for_input"].includes(t.status) ? "note-warn" : ""}`}>{t.status_reason}</p>}
      {t.approval_id && <Link className="btn btn-main" href={`/approvals?id=${t.approval_id}`}>Abrir aprovação</Link>}
      {t.status === "waiting_for_input" && operate && <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); const text = new FormData(e.currentTarget).get("text"); run(() => api(`/tasks/${id}/answer`, { body: { text } }).then(done), "Resposta enviada. A tarefa voltou para a fila."); }}>
        <ul className="list-disc space-y-1 pl-5">{t.questions.map((q: string) => <li key={q}>{q}</li>)}</ul><Text label="Sua resposta" name="text" area required minLength={2} /><button className="btn btn-main" disabled={busy}>Responder</button></form>}
      <div className="card"><h3 className="mb-1">Objetivo</h3><p>{t.objective}</p><h3 className="mb-1 mt-4">Entregável</h3><p>{t.deliverable}</p></div>
      {t.dependencies.length > 0 && <div><h3 className="mb-2">Depende de</h3>{t.dependencies.map((d: any) => <p key={d.id} className="flex justify-between gap-4 row"><span>{d.title}</span><Status of={d.status} map={TASK} /></p>)}</div>}
      {t.result && <div className="card"><h3 className="mb-3">Resultado</h3><p className="mb-4 text-muted">{t.result.summary}</p><Prose>{t.result.deliverable}</Prose>
        {t.result.open_points?.length > 0 && <><h3 className="mb-1 mt-5">Pendências</h3><ul className="list-disc pl-5">{t.result.open_points.map((x: string) => <li key={x}>{x}</li>)}</ul></>}</div>}
      {open && operate && <div className="space-y-5"><div className="flex flex-wrap gap-3">
        {["failed", "blocked"].includes(t.status) && <button className="btn" disabled={busy} onClick={() => run(() => api(`/tasks/${id}/retry`, { method: "POST" }).then(done), "A tarefa voltou para a fila.")}>Tentar de novo</button>}
        {t.executor !== "human" && ready && ["queued", "blocked", "failed", "waiting_for_input"].includes(t.status) && <button className="btn" onClick={() => setManual(!manual)} aria-expanded={manual}>Entregar manualmente</button>}
        <button className="btn btn-danger" onClick={() => setCancel(!cancel)} aria-expanded={cancel}>Cancelar tarefa</button></div>
        {cancel && <form className="card space-y-4 " onSubmit={(e) => { e.preventDefault(); const text = new FormData(e.currentTarget).get("text"); run(() => api(`/tasks/${id}/cancel`, { body: { text } }).then(done), "Tarefa cancelada."); }}><p>As tarefas que dependem desta também serão canceladas. Isso não pode ser desfeito.</p><Text label="Motivo" name="text" required minLength={2} /><button className="btn btn-danger" disabled={busy}>Confirmar cancelamento</button></form>}
        {manual && <Submit t={t} done={done} />}</div>}
      {t.executions.length > 0 && <div><h3 className="mb-2">Execuções</h3>{t.executions.map((x: any) => <details key={x.id} className="row"><summary>Tentativa {x.attempt}: {x.model ?? "sem modelo"}, {{ running: "em andamento", succeeded: "concluída", failed: "falhou" }[x.status as string]}</summary>
        <div className="mt-3 space-y-2 text-sm">{x.error && <p className="text-danger">{x.error}</p>}{x.skills_used.length > 0 && <p className="text-muted">Skills: {x.skills_used.join(", ")}</p>}
          {x.steps.map((s: any, i: number) => <p key={i} className="break-words"><span className="text-muted">{i + 1}. </span>{s.type === "tool" ? `Ferramenta ${s.name}: ${s.ok ? "ok" : s.result}` : s.type === "model" ? `Modelo ${s.model}: ${s.input_tokens + s.output_tokens} tokens${s.tools?.length ? `, pediu ${s.tools.join(", ")}` : ""}` : s.message ?? s.questions?.join(" ")}</p>)}</div></details>)}</div>}
      <details className="card"><summary className="font-semibold">Histórico</summary><ol className="mt-3">{t.events.map((e: any, i: number) => <li key={i} className="grid grid-cols-[7.5rem_1fr] gap-3 row !px-0 text-sm"><time className="text-muted">{time(e.created_at)}</time><span>{TASK[e.to_status][0]}, por {e.actor}{e.note && <span className="block text-muted">{e.note}</span>}</span></li>)}</ol></details>
    </div>
  );
}

/** Abre a tarefa indicada em ?task= sobre qualquer tela. */
export function TaskDrawer() {
  const q = useSearchParams(), id = q.get("task"), router = useRouter(), path = usePathname();
  const { data } = useApi<any>(id ? `/tasks/${id}` : null);
  const close = () => { const p = new URLSearchParams(q); p.delete("task"); router.replace(`${path}${p.size ? `?${p}` : ""}`, { scroll: false }); };
  return <Dialog side open={!!id} onClose={close} title={data?.id === id && data ? data.title : "Tarefa"}>{id && <Body id={id} />}</Dialog>;
}

export function TaskRow({ t, project, base }: { t: any; project?: boolean; base?: string }) {
  const q = useSearchParams(), path = usePathname(), p = new URLSearchParams(q);
  p.set("task", t.id);
  return (
    <Link href={`${base ?? path}?${p}`} scroll={false} className="row-hover grid grid-cols-[1fr_auto] items-center gap-x-6 gap-y-1 row sm:grid-cols-[1fr_5rem_12rem]">
      <span className="min-w-0">{t.title}{project && <span className="block text-sm text-muted">{t.project}</span>}</span><span className="hidden text-sm text-muted sm:block">{t.agent_id ?? "Pessoa"}</span><Status of={t.status} map={TASK} />
    </Link>
  );
}
