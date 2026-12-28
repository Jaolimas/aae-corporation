"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { num } from "@/lib/format";
import { surfaces, type Material, type Scene, type Surface } from "@/lib/scene";
import { useVis } from "./store";

/** Amostra feita com a mesma foto e a mesma cor que revestem a casa. */
export function Swatch({ m, className = "", zoom = 0.5 }: { m: Material; className?: string; zoom?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!, g = c.getContext("2d", { willReadFrequently: true })!; let live = true;
    g.fillStyle = m.color; g.fillRect(0, 0, c.width, c.height);
    if (!m.texture) return;
    const im = new Image();
    im.onload = () => {
      if (!live) return; const w = im.width * zoom, h = (w * c.height) / c.width; g.drawImage(im, 0, 0, w, Math.min(h, im.height), 0, 0, c.width, c.height); if (!m.tint) return;
      const d = g.getImageData(0, 0, c.width, c.height), p = d.data, rgb = [1, 3, 5].map((i) => parseInt(m.color.slice(i, i + 2), 16)), L = (i: number) => 0.2126 * p[i] + 0.7152 * p[i + 1] + 0.0722 * p[i + 2]; let s = 0;
      for (let i = 0; i < p.length; i += 4) s += L(i); s /= p.length / 4; for (let i = 0; i < p.length; i += 4) { const k = m.texture === "plaster" ? 1 + (L(i) / s - 1) * 0.3 : L(i) / s; for (let j = 0; j < 3; j++) p[i + j] = rgb[j] * k; } g.putImageData(d, 0, 0);
    };
    im.src = `/materials/${m.texture}/color.webp`; return () => { live = false; };
  }, [m, zoom]);
  return <canvas ref={ref} width={320} height={320} aria-hidden className={`object-cover shadow-[inset_0_0_0_1px_rgb(255_255_255/.15)] ${className}`} />;
}

const key = (s: Surface) => s.role + s.label;
const OUT: Surface[] = [{ role: "wall_ext", label: "Fachada" }, { role: "roof", label: "Cobertura" }, { role: "floor_ext", label: "Piso externo" }, { role: "frame", label: "Esquadrias" }, { role: "door", label: "Portas" }];

/** Ficha do que reveste cada superfície do ambiente escolhido, ou da casa por fora. */
export function Finishes({ scene }: { scene: Scene }) {
  const { room, style, probe, part } = useVis(), r = scene.rooms.find((x) => x.id === room), mats = scene.styles[style]?.materials, [open, setOpen] = useState<string | null>(null), box = useRef<HTMLUListElement>(null);
  const list = useMemo(() => (r ? surfaces(scene, r) : OUT), [scene, r]);
  useEffect(() => { const hit = probe && (list.find((s) => s.role === probe && s.label === part) ?? list.find((s) => s.role === probe)); setOpen(hit ? key(hit) : null); }, [probe, part, list]);
  useEffect(() => { box.current?.querySelector("[aria-expanded=true]")?.scrollIntoView({ block: "nearest" }); }, [open]);
  if (!mats) return <p className="text-sm text-muted">Este estilo ainda não tem materiais definidos.</p>;
  const where = (role: string) => scene.rooms.filter((x) => surfaces(scene, x).some((s) => s.role === role)).map((x) => x.name);
  return <div><h2>{r ? r.name : "Por fora"}</h2><p className="mb-4 mt-1 text-sm text-muted">{r ? `${num(r.area)} m², estilo ${scene.styles[style].name}` : "Escolha um ambiente para ver piso, paredes, teto e bancadas."}</p>
    <ul ref={box} className="-mx-2">{list.map((s) => { const m = mats[s.role]; if (!m) return null; const on = open === key(s), rooms = on ? where(s.role) : [];
      return <li key={key(s)}><button aria-expanded={on} onClick={() => setOpen(on ? null : key(s))} className="flex w-full items-center gap-3.5 rounded-lg p-2 text-left transition-colors hover:bg-white/10"><Swatch m={m} className="size-14 shrink-0 rounded-md" /><span className="min-w-0"><span className="block text-[13px] text-muted">{s.label}</span><span className="block font-medium leading-tight">{m.label}</span>{!on && <span className="block truncate text-[13px] text-muted">{m.finish}</span>}</span></button>
        {on && <div className="pop px-2 pb-4 pt-1"><Swatch m={m} zoom={1} className="h-44 w-full rounded-lg" /><dl className="mt-3 space-y-1.5 text-sm"><div><dt className="text-muted">Acabamento</dt><dd>{m.finish}</dd></div>{rooms.length > 0 && <div><dt className="text-muted">Onde aparece</dt><dd>{rooms.slice(0, 7).join(", ")}{rooms.length > 7 && ` e mais ${rooms.length - 7}`}</dd></div>}</dl></div>}</li>; })}</ul>
    <p className="mt-3 text-[13px] leading-snug text-muted">Referência visual do estilo, com fotos de materiais reais. Marca, lote e fornecedor entram na especificação do projeto.</p></div>;
}
