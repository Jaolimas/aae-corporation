"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Dialog, Empty, Failure, Loading, Page, Prose, Select, Text } from "@/components/ui";
import { useApi } from "@/lib/api";
import { date } from "@/lib/format";

const STATUS: Record<string, string> = { active: "Ativa", retired: "Retirada", planned: "Planejada" };

function Detail({ id }: { id: string }) {
  const { data: s, error } = useApi<any>(`/skills/${id}`);
  if (error) return <Failure error={error} />;
  if (!s || s.id !== id) return <Loading />;
  return <div className="space-y-6"><p className="text-muted">{s.description}</p>
    <dl className="grid grid-cols-2 card gap-4">{[["Área", s.department_name], ["Versão", `${s.version}, de ${date(s.updated_at)}`], ["Estado", STATUS[s.status] ?? s.status], ["Ferramentas", s.tools.join(", ") || "Nenhuma"]].map(([k, v]) => <div key={k}><dt className="text-sm text-muted">{k}</dt><dd>{v}</dd></div>)}</dl>
    <p>Usada por {s.agents.map((a: any, i: number) => <span key={a.id}>{i > 0 && ", "}<Link className="link" href={`/agents/${a.id}`}>{a.title}</Link></span>)}.</p>
    <Prose>{s.content.replace(/^---[\s\S]*?---\n/, "").replace(/<!--.*?-->/g, "").replace(/^\s*# .*\n/, "")}</Prose></div>;
}

function Skills() {
  const { data, error } = useApi<any>("/skills"), q = useSearchParams(), router = useRouter(), id = q.get("id"), [text, setText] = useState(""), [area, setArea] = useState("");
  const norm = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const list = data?.skills.filter((s: any) => (!area || s.department === area) && norm(`${s.id} ${s.title} ${s.description}`).includes(norm(text)));
  return (
    <Page title="Skills" intro="Métodos de trabalho que os agentes seguem. Cada skill é um arquivo versionado: objetivo, instruções, limites e critérios de qualidade.">
      <Failure error={error} />
      {!data ? !error && <Loading lines={10} /> : <>
        <div className="mb-8 grid max-w-3xl items-end gap-5 sm:grid-cols-[1fr_1fr_auto]"><Text label="Filtrar" placeholder="Nome ou assunto" value={text} onChange={(e) => setText(e.target.value)} /><Select label="Área" value={area} onChange={(e) => setArea(e.target.value)}><option value="">Todas</option>{Object.entries<string>(data.departments).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select><p className="pb-2.5 text-muted" aria-live="polite">{list.length} de {data.skills.length}</p></div>
        {list.length === 0 && <Empty>Nenhuma skill corresponde ao filtro.</Empty>}
        <div className="grid gap-3 md:grid-cols-2">{list.map((s: any) => <button key={s.id} onClick={() => router.push(`/skills?id=${s.id}`, { scroll: false })} className="card row-hover text-left"><span className="flex flex-wrap justify-between gap-x-4"><span className="font-semibold">{s.title}</span><span className="text-sm text-muted">{s.agents.slice(0, 3).join(", ")}{s.agents.length > 3 && ` e mais ${s.agents.length - 3}`}</span></span><span className="text-sm text-muted">{s.description}</span></button>)}</div>
      </>}
      <Dialog side open={!!id} onClose={() => router.replace("/skills", { scroll: false })} title={data?.skills.find((s: any) => s.id === id)?.title ?? "Skill"}>{id && <Detail id={id} />}</Dialog>
    </Page>
  );
}
export default () => <Suspense><Skills /></Suspense>;
