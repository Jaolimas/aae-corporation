"use client";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useRef, useState } from "react";
import { type Line, useSharedEditor } from "@/components/edit-conflict";
import { useCan, useMe } from "@/components/session";
import { TaskDrawer, TaskRow } from "@/components/task-drawer";
import { Dialog, Empty, Failure, Loading, Page, Prose, Section, Select, Status, Tabs, Text, useAction } from "@/components/ui";
import { ExperienceList } from "@/components/experience-list";
import { api, useApi } from "@/lib/api";
import { actionText, brl, bytes, date, DOC, num, PROJECT, time } from "@/lib/format";

type P = { p: any; reload: () => void };

// --- Visão geral ---------------------------------------------------------------
function Overview({ p }: P) {
  const { data: tasks, error, mutate } = useApi<any[]>(`/tasks?project_id=${p.id}`), { data: flows } = useApi<any[]>("/workflows"), can = useCan(), { run, busy } = useAction(), [text, setText] = useState("");
  const groups = p.executions.map((e: any) => ({ e, w: flows?.find((w) => w.id === e.workflow_id), ts: tasks?.filter((t) => t.workflow_execution_id === e.id).sort((a, b) => a.sequence - b.sequence) ?? [] }));
  const loose = tasks?.filter((t) => !t.workflow_execution_id) ?? [], running = new Set(p.executions.filter((e: any) => e.status === "running").map((e: any) => e.workflow_id)), did = new Set(p.executions.filter((e: any) => e.status === "completed").map((e: any) => e.workflow_id));
  return (
    <div className="grid gap-x-8 gap-y-10 lg:grid-cols-[1.6fr_1fr]">
      <div className="min-w-0 space-y-10">
        {can("tasks.operate") && <form onSubmit={async (e) => { e.preventDefault(); const r = await run(() => api(`/projects/${p.id}/requests`, { body: { text } }), "Pedido enviado. A tarefa está em Pedidos."); if (r) { setText(""); mutate(); } }}>
          <Text label="Peça ao NEXUS" area rows={3} required minLength={10} value={text} onChange={(e) => setText(e.target.value)} placeholder="Estudar a insolação do terreno e sugerir a posição da sala" hint="O NEXUS escolhe o agente responsável e cria a tarefa." />
          <button className="btn btn-main mt-3" disabled={busy || p.status !== "active"}>Enviar pedido</button></form>}
        <Failure error={error} />{!tasks ? !error && <Loading /> : <>
          {loose.length > 0 && <Section title="Pedidos">{loose.map((t) => <TaskRow key={t.id} t={t} />)}</Section>}
          {groups.map(({ e, w, ts }: any) => <Section key={e.id} title={w?.name ?? e.workflow_id} aside={<span className="text-sm text-muted">{e.status === "running" ? `${ts.filter((t: any) => t.status === "completed").length} de ${ts.length} etapas` : `${e.status === "completed" ? "Concluído" : "Encerrado"} em ${date(e.finished_at)}`}</span>}>{ts.map((t: any) => <TaskRow key={t.id} t={t} />)}</Section>)}
          {!loose.length && !groups.length && <Empty>Nenhum trabalho iniciado. Preencha o briefing e comece pelo workflow de novo cliente.</Empty>}</>}
      </div>
      <div className="space-y-10">
        <Section title="Workflows">{flows?.map((w) => <div key={w.id} className="flex items-start justify-between gap-4 row"><div><p>{w.name}</p><p className="text-sm text-muted">{w.steps.length} etapas{did.has(w.id) && ", já concluído"}</p></div>
          {running.has(w.id) ? <span className="pt-1 text-sm text-accent">Em andamento</span> : can("tasks.operate") && <button className="btn btn-sm" disabled={busy || p.status !== "active"} onClick={() => run(() => api(`/projects/${p.id}/workflows/${w.id}`, { method: "POST" }).then(() => { mutate(); }), "Workflow iniciado.")}>Iniciar</button>}</div>)}</Section>
        <Team p={p} />
      </div>
    </div>
  );
}

