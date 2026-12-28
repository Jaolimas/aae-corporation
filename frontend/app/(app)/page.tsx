"use client";
import Link from "next/link";
import { Suspense } from "react";
import { CompanyPlan, type Dept } from "@/components/company-plan";
import { useCan, useMe } from "@/components/session";
import { TaskDrawer, TaskRow } from "@/components/task-drawer";
import { Bar, Empty, Failure, Loading, Page, Section, Status, useAction } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import { date, DOC, plural, usd } from "@/lib/format";

export default function Home() {
  const { data: d, error, mutate } = useApi<any>("/dashboard", { refreshInterval: 60000 }), { data: c } = useApi<{ departments: Dept[] }>("/company"), me = useMe(), can = useCan(), { run } = useAction();
  const wait = d ? d.approvals_total : 0, stuck = d ? ["blocked", "waiting_for_input", "failed"].reduce((n, s) => n + (d.tasks[s] ?? 0), 0) : 0;
  const line = !d ? "" : !d.projects_total ? "Cadastre um cliente e abra o primeiro projeto para a equipe começar." : [wait && `${plural(wait, "aprovação espera", "aprovações esperam")} por você`, stuck && `${plural(stuck, "tarefa está parada", "tarefas estão paradas")}`].filter(Boolean).join(" e ") + (wait || stuck ? "." : "Nada pendente para você agora.");
  return (
    <Page title={`Bom trabalho, ${me.name.split(" ")[0]}`} intro={line} actions={can("projects.manage") && <Link className="btn btn-main" href="/projects?new=1">Novo projeto</Link>}>
      <Failure error={error} />
      {d && !d.ai_ready && <p className="mb-8 note note-warn">Nenhum provedor de IA está configurado. Os workflows andam, mas cada tarefa de agente fica bloqueada até você {can("settings.manage") ? <Link className="link" href="/settings?tab=ai">configurar um provedor</Link> : "ter um provedor configurado"} ou entregar o trabalho manualmente.</p>}
      {d && !d.worker && <p className="mb-8 note note-danger">O worker não responde há mais de 90 segundos. As tarefas não vão andar até ele voltar.</p>}
      {c ? <CompanyPlan depts={c.departments} active={d?.running.length} /> : <Loading lines={6} />}
      {!d ? <div className="mt-10"><Loading /></div> : (
        <div className="mt-10 grid gap-x-8 gap-y-10 lg:grid-cols-[1.6fr_1fr]">
          <div className="min-w-0 space-y-10">
            <Section title="Projetos em andamento" aside={<Link href="/projects" className="link">Ver todos</Link>}>
              {d.projects.length ? d.projects.map((p: any) => (
                <Link key={p.id} href={`/projects/${p.id}`} className="row-hover block row">
                  <div className="flex flex-wrap justify-between gap-x-6"><span className="font-semibold">{p.name}</span><span className="text-muted">{p.phase_name}</span></div>
                  <div className="mb-3 flex justify-between text-sm text-muted"><span>{p.client}</span><span>{p.total ? `${p.done} de ${p.total} etapas` : "Sem tarefas"}{p.attention > 0 && <span className="text-warn">, {p.attention} com pendência</span>}</span></div>
                  <Bar value={p.done} max={p.total} label={`Progresso de ${p.name}`} />
                </Link>)) : <Empty>Nenhum projeto ativo.</Empty>}
            </Section>
            {d.running.length > 0 && <Section title="Em execução">{d.running.map((t: any) => <TaskRow key={t.id} t={t} project />)}</Section>}
            <Section title="Entregas recentes">
              {d.deliveries.length ? d.deliveries.map((x: any) => <Link key={x.id} href={`/projects/${x.project_id}?tab=documents&doc=${x.id}`} className="row-hover grid grid-cols-[1fr_auto] gap-6 row"><span>{x.title} <span className="text-muted">v{x.version}</span><span className="block text-sm text-muted">{x.project}</span></span><Status of={x.status} map={DOC} /></Link>) : <Empty>As entregas dos agentes e da equipe aparecem aqui.</Empty>}
            </Section>
          </div>
          <div className="space-y-10">
            <Section title="Esperam por você" aside={<Link href="/approvals" className="link">Abrir aprovações</Link>}>
              {d.approvals.length ? d.approvals.map((a: any) => <Link key={a.id} href={`/approvals?id=${a.id}`} className="row-hover block row">{a.title}<span className="block text-sm text-muted">{a.kind_name}{a.project && `, ${a.project}`}</span></Link>) : <Empty>Nenhuma aprovação pendente.</Empty>}
            </Section>
            <Section title="Alertas">
              {d.alerts.length ? d.alerts.map((n: any) => <div key={n.id} className="flex items-start justify-between gap-4 row"><span className="flex gap-3"><i aria-hidden className={`mt-2 size-2 shrink-0 rounded-full ${{ error: "bg-danger", warning: "bg-warn", info: "bg-accent" }[n.level as string]}`} />{n.link ? <Link className="link" href={n.link}>{n.title}</Link> : n.title}</span>
                <button className="btn btn-sm" onClick={() => run(() => api(`/notifications/${n.id}/resolve`, { method: "POST" }).then(() => mutate()))}>Resolver</button></div>) : <Empty>Sem alertas abertos.</Empty>}
            </Section>
            <Section title="Próximas datas">{d.deadlines.length ? d.deadlines.map((x: any, i: number) => <Link key={i} href={`/projects/${x.project_id}?tab=schedule`} className="row-hover flex justify-between gap-4 row"><span>{x.name}<span className="block text-sm text-muted">{x.project}{x.critical && ", caminho crítico"}</span></span><time className="shrink-0">{date(x.date)}</time></Link>) : <Empty>Defina a data de início e o cronograma de um projeto para ver os prazos.</Empty>}</Section>
            {d.usage && <Section title="IA nos últimos 30 dias"><p className="text-3xl font-semibold tracking-tight">{usd(d.usage.total_cost_usd)}</p><p className="mb-3 text-muted">{plural(d.usage.calls, "chamada", "chamadas")}. Limite mensal de {usd(d.usage.limit)}.</p><Bar value={d.usage.total_cost_usd} max={d.usage.limit} label="Uso do limite mensal de IA" /></Section>}
          </div>
        </div>)}
      <Suspense><TaskDrawer /></Suspense>
    </Page>
  );
}
