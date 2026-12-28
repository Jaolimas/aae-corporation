"use client";
import Link from "next/link";
import { LIVE } from "@/lib/format";

export type AgentLite = { id: string; title: string; live: string; open_tasks: number; department: string; mission: string; name: string };
export type Dept = { id: string; name: string; agents: AgentLite[] };

// x, y, largura e altura em módulos
type R = [number, number, number, number];
const WIDE: Record<string, R> = {
  architecture: [0, 0, 36, 32], interiors: [36, 0, 24, 32], visualization: [60, 0, 22, 20], engineering: [82, 0, 38, 32],
  "client-services": [0, 32, 30, 28], executive: [30, 32, 30, 14], "quality-compliance": [30, 46, 30, 14], nexus: [60, 20, 22, 18],
  "cost-construction": [60, 38, 22, 22], bim: [82, 32, 22, 28], "infrastructure-data": [104, 32, 16, 28],
};
const TALL: Record<string, R> = {
  architecture: [0, 0, 32, 28], interiors: [32, 0, 28, 28], visualization: [0, 28, 24, 24], nexus: [24, 28, 36, 14], executive: [24, 42, 36, 18],
  "client-services": [0, 52, 24, 30], engineering: [24, 60, 36, 28], bim: [0, 82, 24, 26], "cost-construction": [24, 88, 36, 20], "quality-compliance": [0, 108, 30, 18], "infrastructure-data": [30, 108, 30, 18],
};
const DOT: Record<string, string> = { working: "bg-[#0a84ff] dot-live", attention: "bg-[#ff9f0a]", queued: "bg-white ring-2 ring-[#0a84ff]", idle: "bg-[#8e8e93]", paused: "bg-[#ff453a]" };
// Cores de sistema, uma por área
const HUE: Record<string, string> = { architecture: "#0a6cdf,#0052b4", interiors: "#b9462f,#8f2f1c", visualization: "#8a3fc7,#6a27a3", engineering: "#1d7f3a,#0f6128", "client-services": "#c22f60,#99204a", executive: "#3a3a3c,#1c1c1e", "quality-compliance": "#0f7a78,#085e5d", "cost-construction": "#a35a00,#7f4500", bim: "#4b4fc9,#3437a3", "infrastructure-data": "#5b6470,#444c57" };

function Draw({ depts, map, w, h, ratio, className, active }: { depts: Dept[]; map: Record<string, R>; w: number; h: number; ratio: string; className: string; active?: number }) {
  const box = ([x, y, a, b]: R) => ({ left: `${(100 * x) / w}%`, top: `${(100 * y) / h}%`, width: `calc(${(100 * a) / w}% - 10px)`, height: `calc(${(100 * b) / h}% - 10px)` });
  return (
    <div className={`relative -mr-2.5 ${className}`} style={{ aspectRatio: ratio }}>
      {depts.map((d) => (
        <section key={d.id} aria-label={d.name} className="tile absolute rounded-xl bg-surface p-3.5 transition-colors xl:p-4" style={{ ...box(map[d.id]) }}>
          <h3 className="text-[15px] leading-tight 2xl:text-[17px]"><Link href={`/agents?area=${d.id}`} className="hover:text-accent">{d.name}</Link></h3>
          <ul className="mt-3 flex flex-wrap gap-1.5">{d.agents.map((a) => <li key={a.id}><Link href={`/agents/${a.id}`} title={`${a.title}: ${LIVE[a.live][0].toLowerCase()}`} aria-label={`${a.title}, ${LIVE[a.live][0].toLowerCase()}`} className={`relative grid size-8 place-items-center rounded-[9px] text-xs font-semibold tabular-nums text-white transition-transform hover:scale-115 xl:size-9 xl:rounded-[10px] ${a.live === "paused" ? "opacity-55" : ""}`} style={{ background: `linear-gradient(160deg,${HUE[d.id] ?? "#5b6470,#444c57"})` }}>{a.id.split("-").at(-1)}{a.live !== "idle" && <i className={`absolute -right-1 -top-1 size-3 rounded-full ${DOT[a.live]}`} />}</Link></li>)}</ul>
        </section>
      ))}
      <div className="tile absolute grid place-items-center rounded-xl bg-fill text-center text-white" style={box(map.nexus)}><div><p className="text-lg font-bold tracking-tight xl:text-3xl">NEXUS</p><p className="px-2 text-xs xl:text-sm">{active ? `${active} ${active === 1 ? "tarefa" : "tarefas"} em execução` : "Sem tarefas em execução"}</p></div></div>
    </div>
  );
}

/** A empresa em um painel: cada departamento é um bloco, cada ícone é um dos 47 agentes. */
export function CompanyPlan({ depts, active }: { depts: Dept[]; active?: number }) {
  const n = (s: string) => depts.reduce((t, d) => t + d.agents.filter((a) => a.live === s).length, 0);
  return (
    <div>
      <Draw depts={depts} map={WIDE} w={120} h={60} ratio="120/47" className="hidden md:block" active={active} />
      <Draw depts={depts} map={TALL} w={60} h={126} ratio="60/126" className="md:hidden" active={active} />
      <ul className="mt-5 flex flex-wrap gap-x-7 gap-y-2 text-sm text-muted">{Object.entries(LIVE).map(([k, [label]]) => <li key={k} className="flex items-center gap-2"><i aria-hidden className={`size-3 rounded-full ${DOT[k].replace(" dot-live", "")}`} />{label}: {n(k)}</li>)}</ul>
    </div>
  );
}