function Team({ p }: { p: any }) {
  const can = useCan(), manage = can("projects.manage"), { data: users } = useApi<any[]>(manage ? "/users" : null), { mutate } = useApi(`/projects/${p.id}`), { run, busy } = useAction(), [uid, setUid] = useState("");
  const out = users?.filter((u) => u.active && !p.members.some((m: any) => m.id === u.id));
  return <Section title="Equipe e cliente">{p.members.map((m: any) => <div key={m.id} className="flex items-center justify-between gap-4 row"><span>{m.name}<span className="block text-sm text-muted">{m.role}</span></span>{manage && <button className="btn btn-sm" disabled={busy} onClick={() => run(() => api(`/projects/${p.id}/members/${m.id}`, { method: "DELETE" }).then(() => mutate()), "Pessoa retirada do projeto.")}>Retirar</button>}</div>)}
    {manage && !!out?.length && <div className="mt-4 flex items-end gap-3"><div className="grow"><Select label="Incluir pessoa" value={uid} onChange={(e) => setUid(e.target.value)}><option value="">Escolha</option>{out.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.role})</option>)}</Select></div><button className="btn" disabled={!uid || busy} onClick={() => run(() => api(`/projects/${p.id}/members`, { body: { user_id: uid } }).then(() => { setUid(""); mutate(); }), "Pessoa incluída.")}>Incluir</button></div>}</Section>;
}

// --- Briefing --------------------------------------------------------------------
const BRIEF: [string, string, string][] = [["residents", "Moradores", "Quem vai morar, idades, animais, necessidades de acessibilidade"], ["program", "Programa de necessidades", "Ambientes desejados e quantidades"], ["routine", "Rotina", "Como a família usa a casa durante a semana e ao receber"], ["style", "Preferências estéticas", "Materiais, cores e atmosferas de que gosta ou não"],
  ["land", "Terreno", "Dimensões, topografia e condicionantes confirmados"], ["budget", "Investimento previsto", "Faixa e prioridades"], ["deadline", "Prazo desejado", ""], ["restrictions", "Restrições", "Condomínio, legislação conhecida, itens a evitar"], ["references", "Referências", "Projetos, imagens e links de que o cliente gosta"]];
const SIG: [string, string][] = [["floor", "Piso"], ["wall", "Parede"], ["wood", "Madeira"], ["stone", "Pedra"], ["metal", "Metal"], ["fabric", "Tecido"]];

const FLOOR: Record<string, string> = { wood: "Madeira", marble: "Mármore", stone: "Pedra" };
const FIELD: Line = { id: (r) => r.k, name: (r) => r.label, text: (r) => r.text, long: true };
const answers = ({ briefing: b }: any) => [...BRIEF.map(([k, label]) => ({ k, label, text: b[k] })), { k: "signature", label: "Paleta de assinatura", text: b.signature && [...SIG.map(([k, l]) => `${l} ${b.signature[k]}`), `material do piso ${FLOOR[b.signature.floor_kind]}`, b.signature.description].filter(Boolean).join(", ") }].filter((r) => r.text);
const briefBody = (form: HTMLFormElement) => {
  const f = Object.fromEntries(new FormData(form)) as any, body: any = Object.fromEntries(BRIEF.map(([k]) => [k, f[k]]));
  if ("floor_kind" in f) body.signature = { ...Object.fromEntries(SIG.map(([k]) => [k, f[`s_${k}`]])), floor_kind: f.floor_kind, description: f.s_description };
  return body;
};

function Briefing({ p, reload }: P) {
  const can = useCan()("projects.manage"), form = useRef<HTMLFormElement>(null);
  const { error, shown, busy, edit, open, save, warning } = useSharedEditor<any>(`/projects/${p.id}/briefing`, answers, FIELD, { it: "O briefing", done: "Briefing salvo.", after: reload });
  if (error) return <Failure error={error} />;
  if (!shown) return <Loading />;
  if (!can) return <dl className="max-w-3xl">{BRIEF.map(([k, l]) => <div key={k} className="row"><dt className="text-sm text-muted">{l}</dt><dd className="whitespace-pre-wrap">{shown.briefing[k] || "Não informado"}</dd></div>)}</dl>;
  // Quem ainda não digitou nada acompanha a versão salva; a edição começa na primeira mudança
  return <div className="max-w-3xl space-y-6">{warning(() => briefBody(form.current!))}<BriefingForm key={shown.revision} ref={form} b={shown.briefing} busy={busy} onEdit={() => { if (!edit) open([]); }} onSave={save} /></div>;
}

