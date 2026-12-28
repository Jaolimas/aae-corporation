"use client";
import { useState } from "react";
import { useMe } from "@/components/session";
import { Dialog, useAction, useToast } from "@/components/ui";
import { api, ApiError, useApi } from "@/lib/api";
import { time } from "@/lib/format";

/** Como reconhecer e descrever uma linha: `id` diz que é a mesma linha, `text` o que mudou nela. Em textos longos, `long` mostra só a versão nova. */
export type Line = { id: (r: any) => string; name: (r: any) => string; text: (r: any) => string; long?: boolean };
type Saved = { revision: string; saved: { user_id: string; by: string; at: string } | null };

function compare(before: any[], after: any[], l: Line) {
  const index = (rows: any[]) => { const m = new Map<string, any>(); for (const r of rows) { let k = l.id(r); while (m.has(k)) k += "\u0000"; m.set(k, r); } return m; };
  const a = index(before), b = index(after), full = (r: any) => `${l.name(r)}: ${l.text(r)}`;
  return [
    ...[...b].filter(([k]) => !a.has(k)).map(([, r]) => ["Incluído", full(r)]),
    ...[...b].filter(([k, r]) => a.has(k) && full(a.get(k)) !== full(r)).map(([k, r]) => ["Alterado", l.long ? full(r) : `${l.name(r)}: de ${l.text(a.get(k))} para ${l.text(r)}`]),
    ...[...a].filter(([k]) => !b.has(k)).map(([, r]) => ["Removido", l.name(r)]),
  ];
}

/**
 * Edição de um conteúdo inteiro (lista ou formulário) que outra pessoa também pode estar editando. O servidor só grava se a versão que a
 * pessoa viu ainda for a atual; se não for, ela vê o que mudou e decide. Nada é gravado por cima sem essa escolha.
 */
export function useSharedEditor<T extends Saved>(url: string, rows: (d: T) => any[], line: Line, words: { it: string; done: string; after?: () => void }) {
  const { data, error, mutate } = useApi<T>(url), [draft, setDraft] = useState<{ rows: any[]; from: T } | null>(null), [clash, setClash] = useState<T | null>(null);
  const { run, busy } = useAction(), toast = useToast(), me = useMe();
  const who = (d: T) => (!d.saved ? "Outra pessoa salvou uma nova versão." : `Nova versão salva por ${d.saved.user_id === me.id ? "você, em outra janela" : d.saved.by} (${time(d.saved.at)}).`);
  const save = (body: unknown, over?: T) => run(async () => {
    const from = over ?? draft?.from ?? data!;
    try { const d = await api<T>(`${url}?revision=${from.revision}`, { method: "PUT", body }); mutate(d, false); setClash(null); setDraft(null); toast(words.done); words.after?.(); }
    catch (e) { if (!(e instanceof ApiError) || e.status !== 409) throw e; const d = await api<T>(url); mutate(d, false); setDraft((x) => x ?? { rows: [], from }); setClash(d); }
  });
  const warning = (body: () => unknown) => {
    const changes = draft && clash ? compare(rows(draft.from), rows(clash), line) : [];
    return <>
      {draft && data && data.revision !== draft.from.revision && <div role="status" className="note note-warn flex flex-wrap items-center justify-between gap-3"><span>{who(data)} O que você digitou continua aqui.</span><button type="button" className="btn btn-sm" onClick={() => setClash(data)}>Ver o que mudou</button></div>}
      <Dialog open={!!clash} onClose={() => setClash(null)} title={`${words.it} mudou enquanto você editava`}>{clash && <div className="space-y-6">
        <p>{who(clash)} A sua edição ainda não foi gravada.</p>
        {changes.length ? <ul className="max-h-[40dvh] overflow-y-auto" tabIndex={0} aria-label="O que mudou na versão salva">{changes.map(([k, t], i) => <li key={i} className="grid grid-cols-[5.5rem_1fr] gap-3 row text-[15px]"><span className="text-muted">{k}</span><span className="whitespace-pre-wrap break-words">{t}</span></li>)}</ul> : <p className="text-muted">Só a ordem das linhas mudou.</p>}
        <div className="grid gap-3">
          <button type="button" className="btn btn-main" onClick={() => setClash(null)}>Voltar à minha edição</button>
          <button type="button" className="btn" onClick={() => { setClash(null); setDraft(null); }}>Descartar a minha e ver a versão salva</button>
          <button type="button" className="btn btn-danger" disabled={busy} onClick={() => save(body(), clash)}>Gravar a minha por cima</button>
        </div></div>}</Dialog></>;
  };
  return { data, error: data ? undefined : error, mutate, run, busy, warning, save, edit: draft?.rows ?? null, shown: draft?.from ?? data,
    open: (r: any[]) => setDraft({ rows: r, from: data! }), setEdit: (r: any[] | null) => setDraft(r && draft ? { ...draft, rows: r } : null) };
}
