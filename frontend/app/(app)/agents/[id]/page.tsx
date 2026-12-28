"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense } from "react";
import { useCan } from "@/components/session";
import { TaskDrawer, TaskRow } from "@/components/task-drawer";
import { Empty, Failure, Loading, Page, Prose, Section, Status, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { LIVE, plural, time, usd } from "@/lib/format";

const PERM: Record<string, string> = { read_project_files: "Ler arquivos do projeto", create_project_assets: "Criar documentos no projeto", record_project_memory: "Registrar na memória do projeto", modify_architectural_source: "Alterar o modelo de origem", read_operational_data: "Ler dados operacionais",
  read_audit: "Ler auditoria", build_experience: "Gerar experiências", publish_experience: "Publicar experiências", external_sharing: "Compartilhar para fora", approve: "Aprovar", financial_commitment: "Assumir compromissos financeiros", destructive_actions: "Executar ações destrutivas" };
const TIER: Record<string, string> = { light: "leve", standard: "padrão", advanced: "avançado" };
const body = (s: string) => s.replace(/^# .*\n/, "").replace(/^## /gm, "### ");

export default function Agent() {
  const { id } = useParams<{ id: string }>(), { data: a, error, mutate } = useApi<any>(`/agents/${id}`), can = useCan(), { run, busy } = useAction();
  if (error) return <Page title="Agente"><Failure error={error} /></Page>;
  if (!a) return <Page title={id}><Loading lines={8} /></Page>;
  const on = a.status === "active";
  return (
    <Page title={a.title} intro={a.mission} actions={can("agents.manage") && <button className="btn" disabled={busy} onClick={() => run(() => api(`/agents/${id}`, { method: "PATCH", body: { status: on ? "paused" : "active" } }).then(() => mutate()), on ? "Agente pausado. As tarefas dele ficam na fila." : "Agente reativado.")}>{on ? "Pausar agente" : "Reativar agente"}</button>}>
      <dl className="card mb-10 grid grid-cols-2 gap-x-8 gap-y-5 md:grid-cols-5">
        {[["Código", a.id], ["Área", <Link key="a" className="link" href={`/agents?area=${a.department}`}>{a.department_name}</Link>], ["Situação", <Status key="s" of={a.live} map={LIVE} />], ["Nível de modelo", TIER[a.tier]], ["Uso de IA", a.usage ? `${plural(a.usage.calls, "chamada", "chamadas")}, ${usd(a.usage.cost_usd)}` : "Restrito"]].map(([k, v]) => <div key={k as string}><dt className="text-sm text-muted">{k}</dt><dd>{v}</dd></div>)}
      </dl>
      <div className="grid gap-x-8 gap-y-10 lg:grid-cols-[1.5fr_1fr]">
        <div className="min-w-0 space-y-12">
          <Section title="Tarefas">{a.tasks.length ? a.tasks.map((t: any) => <TaskRow key={t.id} t={{ ...t, agent_id: a.id }} project />) : <Empty>Este agente ainda não recebeu tarefas nos seus projetos.</Empty>}</Section>
          {([["Responsabilidades", "responsibilities"], ["Entradas", "inputs"], ["Entregas", "outputs"], ["Critérios de qualidade", "quality-criteria"]] as const).map(([t, k]) => <Section key={k} title={t}><Prose>{body(a.docs[k])}</Prose></Section>)}
          <details className="card"><summary className="text-lg font-semibold">Instruções do agente</summary><div className="mt-4"><Prose>{body(a.docs["system-prompt"])}</Prose></div></details>
        </div>
        <div className="space-y-12">
          <Section title="Skills"><ul>{a.skills.map((s: any) => <li key={s.id} className="row"><Link className="link" href={`/skills?id=${s.id}`}>{s.title}</Link>{s.shared && <span className="text-sm text-muted"> (compartilhada)</span>}</li>)}</ul></Section>
          <Section title="Permissões"><ul>{Object.entries(PERM).map(([k, label]) => <li key={k} className="flex justify-between gap-4 row"><span className={a.permissions[k] ? "" : "text-muted"}>{label}</span><span className={a.permissions[k] ? "text-accent" : "text-muted"}>{a.permissions[k] ? "Sim" : "Não"}</span></li>)}</ul><p className="mt-3 text-sm text-muted">Escreve em: {a.permissions.write_folders.join(", ")}.</p></Section>
          <Section title="Ferramentas"><ul>{a.tools.map((t: any) => <li key={t.id} className="row">{t.id}<span className="block text-sm text-muted">{t.description}</span></li>)}</ul></Section>
          <Section title="Trabalha com"><ul className="flex flex-wrap gap-x-5 gap-y-2">{a.collaborators.map((c: any) => <li key={c.id}><Link className="link" href={`/agents/${c.id}`}>{c.title}</Link></li>)}</ul></Section>
          {a.executions.length > 0 && <Section title="Últimas execuções">{a.executions.map((x: any) => <p key={x.id} className="row text-sm">{x.task}<span className="block text-muted">{time(x.started_at)}, {x.model ?? "sem modelo"}, {x.status === "succeeded" ? "concluída" : x.status === "running" ? "em andamento" : "falhou"}</span></p>)}</Section>}
        </div>
      </div>
      <Suspense><TaskDrawer /></Suspense>
    </Page>
  );
}
