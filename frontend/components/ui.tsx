"use client";
import { createContext, useCallback, useContext, useEffect, useId, useRef, useState, type ReactNode } from "react";
import Markdown from "react-markdown";
import gfm from "remark-gfm";
import { Icon } from "./icon";

const TONE = { ok: "bg-ok", accent: "bg-accent", warn: "bg-warn", danger: "bg-danger", muted: "bg-muted" } as const, WASH = { ok: "bg-ok/14", accent: "bg-accent/14", warn: "bg-warn/14", danger: "bg-danger/14", muted: "bg-(--quiet)" };

export function Status({ of, map }: { of: string; map: Record<string, [string, keyof typeof TONE]> }) {
  const [label, tone] = map[of] ?? [of, "muted"];
  return <span className={`pill ${WASH[tone]}`}><i aria-hidden className={`size-2 shrink-0 rounded-full ${TONE[tone]}`} />{label}</span>;
}

export function Page({ title, intro, actions, children }: { title: ReactNode; intro?: ReactNode; actions?: ReactNode; children: ReactNode }) {
  return (
    <main id="conteudo" className="mx-auto w-full max-w-[1280px] px-4 pb-32 pt-10 sm:px-8 lg:pb-20 lg:pt-14">
      <div className="mb-9 flex flex-wrap items-end justify-between gap-x-10 gap-y-5">
        <div className="max-w-3xl"><h1>{title}</h1>{intro && <p className="mt-3 max-w-[62ch] text-lg leading-snug text-muted">{intro}</p>}</div>
        {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
      </div>
      {children}
    </main>
  );
}

export function Section({ title, aside, children, className = "" }: { title: string; aside?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={className}><div className="mb-3 flex flex-wrap items-center justify-between gap-3 px-1"><h2>{title}</h2>{aside}</div>{children}</section>;
}

export const Empty = ({ children, action }: { children: ReactNode; action?: ReactNode }) => <div className="row text-muted"><p className="max-w-[60ch]">{children}</p>{action && <div className="mt-4">{action}</div>}</div>;
export const Failure = ({ error }: { error?: { message: string } }) => (error ? <p role="alert" className="note note-danger">{error.message}</p> : null);
export function Loading({ lines = 4 }: { lines?: number }) {
  return <div role="status" aria-label="Carregando" className="space-y-3">{Array.from({ length: lines }, (_, i) => <div key={i} className="skeleton h-14 rounded-xl bg-raised" />)}</div>;
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: (id: string, by?: string) => ReactNode }) {
  const id = useId();
  return <div><label htmlFor={id} className="mb-1.5 block text-sm font-medium">{label}</label>{children(id, hint && `${id}d`)}{hint && <p id={`${id}d`} className="mt-1.5 text-sm text-muted">{hint}</p>}</div>;
}

export function Text({ label, hint, area, ...p }: { label: string; hint?: string; area?: boolean } & React.InputHTMLAttributes<HTMLInputElement> & { rows?: number }) {
  return <Field label={label} hint={hint}>{(id, by) => (area ? <textarea id={id} aria-describedby={by} className="field" rows={4} {...(p as object)} /> : <input id={id} aria-describedby={by} className="field" {...p} />)}</Field>;
}

export function Select({ label, hint, children, ...p }: { label: string; hint?: string } & React.SelectHTMLAttributes<HTMLSelectElement>) {
  return <Field label={label} hint={hint}>{(id, by) => <select id={id} aria-describedby={by} className="field" {...p}>{children}</select>}</Field>;
}

export function Dialog({ open, onClose, title, children, side }: { open: boolean; onClose: () => void; title: string; children: ReactNode; side?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null), id = useId();
  useEffect(() => { const d = ref.current; if (!d) return; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  return (
    <dialog ref={ref} aria-labelledby={id} onClose={onClose} onClick={(e) => e.target === e.currentTarget && onClose()}
      className={`sheet scroll-soft text-ink shadow-[0_30px_90px_rgb(0_0_0/.35)] ${side ? "sheet-side m-0 ml-auto h-dvh max-h-dvh w-full max-w-2xl sm:m-3 sm:ml-auto sm:h-[calc(100dvh-1.5rem)] sm:max-h-none sm:rounded-3xl" : "m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-xl rounded-3xl"}`}>
      {open && <div className="p-6 sm:p-8"><div className="mb-6 flex items-start justify-between gap-6"><h2 id={id}>{title}</h2><button type="button" className="icon-btn -mr-2 -mt-1.5 bg-(--quiet)" aria-label="Fechar" onClick={onClose}><Icon name="close" size={18} /></button></div>{children}</div>}
    </dialog>
  );
}

export function Tabs({ items, value, onChange, label }: { items: [string, string][]; value: string; onChange: (v: string) => void; label: string }) {
  return (
    <nav aria-label={label} className="-mx-4 mb-8 overflow-x-auto px-4 pb-2 [scrollbar-width:none] sm:mx-0 sm:px-0">
      <div className="seg w-max">{items.map(([id, name]) => <button key={id} aria-current={id === value ? "page" : undefined} onClick={(e) => { e.currentTarget.scrollIntoView({ block: "nearest", inline: "center" }); onChange(id); }}>{name}</button>)}</div>
    </nav>
  );
}

export const Prose = ({ children }: { children: string }) => <div className="prose max-w-[72ch] break-words"><Markdown remarkPlugins={[gfm]}>{children}</Markdown></div>;

export function Bar({ value, max, label }: { value: number; max: number; label: string }) {
  return <div role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max} className="h-1.5 w-full overflow-hidden rounded-full bg-(--quiet)"><div className="h-full rounded-full bg-fill transition-[width] duration-500" style={{ width: `${max ? Math.min(100, (100 * value) / max) : 0}%` }} /></div>;
}

// Avisos e ações com estado de espera
const Toast = createContext<(m: string, bad?: boolean) => void>(() => {});
export const useToast = () => useContext(Toast);
export function ToastProvider({ children }: { children: ReactNode }) {
  const [t, set] = useState<{ m: string; bad?: boolean } | null>(null), timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const show = useCallback((m: string, bad?: boolean) => { clearTimeout(timer.current); set({ m, bad }); timer.current = setTimeout(() => set(null), bad ? 8000 : 4000); }, []);
  return <Toast.Provider value={show}>{children}<div aria-live="polite" popover="manual" ref={(e) => { if (e) t ? (e.hidePopover(), e.showPopover()) : e.hidePopover(); }} className="fixed inset-auto bottom-6 left-1/2 m-0 w-max max-w-[min(92vw,34rem)] -translate-x-1/2 rounded-full border-0 bg-[#1d1d1f]/92 px-6 py-3.5 text-[15px] font-medium text-white shadow-[0_12px_40px_rgb(0_0_0/.35)] backdrop-blur-xl max-lg:bottom-24">{t && <span className={t.bad ? "text-[#ff8a80]" : ""}>{t.m}</span>}</div></Toast.Provider>;
}

export function useAction() {
  const toast = useToast(), [busy, setBusy] = useState(false);
  const run = useCallback(async <T,>(fn: () => Promise<T>, ok?: string): Promise<T | undefined> => {
    setBusy(true);
    try { const r = await fn(); if (ok) toast(ok); return r; } catch (e) { toast(e instanceof Error ? e.message : "Não foi possível concluir.", true); } finally { setBusy(false); }
  }, [toast]);
  return { run, busy };
}
