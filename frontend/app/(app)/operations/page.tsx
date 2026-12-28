"use client";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { CostChart } from "@/components/cost-chart";
import { useCan } from "@/components/session";
import { TaskDrawer, TaskRow } from "@/components/task-drawer";
import { Empty, Failure, Loading, Page, Section, Select, Tabs } from "@/components/ui";
import { useApi } from "@/lib/api";
import { actionText, num, TASK, time, usd } from "@/lib/format";

function Tasks() {
  const [s, setS] = useState(""), { data, error } = useApi<any[]>(`/tasks?limit=300${s ? `&status=${s}` : ""}`);
  return <><div className="mb-6 max-w-xs"><Select label="Situação" value={s} onChange={(e) => setS(e.target.value)}><option value="">Todas</option><option value="blocked,failed,waiting_for_input,waiting_for_approval">Paradas</option>{Object.entries(TASK).map(([k, [l]]) => <option key={k} value={k}>{l}</option>)}</Select></div><Failure error={error} />{!data ? !error && <Loading /> : data.length ? data.map((t) => <TaskRow key={t.id} t={t} project />) : <Empty>Nenhuma tarefa nesta situação.</Empty>}</>;
}

function Health() {
  const { data: d, error } = useApi<any>("/operations", { refreshInterval: 30000 });
  if (error) return <Failure error={error} />;
  if (!d) return <Loading lines={8} />;
  const h = d.health, Row = ({ k, ok, v }: { k: string; ok: boolean; v: string }) => <div className="flex justify-between gap-6 row"><span className="flex items-center gap-3"><i aria-hidden className={`size-2 rounded-full ${ok ? "bg-accent" : "bg-danger"}`} />{k}</span><span className="text-right text-muted">{v}</span></div>;
  const Table = ({ rows, name }: { rows: any[]; name: string }) => rows.length ? <div className="card overflow-x-auto"><table className="w-full min-w-[34rem] text-left tabular-nums"><thead className="text-sm text-muted"><tr>{[name, "Chamadas", "Tokens", "Latência média", "Falhas", "Custo"].map((x, i) => <th key={x} className={`py-2 font-normal ${i ? "text-right" : ""}`}>{x}</th>)}</tr></thead><tbody>{rows.map((r) => <tr key={r.key} className="border-t border-line"><td className="py-2.5">{r.key ?? "Sistema"}</td><td className="text-right">{r.calls}</td><td className="text-right">{(r.input_tokens + r.output_tokens).toLocaleString("pt-BR")}</td><td className="text-right">{num(r.avg_latency_ms / 1000, 1)} s</td><td className={`text-right ${r.failures ? "text-danger" : ""}`}>{r.failures}</td><td className="text-right">{usd(r.cost_usd)}</td></tr>)}</tbody></table></div> : <Empty>Nenhuma chamada de IA nos últimos 30 dias.</Empty>;
  return <div className="grid gap-10 lg:grid-cols-2"><Section title="Serviços"><Row k="Banco de dados" ok={h.database.ok} v={`${num(h.database.latency_ms, 1)} ms, ${num(h.database.size_mb, 0)} MB`} /><Row k="Worker" ok={h.worker.ok} v={h.worker.ok ? "Respondendo" : "Sem resposta há mais de 90 s"} /><Row k="Fila" ok={h.queue.oldest_minutes < 30} v={h.queue.queued ? `${h.queue.queued} tarefas na fila` : "Vazia"} /><Row k="Armazenamento" ok={(h.storage.disk_used_percent ?? 0) < 90} v={h.storage.backend === "s3" ? "S3" : `Disco local, ${h.storage.disk_used_percent}% usado`} /><Row k="Tempo real" ok v={h.events.backend === "redis" ? "Redis" : "PostgreSQL"} /><Row k="Backup" ok={!!h.backup.last} v={h.backup.last ? `Último em ${time(h.backup.last)}` : "Nenhum backup"} />
    <p className="mt-4 text-muted">{d.executions.by_status.succeeded ?? 0} execuções concluídas e {d.executions.by_status.failed ?? 0} com falha{d.executions.avg_seconds !== null && `, em ${num(d.executions.avg_seconds, 1)} s na média`}.</p></Section>
    <Section title="Custo diário de IA"><CostChart rows={d.daily} /></Section><div className="space-y-10 lg:col-span-2"><Section title="Por modelo"><Table rows={d.usage.by_model} name="Modelo" /></Section><Section title="Por agente"><Table rows={d.usage.by_agent} name="Agente" /></Section></div></div>;
}

function Audit() {
  const [pages, setPages] = useState<(number | null)[]>([null]);
  return <><p className="mb-6 text-muted">Registro permanente: o banco recusa alterações e exclusões.</p>{pages.map((b, i) => <AuditPage key={b ?? 0} before={b} next={i === pages.length - 1 ? (id) => setPages([...pages, id]) : undefined} />)}</>;
}
function AuditPage({ before, next }: { before: number | null; next?: (id: number) => void }) {
  const { data, error } = useApi<any[]>(`/audit${before ? `?before=${before}` : ""}`);
  if (error) return <Failure error={error} />;
  if (!data) return <Loading />;
  return <>{data.map((x) => <div key={x.id} className="grid gap-x-6 row sm:grid-cols-[9rem_1fr_1fr]"><time className="text-sm text-muted">{time(x.created_at)}</time><span>{x.actor_type === "system" ? "" : (x.detail.user_name ?? x.actor) + " "}{actionText(x.action)}</span><span className="break-words text-sm text-muted">{x.detail.title ?? x.detail.name ?? x.detail.kind ?? (/^[0-9a-f-]{36}$/.test(x.target) ? "" : x.target)}</span></div>)}{next && data.length === 100 && <button className="btn mt-5" onClick={() => next(data.at(-1).id)}>Carregar mais</button>}</>;
}

function Operations() {
  const q = useSearchParams(), router = useRouter(), can = useCan(), tab = q.get("tab") ?? "tasks";
  return <Page title="Operações" intro="Fila de trabalho, saúde do sistema e consumo de IA."><Tabs label="Operações" value={tab} onChange={(t) => router.replace(`/operations?tab=${t}`)} items={[["tasks", "Tarefas"], ["health", "Sistema e custos"], ...(can("audit.view") ? [["audit", "Auditoria"] as [string, string]] : [])]} />{tab === "health" ? <Health /> : tab === "audit" ? <Audit /> : <Tasks />}<TaskDrawer /></Page>;
}
export default () => <Suspense><Operations /></Suspense>;
