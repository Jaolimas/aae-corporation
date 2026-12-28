"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { CompanyPlan, type Dept } from "@/components/company-plan";
import { Empty, Failure, Loading, Page, Select, Status, Text } from "@/components/ui";
import { useApi } from "@/lib/api";
import { LIVE } from "@/lib/format";

function Agents() {
  const { data, error } = useApi<{ departments: Dept[]; total: number }>("/company"), q = useSearchParams(), router = useRouter(), area = q.get("area") ?? "", [text, setText] = useState("");
  const norm = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const list = data?.departments.filter((d) => !area || d.id === area).map((d) => ({ ...d, agents: d.agents.filter((a) => norm(`${a.id} ${a.title} ${a.name} ${a.mission}`).includes(norm(text))) })).filter((d) => d.agents.length);
  return (
    <Page title="Agentes" intro={`${data?.total ?? 47} especialistas em dez áreas. Cada um tem missão, skills, ferramentas e limites próprios, e só fala com os outros pelo NEXUS.`}>
      <Failure error={error} />
      {!data ? !error && <Loading lines={8} /> : <>
        <CompanyPlan depts={data.departments} />
        <div className="mb-10 mt-14 grid max-w-2xl gap-5 sm:grid-cols-2"><Text label="Filtrar" placeholder="Nome, código ou missão" value={text} onChange={(e) => setText(e.target.value)} />
          <Select label="Área" value={area} onChange={(e) => router.replace(e.target.value ? `/agents?area=${e.target.value}` : "/agents", { scroll: false })}><option value="">Todas</option>{data.departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</Select></div>
        {list!.length === 0 && <Empty>Nenhum agente corresponde ao filtro.</Empty>}
        <div className="space-y-12">{list!.map((d) => <section key={d.id} className="grid gap-x-10 lg:grid-cols-[14rem_1fr]"><h2 className="mb-4 lg:mt-3">{d.name}</h2><div>{d.agents.map((a) => (
          <Link key={a.id} href={`/agents/${a.id}`} className="row-hover grid gap-x-8 gap-y-1 row sm:grid-cols-[5rem_1fr_10rem]"><span className="text-muted">{a.id}</span><span>{a.title}<span className="block text-sm text-muted">{a.mission}</span></span><Status of={a.live} map={LIVE} /></Link>))}</div></section>)}</div>
      </>}
    </Page>
  );
}
export default () => <Suspense><Agents /></Suspense>;