function BriefingForm({ ref, b, busy, onEdit, onSave }: { ref: React.Ref<HTMLFormElement>; b: any; busy: boolean; onEdit: () => void; onSave: (body: any) => void }) {
  const [on, setOn] = useState(!!b.signature?.floor);
  return <form ref={ref} className="space-y-6" onChange={onEdit} onSubmit={(e) => { e.preventDefault(); onSave(briefBody(e.currentTarget)); }}>
    <p className="text-muted">Preencha só o que foi confirmado. O que ficar em branco é tratado como dado ausente, nunca presumido.</p>
    {BRIEF.map(([k, l, h]) => <Text key={k} label={l} name={k} area rows={3} defaultValue={b[k]} placeholder={h} />)}
    <fieldset className="card"><legend className="text-lg font-semibold">Estilo Signature Residence</legend>
      <label className="flex gap-3 py-2"><input type="checkbox" checked={on} onChange={(e) => setOn(e.target.checked)} className="mt-1 size-4 accent-(--color-accent)" />O cliente já escolheu a paleta de assinatura</label>
      {on && <div className="mt-3 space-y-5"><div className="grid grid-cols-2 gap-4 sm:grid-cols-3">{SIG.map(([k, l]) => <Text key={k} label={l} name={`s_${k}`} type="color" defaultValue={b.signature?.[k] || "#b8ab98"} />)}</div>
        <Select label="Material do piso" name="floor_kind" defaultValue={b.signature?.floor_kind ?? "wood"}>{Object.entries(FLOOR).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</Select><Text label="Descrição do estilo" name="s_description" defaultValue={b.signature?.description} maxLength={300} /></div>}</fieldset>
    <button className="btn btn-main" disabled={busy}>Salvar briefing</button></form>;
}

// --- Arquivos ----------------------------------------------------------------------
const GROUPS: [string, string, (f: string) => boolean][] = [["", "Todos", () => true], ["models", "Modelos", (f) => f === "bim" || f.includes("model")], ["plans", "Plantas", (f) => f === "architecture" || f.includes("floorplans")], ["images", "Imagens", (f) => f.includes("render") || f.includes("exterior") || f.includes("interior")], ["other", "Documentos e outros", (f) => ["client", "briefing", "site-analysis", "engineering", "costs", "construction", "documents", "approvals", "reports", "revisions"].includes(f)]];
const FOLDER: Record<string, string> = { client: "Cliente", briefing: "Briefing", "site-analysis": "Análise do terreno", architecture: "Arquitetura", engineering: "Engenharia", interiors: "Interiores", bim: "Modelos BIM", "visualization/renders": "Imagens", costs: "Custos", construction: "Obra", documents: "Documentos" };

function Files({ p }: P) {
  const { data, error, mutate } = useApi<any>(`/projects/${p.id}/assets`), can = useCan(), { run, busy } = useAction(), [group, setGroup] = useState(""), [old, setOld] = useState(false);
  if (error) return <Failure error={error} />;
  if (!data) return <Loading />;
  const seen = new Set<string>(), match = GROUPS.find((g) => g[0] === group)![2];
  const list = data.assets.filter((a: any) => match(a.folder)).filter((a: any) => { const k = a.folder + a.name; if (seen.has(k) && !old) return false; seen.add(k); return true; });
  return <div className="space-y-8">
    {can("files.upload") && <form className="card grid items-end gap-4 md:grid-cols-[1fr_1.4fr_auto]" onSubmit={(e) => { e.preventDefault(); const f = e.currentTarget; run(() => api(`/projects/${p.id}/assets`, { form: new FormData(f) }).then(() => { f.reset(); mutate(); }), "Arquivo enviado."); }}>
      <Select label="Pasta" name="folder" defaultValue="bim">{data.folders.filter((f: string) => FOLDER[f]).map((f: string) => <option key={f} value={f}>{FOLDER[f]}</option>)}</Select>
      <Text label="Arquivo" name="file" type="file" required accept=".ifc,.json,.pdf,.png,.jpg,.jpeg,.webp,.glb,.dwg,.dxf,.docx,.xlsx,.csv,.txt,.md" /><button className="btn btn-main" disabled={busy}>{busy ? "Enviando" : "Enviar arquivo"}</button>
      <p className="text-sm text-muted md:col-span-3">Para gerar a planta interativa e o passeio virtual, envie o modelo em IFC para “Modelos BIM”. RVT precisa ser exportado do Revit em IFC.</p></form>}
    <div className="flex flex-wrap items-center gap-2">{can("files.upload") && GROUPS.map(([k, l]) => <button key={k} aria-pressed={group === k} onClick={() => setGroup(k)} className={`btn btn-sm ${group === k ? "btn-main" : ""}`}>{l}</button>)}<label className="ml-auto flex items-center gap-2 text-sm text-muted"><input type="checkbox" checked={old} onChange={(e) => setOld(e.target.checked)} className="accent-(--color-accent)" />Versões anteriores</label></div>
    <div>{list.length ? list.map((a: any) => <div key={a.id} className="grid items-center gap-x-6 gap-y-1 row md:grid-cols-[1.6fr_1fr_8rem_auto]"><span className="min-w-0 break-words"><a className="link" href={`/api/projects/${p.id}/assets/${a.id}/download`}>{a.name}</a> <span className="text-muted">v{a.version}</span></span><span className="text-sm text-muted">{FOLDER[a.folder] ?? a.folder.replace("visualization/architectural-experience", "Experiência")}, {bytes(a.size)}</span><Status of={a.status} map={DOC} />
      {can("tasks.operate") && a.status !== "approved" && /\.(ifc|json)$/.test(a.name) && a.folder === "bim" ? <button className="btn btn-sm" disabled={busy} onClick={() => run(() => api(`/projects/${p.id}/assets/${a.id}/approval`, { method: "POST" }), "Pedido de aprovação enviado.")}>Pedir aprovação</button> : <span />}</div>) : <Empty>{can("files.upload") ? "Nenhum arquivo nesta seleção." : "Nenhum arquivo aprovado ainda."}</Empty>}</div></div>;
}

// --- Documentos ----------------------------------------------------------------------
const KINDS: [string, string][] = [["technical_document", "Documento técnico definitivo"], ["architectural_final", "Projeto arquitetônico definitivo"], ["engineering_final", "Projetos estruturais e complementares"], ["client_presentation", "Decisão do cliente"], ["external_sharing", "Compartilhamento externo"], ["financial_commitment", "Compromisso financeiro"], ["supplier_contract", "Contratação de fornecedor"]];

function Documents({ p }: P) {
  const { data, error, mutate } = useApi<any[]>(`/projects/${p.id}/documents`), q = useSearchParams(), router = useRouter(), id = q.get("doc"), can = useCan(), [add, setAdd] = useState(false), { run, busy } = useAction();
  const { data: d } = useApi<any>(id ? `/projects/${p.id}/documents/${id}` : null), go = (x?: string) => router.replace(`/projects/${p.id}?tab=documents${x ? `&doc=${x}` : ""}`, { scroll: false });
  return <><Failure error={error} />{can("tasks.operate") && <button className="btn mb-6" onClick={() => setAdd(true)}>Novo documento</button>}
    {!data ? !error && <Loading /> : data.length ? data.map((x) => <button key={x.id} onClick={() => go(x.id)} className="row-hover grid w-full grid-cols-[1fr_auto] items-center gap-x-8 row text-left md:grid-cols-[1.6fr_1fr_9rem]"><span>{x.title} <span className="text-muted">v{x.version}</span></span><span className="hidden text-sm text-muted md:block">{x.author_agent ?? "Equipe"}, {date(x.created_at)}</span><Status of={x.status} map={DOC} /></button>) : <Empty>{can("tasks.operate") ? "Os documentos nascem das tarefas dos agentes ou podem ser escritos pela equipe." : "Nenhum documento aprovado ainda."}</Empty>}
    <Dialog side open={!!id} onClose={() => go()} title={d?.id === id && d ? d.title : "Documento"}>{!d || d.id !== id ? <Loading /> : <div className="space-y-7"><div className="flex flex-wrap items-center gap-5"><Status of={d.status} map={DOC} /><span className="text-muted">Versão {d.version}</span></div><Prose>{d.content.replace(/^# .*\n/, "")}</Prose>
      {can("tasks.operate") && ["draft", "rejected"].includes(d.status) && <form className="card space-y-4 " onSubmit={(e) => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.currentTarget)); run(() => api(`/projects/${p.id}/documents/${d.id}/approval`, { body: f }).then(() => { mutate(); go(); }), "Pedido de aprovação enviado."); }}><h3>Pedir aprovação</h3><Select label="Tipo" name="kind">{KINDS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</Select><Text label="Motivo" name="reason" required minLength={5} /><button className="btn btn-main" disabled={busy}>Pedir aprovação</button></form>}
      {d.versions.length > 1 && <div><h3 className="mb-2">Versões</h3>{d.versions.map((v: any) => <button key={v.id} onClick={() => go(v.id)} className="row-hover flex w-full justify-between row"><span>Versão {v.version}, {time(v.created_at)}</span><Status of={v.status} map={DOC} /></button>)}</div>}</div>}</Dialog>
    <Dialog side open={add} onClose={() => setAdd(false)} title="Novo documento"><form className="space-y-4" onSubmit={(e) => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.currentTarget)); run(() => api(`/projects/${p.id}/documents`, { body: f }).then(() => { setAdd(false); mutate(); }), "Documento salvo como rascunho."); }}><Text label="Título" name="title" required minLength={3} hint="Usar o título de um documento existente cria uma nova versão dele." /><Select label="Pasta" name="folder" defaultValue="documents">{["documents", "architecture", "engineering", "interiors", "costs", "construction"].map((f) => <option key={f} value={f}>{FOLDER[f]}</option>)}</Select><Text label="Conteúdo" name="content" area rows={16} required minLength={10} hint="Aceita Markdown." /><button className="btn btn-main" disabled={busy}>Salvar rascunho</button></form></Dialog></>;
}

