"use client";
import Link from "next/link";
import { api, useApi } from "@/lib/api";
import { EXP, time } from "@/lib/format";
import { useCan } from "./session";
import { Empty, Failure, Loading, Status, useAction } from "./ui";

export function ExperienceList({ project }: { project?: any }) {
  const { data, error, mutate } = useApi<any[]>(project ? `/experiences?project_id=${project.id}` : "/experiences"), can = useCan()("tasks.operate"), { run, busy } = useAction();
  return (
    <div>
      <Failure error={error} />
      {project && can && <div className="mb-8 flex flex-wrap items-center gap-x-6 gap-y-3"><button className="btn btn-main" disabled={busy} onClick={() => run(() => api(`/projects/${project.id}/experiences`, { body: {} }).then(() => mutate()), "Nova versão gerada.")}>{busy ? "Gerando" : "Gerar nova versão"}</button><p className="max-w-[56ch] text-sm text-muted">Usa o modelo aprovado mais recente. Se não houver, usa o último enviado e marca o resultado como prévia aproximada.</p></div>}
      {!data ? !error && <Loading /> : data.length ? data.map((e) => (
        <article key={e.id} className="card mb-5 grid gap-x-8 gap-y-5 !p-3 !pr-6 max-md:!pr-3 md:grid-cols-[minmax(0,20rem)_1fr]">
          <Link href={`/experience/${e.id}`} aria-label={`Abrir ${e.project}, versão ${e.version}`} className="block rounded-lg bg-[#f4f2ec] p-4 transition-opacity hover:opacity-90"><img src={`/api/experiences/${e.id}/plans/${e.levels[0]}.svg`} alt="" className="aspect-4/3 w-full object-contain" /></Link>
          <div className="min-w-0 p-3"><h2>{project ? `Versão ${e.version}` : e.project}</h2><p className="mb-4 mt-1 text-muted">{!project && `Versão ${e.version}, `}{time(e.created_at)}</p>
            <div className="mb-5 flex flex-wrap gap-x-6 gap-y-2"><Status of={e.status} map={EXP} /><Status of={e.fidelity} map={{ source_faithful: ["Fiel ao modelo aprovado", "ok"], approximate: ["Prévia aproximada", "warn"] }} /></div>
            <div className="flex flex-wrap gap-3"><Link className="btn btn-main" href={`/experience/${e.id}`}>Abrir experiência</Link>{can && e.status === "ready" && <button className="btn" disabled={busy} onClick={() => run(() => api(`/experiences/${e.id}/publication`, { method: "POST" }), "Pedido de publicação enviado para aprovação.")}>Pedir publicação</button>}</div>
            {e.report && <details className="mt-5"><summary className="text-muted">Relatório de fidelidade: {e.report.checks.filter((c: any) => c.ok).length} de {e.report.checks.length} testes aprovados</summary><ul className="mt-3 text-sm">{e.report.checks.map((c: any) => <li key={c.name} className="flex justify-between gap-6 row !px-0"><span>{c.name}{c.detail && <span className="block text-muted">{c.detail}</span>}</span><span className={c.ok ? "text-ok" : c.critical ? "text-danger" : "text-warn"}>{c.ok ? "Aprovado" : "Reprovado"}</span></li>)}</ul>
              {e.report.missing.length > 0 && <><h3 className="mb-1 mt-5">Dados ausentes na origem</h3><ul className="text-sm">{e.report.missing.map((m: any) => <li key={m.item} className="row !px-0">{m.item}<span className="block text-muted">{m.why}</span></li>)}</ul></>}{e.report.notes.map((n: string) => <p key={n} className="mt-2 text-sm text-muted">{n}</p>)}</details>}</div>
        </article>)) : <Empty>{can ? project ? "Envie o modelo IFC em Arquivos e gere a primeira versão." : "Nenhuma experiência gerada. Abra um projeto com modelo IFC e gere a primeira versão." : "Nenhuma experiência publicada ainda."}</Empty>}
    </div>
  );
}
