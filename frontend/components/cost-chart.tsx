"use client";
import { useState } from "react";
import { date, plural, usd } from "@/lib/format";

/** Custo diário de IA, últimos 14 dias. Uma série: sem legenda, com valor ao passar, focar ou tocar. */
export function CostChart({ rows }: { rows: { day: string; cost_usd: number; calls: number }[] }) {
  const [on, setOn] = useState<number | null>(null), by = new Map(rows.map((r) => [r.day, r]));
  const days = Array.from({ length: 14 }, (_, i) => { const d = new Date(); d.setUTCDate(d.getUTCDate() - 13 + i); const k = d.toISOString().slice(0, 10); return by.get(k) ?? { day: k, cost_usd: 0, calls: 0 }; });
  const max = Math.max(...days.map((d) => d.cost_usd)), cur = on === null ? null : days[on];
  if (!max) return <p className="row text-muted">Nenhum custo de IA nos últimos 14 dias.</p>;
  return (
    <figure className="card">
      <figcaption className="mb-3 h-6 text-sm" aria-live="polite">{cur ? <><span className="text-muted">{date(cur.day)}: </span>{usd(cur.cost_usd)} em {plural(cur.calls, "chamada", "chamadas")}</> : <span className="text-muted">Maior dia: {usd(max)}</span>}</figcaption>
      <div className="flex h-40 items-end gap-0.5 border-b border-line" onMouseLeave={() => setOn(null)}>{days.map((d, i) => <button key={d.day} aria-label={`${date(d.day)}: ${usd(d.cost_usd)}`} onMouseEnter={() => setOn(i)} onFocus={() => setOn(i)} onClick={() => setOn(i)} className="group flex h-full flex-1 items-end justify-center"><span className={`w-full max-w-6 rounded-t-[6px] transition-colors ${on === i ? "bg-ink" : "bg-accent"}`} style={{ height: d.cost_usd ? `max(3px, ${(100 * d.cost_usd) / max}%)` : 0 }} /></button>)}</div>
      <div className="mt-2 flex justify-between text-sm text-muted"><span>{date(days[0].day)}</span><span>{date(days[13].day)}</span></div>
      <details className="mt-3 text-sm"><summary className="text-muted">Ver como tabela</summary><table className="mt-2 w-full tabular-nums"><tbody>{days.map((d) => <tr key={d.day} className="border-t border-line"><td className="py-1">{date(d.day)}</td><td className="text-right">{d.calls}</td><td className="text-right">{usd(d.cost_usd)}</td></tr>)}</tbody></table></details>
    </figure>
  );
}