// --- Cronograma --------------------------------------------------------------------------
const ACTIVITY: Line = { id: (r) => r.key, name: (r) => r.name, text: (r) => `${r.duration_days} dias, ${r.progress}% feito${r.depends_on.length ? `, depende de ${r.depends_on.join(", ")}` : ""}` };
function Schedule({ p, reload }: P) {
  const { data, error, mutate, run, busy, edit, setEdit, open, save, warning } = useSharedEditor<any>(`/projects/${p.id}/schedule`, (d) => d.activities, ACTIVITY, { it: "O cronograma", done: "Cronograma salvo." }), can = useCan();
  if (error) return <Failure error={error} />;
  if (!data) return <Loading />;
  const day = (n: number) => { const d = new Date(data.start_date + "T12:00"); d.setDate(d.getDate() + n); return date(d.toISOString()); }, when = (n: number) => (data.start_date ? day(n) : `dia ${n}`);
  if (edit) { const set = (i: number, k: string, v: any) => setEdit(edit.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
    const body = () => edit.map((r) => ({ key: r.key, name: r.name, duration_days: Number(r.duration_days), progress: Number(r.progress), depends_on: r.deps.split(",").map((s: string) => s.trim()).filter(Boolean) }));
    return <div className="space-y-5">{warning(body)}<p className="text-muted">Dê um código curto a cada atividade e use os códigos em “Depende de”, separados por vírgula.</p>{edit.map((r, i) => <div key={i} className="grid items-end gap-3 row pt-4 sm:grid-cols-[5rem_1fr_7rem_9rem_7rem_auto]"><Text label="Código" value={r.key} onChange={(e) => set(i, "key", e.target.value)} /><Text label="Atividade" value={r.name} onChange={(e) => set(i, "name", e.target.value)} /><Text label="Dias" type="number" min={0} value={r.duration_days} onChange={(e) => set(i, "duration_days", e.target.value)} /><Text label="Depende de" value={r.deps} onChange={(e) => set(i, "deps", e.target.value)} /><Text label="Feito (%)" type="number" min={0} max={100} value={r.progress} onChange={(e) => set(i, "progress", e.target.value)} /><button className="btn" onClick={() => setEdit(edit.filter((_, j) => j !== i))}>Remover</button></div>)}
      <div className="flex flex-wrap gap-3"><button className="btn" onClick={() => setEdit([...edit, { key: "", name: "", duration_days: 10, deps: "", progress: 0 }])}>Adicionar atividade</button><button className="btn btn-main" disabled={busy} onClick={() => save(body())}>Salvar cronograma</button><button className="btn" onClick={() => setEdit(null)}>Descartar</button></div></div>; }
  const total = Math.max(1, data.total_days);
  return <div className="space-y-8"><div className="flex flex-wrap items-end justify-between gap-5"><p className="max-w-[60ch] text-muted">{data.activities.length ? <>Duração de {data.total_days} dias corridos{data.start_date && <>, de {date(data.start_date)} a {day(data.total_days)}</>}. As barras cheias formam o caminho crítico: um atraso nelas atrasa a entrega.</> : "Sem atividades. Monte o cronograma para calcular o caminho crítico."}</p>
    <div className="flex flex-wrap gap-3">{can("projects.manage") && <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); const v = new FormData(e.currentTarget).get("d"); run(() => api(`/projects/${p.id}`, { method: "PATCH", body: { start_date: v || null } }).then(() => { mutate(); reload(); }), "Data de início salva."); }}><Text label="Início" name="d" type="date" defaultValue={data.start_date ?? ""} /><button className="btn">Salvar data</button></form>}
      {can("tasks.operate") && <button className="btn self-end" onClick={() => open(data.activities.length ? data.activities.map((a: any) => ({ ...a, deps: a.depends_on.join(", ") })) : [{ key: "A", name: "", duration_days: 10, deps: "", progress: 0 }])}>Editar atividades</button>}</div></div>
    <ol>{data.activities.map((a: any) => <li key={a.key} className="grid items-center gap-x-6 gap-y-2 row md:grid-cols-[16rem_1fr]"><span>{a.name}<span className="block text-sm text-muted">{when(a.start_day)} a {when(a.end_day)}, {a.critical ? "crítica" : `folga de ${a.slack_days} dias`}</span></span><span className="relative h-7 bg-surface" title={`${a.name}: ${a.duration_days} dias, ${a.progress}% feito`}><span className={`absolute inset-y-1 border border-accent ${a.critical ? "bg-accent/80" : ""}`} style={{ left: `${(100 * a.start_day) / total}%`, width: `${Math.max(0.6, (100 * a.duration_days) / total)}%` }}><span className="absolute bottom-0 left-0 h-1 bg-ink" style={{ width: `${a.progress}%` }} /></span></span></li>)}</ol></div>;
}

// --- Orçamento ------------------------------------------------------------------------------
const COST: Line = { id: (r) => `${r.category}|${r.description}`, name: (r) => r.description, text: (r) => `${num(r.quantity, r.quantity % 1 ? 2 : 0)} ${r.unit}, ${r.unit_cost === null ? "sem cotação" : `${brl(r.unit_cost)} (${r.source})`}` };
function Budget({ p }: P) {
  const { data, error, busy, edit, setEdit, open, save, warning } = useSharedEditor<any>(`/projects/${p.id}/budget`, (d) => d.items, COST, { it: "O orçamento", done: "Orçamento salvo." }), can = useCan();
  if (error) return <Failure error={error} />;
  if (!data) return <Loading />;
  if (edit) { const set = (i: number, k: string, v: any) => setEdit(edit.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
    const body = () => edit.map((r) => ({ ...r, quantity: Number(r.quantity), unit_cost: r.unit_cost === "" || r.unit_cost === null ? null : Number(r.unit_cost) }));
    return <div className="space-y-5">{warning(body)}<p className="text-muted">Deixe o custo em branco quando não houver cotação. Todo custo precisa de fonte.</p>{edit.map((r, i) => <div key={i} className="grid items-end gap-3 row pt-4 sm:grid-cols-2 lg:grid-cols-[1fr_1.5fr_6rem_5rem_8rem_1.2fr_auto]"><Text label="Categoria" value={r.category} onChange={(e) => set(i, "category", e.target.value)} /><Text label="Item" value={r.description} onChange={(e) => set(i, "description", e.target.value)} /><Text label="Quantidade" type="number" step="any" min={0} value={r.quantity} onChange={(e) => set(i, "quantity", e.target.value)} /><Text label="Unidade" value={r.unit} onChange={(e) => set(i, "unit", e.target.value)} /><Text label="Custo (R$)" type="number" step="0.01" min={0} value={r.unit_cost ?? ""} onChange={(e) => set(i, "unit_cost", e.target.value)} /><Text label="Fonte" value={r.source} onChange={(e) => set(i, "source", e.target.value)} /><button className="btn" onClick={() => setEdit(edit.filter((_, j) => j !== i))}>Remover</button></div>)}
      <div className="flex flex-wrap gap-3"><button className="btn" onClick={() => setEdit([...edit, { category: edit.at(-1)?.category ?? "", description: "", quantity: 1, unit: "un", unit_cost: "", source: "" }])}>Adicionar item</button><button className="btn btn-main" disabled={busy} onClick={() => save(body())}>Salvar orçamento</button><button className="btn" onClick={() => setEdit(null)}>Descartar</button></div></div>; }
  const s = data.summary;
  return <div className="space-y-10"><div className="flex flex-wrap items-end justify-between gap-6"><div><p className="text-4xl font-semibold tracking-tight">{brl(s.total)}</p><p className="mt-1 text-muted">{s.items ? `${num(s.coverage_percent, 0)}% dos itens têm cotação${s.without_quote.length ? `. O total não inclui: ${s.without_quote.join(", ")}.` : "."}` : "Orçamento vazio."}</p></div>{can("tasks.operate") && <button className="btn" onClick={() => open(data.items.length ? data.items : [{ category: "", description: "", quantity: 1, unit: "un", unit_cost: "", source: "" }])}>Editar itens</button>}</div>
    {data.items.length > 0 && <div className="card overflow-x-auto"><table className="w-full min-w-[46rem] text-left"><thead className="text-sm text-muted"><tr>{["Item", "Categoria", "Quantidade", "Custo unitário", "Total", "Fonte"].map((h, i) => <th key={h} className={`py-2 pr-6 font-normal ${i > 1 && i < 5 ? "text-right" : ""}`}>{h}</th>)}</tr></thead><tbody className="tabular-nums">{data.items.map((i: any, n: number) => <tr key={n} className="border-t border-line"><td className="py-3 pr-6">{i.description}</td><td className="pr-6 text-muted">{i.category}</td><td className="pr-6 text-right">{num(i.quantity, i.quantity % 1 ? 2 : 0)} {i.unit}</td><td className="pr-6 text-right">{i.unit_cost === null ? <span className="text-warn">Sem cotação</span> : brl(i.unit_cost)}</td><td className="pr-6 text-right">{i.unit_cost === null ? "" : brl(i.unit_cost * i.quantity)}</td><td className="text-sm text-muted">{i.source}</td></tr>)}</tbody></table></div>}</div>;
}

// --- Memória, histórico e dados ----------------------------------------------------------------
const MEM: Record<string, string> = { briefing: "Briefing", decision: "Decisão", preference: "Preferência", fact: "Fato", approval: "Aprovação" };
function Memory({ p }: P) {
  const [q, setQ] = useState(""), [term, setTerm] = useState(""), { data, error, mutate } = useApi<any[]>(`/projects/${p.id}/memory?q=${encodeURIComponent(term)}`), can = useCan()("memory.manage"), [edit, setEdit] = useState<any>(null), { run, busy } = useAction();
  return <><p className="mb-6 max-w-[62ch] text-muted">O que os agentes sabem deste projeto, com origem e data. Corrigir mantém o registro antigo no histórico e passa a valer o novo.</p>
    <div className="mb-8 flex flex-wrap items-end gap-3"><form className="flex grow items-end gap-3 sm:max-w-lg" onSubmit={(e) => { e.preventDefault(); setTerm(q); }}><div className="grow"><Text label="Buscar na memória" type="search" value={q} onChange={(e) => { setQ(e.target.value); if (!e.target.value) setTerm(""); }} /></div><button className="btn">Buscar</button></form>{can && <button className="btn" onClick={() => setEdit({})}>Registrar</button>}</div>
    <Failure error={error} />{!data ? !error && <Loading /> : data.length ? data.map((m) => <div key={m.id} className="grid gap-x-6 gap-y-1 row md:grid-cols-[8rem_1fr_auto]"><span className="text-sm text-muted">{MEM[m.kind]}</span><span className="whitespace-pre-wrap">{m.content}<span className="block text-sm text-muted">{m.source.startsWith("aprovação") ? "Central de aprovações" : m.source}, {date(m.created_at)}{m.confidence < 1 && `, confiança de ${Math.round(m.confidence * 100)}%`}</span></span>{can && <button className="btn btn-sm self-start" onClick={() => setEdit(m)}>Corrigir</button>}</div>) : <Empty>{term ? `Nada encontrado para “${term}”.` : "A memória começa com o briefing e cresce com as decisões."}</Empty>}
    <Dialog open={!!edit} onClose={() => setEdit(null)} title={edit?.id ? "Corrigir memória" : "Registrar na memória"}>{edit && <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.currentTarget)); run(() => api(`/projects/${p.id}/memory${edit.id ? `/${edit.id}` : ""}`, { method: edit.id ? "PUT" : "POST", body: f }).then(() => { setEdit(null); mutate(); }), "Memória salva."); }}><Text label="Conteúdo" name="content" area required minLength={5} defaultValue={edit.content} />{!edit.id && <Select label="Tipo" name="kind"><option value="fact">Fato</option><option value="preference">Preferência</option><option value="decision">Decisão</option></Select>}<button className="btn btn-main" disabled={busy}>Salvar</button></form>}</Dialog></>;
}

function History({ p }: P) {
  const can = useCan(), { data: v, error } = useApi<any[]>(`/projects/${p.id}/versions`), { data: a, error: bad } = useApi<any[]>(can("audit.view") ? `/projects/${p.id}/audit` : null);
  return <div className="grid gap-10 lg:grid-cols-2"><Section title="Versões do projeto">{v ? v.map((x) => <details key={x.version} className="row"><summary>Versão {x.version}: {x.change}<span className="block pl-4 text-sm text-muted">{x.user ?? "NEXUS"}, {time(x.created_at)}</span></summary><dl className="mt-3 space-y-2 pl-4 text-sm">{Object.entries<any>({ Nome: x.snapshot.name, ...Object.fromEntries(BRIEF.map(([k, l]) => [l, x.snapshot.briefing?.[k]])) }).filter(([, t]) => t).map(([k, t]) => <div key={k}><dt className="text-muted">{k}</dt><dd className="whitespace-pre-wrap">{t}</dd></div>)}</dl></details>) : error ? <Failure error={error} /> : <Loading />}</Section>
    {can("audit.view") && <Section title="Auditoria">{a ? a.map((x) => <p key={x.id} className="grid grid-cols-[7.5rem_1fr] gap-3 row text-sm"><time className="text-muted">{time(x.created_at)}</time><span>{x.actor_type === "system" ? "NEXUS" : x.detail.user_name ?? x.actor} {actionText(x.action)}{(x.detail.title || x.detail.name) && <span className="block text-muted">{x.detail.title ?? x.detail.name}</span>}</span></p>) : bad ? <Failure error={bad} /> : <Loading />}</Section>}</div>;
}

function Data({ p, reload }: P) {
  const { run, busy } = useAction(), n = (v: any) => (v === "" ? null : Number(String(v).replace(",", ".")));
  return <form className="max-w-xl space-y-5" onSubmit={(e) => { e.preventDefault(); const f = Object.fromEntries(new FormData(e.currentTarget)) as any; run(() => api(`/projects/${p.id}`, { method: "PATCH", body: { name: f.name, status: f.status, latitude: n(f.latitude), longitude: n(f.longitude), ai_budget_usd: n(f.ai), ...(p.address_visible ? { address: f.address || null } : {}) } }).then(reload), "Dados salvos."); }}>
    <Text label="Nome" name="name" defaultValue={p.name} required minLength={3} /><Select label="Situação" name="status" defaultValue={p.status} hint="Só projetos ativos executam tarefas.">{Object.entries(PROJECT).map(([k, [l]]) => <option key={k} value={k}>{l}</option>)}</Select>
    {p.address_visible ? <Text label="Endereço do terreno" name="address" defaultValue={p.address ?? ""} hint="Visível só para perfis autorizados. Nunca é enviado aos agentes." /> : <p className="text-muted">O endereço é restrito ao seu perfil.</p>}
    <div className="grid grid-cols-2 gap-4"><Text label="Latitude" name="latitude" inputMode="decimal" pattern="-?\d{1,2}([.,]\d+)?" title="Número entre -90 e 90, como -23,55" defaultValue={p.latitude ?? ""} /><Text label="Longitude" name="longitude" inputMode="decimal" pattern="-?\d{1,3}([.,]\d+)?" title="Número entre -180 e 180, como -46,63" defaultValue={p.longitude ?? ""} /></div>
    <Text label="Limite mensal de IA (US$)" name="ai" inputMode="decimal" pattern="\d+([.,]\d{1,2})?" title="Valor em dólares, como 50 ou 12,50" defaultValue={p.ai_budget_usd ?? ""} hint="Em branco, vale o limite padrão da empresa." /><button className="btn btn-main" disabled={busy}>Salvar dados</button></form>;
}

function Experiences({ p }: P) { return <ExperienceList project={p} />; }

function Pending({ p }: P) {
  const { data, error } = useApi<any[]>(`/approvals?project_id=${p.id}`), { data: old, error: bad } = useApi<any[]>(`/approvals?status=decided&project_id=${p.id}`);
  const R = ({ a, tab }: any) => <Link href={`/approvals?tab=${tab}&id=${a.id}`} className="row-hover grid gap-x-6 row md:grid-cols-[1.5fr_1fr_9rem]"><span>{a.title}</span><span className="text-sm text-muted">{a.kind_name}</span><Status of={a.status} map={DOC} /></Link>;
  if ((error && !data) || (bad && !old)) return <Failure error={error ?? bad} />;
  return !data || !old ? <Loading /> : <div>{data.map((a) => <R key={a.id} a={a} tab="pending" />)}{old.map((a) => <R key={a.id} a={a} tab="decided" />)}{!data.length && !old.length && <Empty>Este projeto ainda não teve pedidos de aprovação.</Empty>}</div>;
}

const VIEWS: [string, string, (x: P) => React.ReactNode, string?][] = [["overview", "Trabalho", Overview, "staff"], ["briefing", "Briefing", Briefing, "staff"], ["files", "Arquivos", Files], ["documents", "Documentos", Documents], ["experience", "Experiência", Experiences], ["schedule", "Cronograma", Schedule, "staff"], ["budget", "Orçamento", Budget, "staff"], ["approvals", "Aprovações", Pending], ["memory", "Memória", Memory, "staff"], ["history", "Histórico", History, "staff"], ["data", "Dados", Data, "projects.manage"]];

function Project() {
  const { id } = useParams<{ id: string }>(), { data: p, error, mutate } = useApi<any>(`/projects/${id}`), q = useSearchParams(), router = useRouter(), me = useMe(), can = useCan(), client = me.role_id === "client";
  if (error && (!p || error.status === 403 || error.status === 404)) return <Page title="Projeto"><Failure error={error} /></Page>;
  if (!p) return <Page title="Projeto"><Loading lines={8} /></Page>;
  const views = VIEWS.filter(([, , , need]) => !need || (need === "staff" ? !client : can(need))), cur = views.find((v) => v[0] === q.get("tab")) ?? (client ? views.find((v) => v[0] === "experience")! : views[0]), View = cur[2];
  return <Page title={p.name} intro={`${p.client}. ${p.code}. ${p.phase_name}, versão ${p.version}.`} actions={<Status of={p.status} map={PROJECT} />}><Tabs label="Seções do projeto" value={cur[0]} onChange={(t) => router.replace(`/projects/${id}?tab=${t}`, { scroll: false })} items={views.map((v) => [v[0], v[1]])} /><View key={`${id}${cur[0]}`} p={p} reload={() => mutate()} /><TaskDrawer /></Page>;
}
export default () => <Suspense><Project /></Suspense>;
