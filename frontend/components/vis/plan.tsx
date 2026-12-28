"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { num } from "@/lib/format";
import type { Ring, Scene } from "@/lib/scene";
import { Glass } from "@/components/glass";
import { useVis } from "./store";

const path = (p: Ring) => [p.outer, ...p.holes].map((r) => "M" + r.map(([x, y]) => `${x} ${-y}`).join("L") + "Z").join("");

export function Plan({ scene }: { scene: Scene }) {
  const { level, room, select } = useVis(), l = scene.levels.find((x) => x.id === level)!, svg = useRef<SVGSVGElement>(null), [a, b] = scene.bounds, m = 1.6;
  const home = useMemo(() => ({ x: a[0] - m, y: a[2] - m, w: b[0] - a[0] + 2 * m, h: b[2] - a[2] + 2 * m }), [a, b]), [v, setV] = useState(home), drag = useRef<{ x: number; y: number; moved: boolean } | null>(null), touches = useRef(new Map<number, [number, number]>());
  const zoom = (k: number, cx = v.x + v.w / 2, cy = v.y + v.h / 2) => setV((o) => { const w = Math.min(home.w * 1.6, Math.max(home.w / 8, o.w * k)), q = w / o.w; return { x: cx - (cx - o.x) * q, y: cy - (cy - o.y) * q, w, h: o.h * q }; });
  const at = (e: { clientX: number; clientY: number }) => { const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.current!.getScreenCTM()!.inverse()); return [p.x, p.y] as const; };
  const Z = useRef(zoom); Z.current = zoom;
  useEffect(() => { const el = svg.current!, w = (e: WheelEvent) => { e.preventDefault(); Z.current(e.deltaY > 0 ? 1.12 : 0.89, ...at(e)); }; el.addEventListener("wheel", w, { passive: false }); return () => el.removeEventListener("wheel", w); }, []);
  const rooms = scene.rooms.filter((r) => r.level === level), sel = rooms.find((r) => r.id === room);
  const box = sel && { x0: Math.min(...sel.polygon.outer.map((p) => p[0])), x1: Math.max(...sel.polygon.outer.map((p) => p[0])), y0: Math.min(...sel.polygon.outer.map((p) => -p[1])), y1: Math.max(...sel.polygon.outer.map((p) => -p[1])) };
  return (
    <div className="absolute inset-0 bg-[#111315]">
      <svg ref={svg} viewBox={`${v.x} ${v.y} ${v.w} ${v.h}`} className="h-full w-full touch-none select-none pb-32 pt-28 lg:px-80 lg:py-24" role="group" aria-label={`Planta: ${l.name}`}
        onPointerDown={(e) => { touches.current.set(e.pointerId, [e.clientX, e.clientY]); drag.current = { x: e.clientX, y: e.clientY, moved: false }; }}
        onPointerMove={(e) => { const t = touches.current, d = drag.current; if (!d || !t.has(e.pointerId)) return; const old = [...t.values()]; t.set(e.pointerId, [e.clientX, e.clientY]); const now = [...t.values()];
          if (now.length === 2) { const L = (p: [number, number][]) => Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]); d.moved = true; zoom(L(old) / Math.max(1, L(now)), ...at({ clientX: (now[0][0] + now[1][0]) / 2, clientY: (now[0][1] + now[1][1]) / 2 })); return; }
          if (!d.moved && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) return; d.moved = true; const k = svg.current!.getScreenCTM()!.a, dx = (e.clientX - d.x) / k, dy = (e.clientY - d.y) / k; d.x = e.clientX; d.y = e.clientY; setV((o) => ({ ...o, x: o.x - dx, y: o.y - dy })); }}
        onPointerUp={(e) => touches.current.delete(e.pointerId)} onPointerCancel={(e) => touches.current.delete(e.pointerId)} onPointerLeave={(e) => touches.current.delete(e.pointerId)}>
        {l.floor.map((p, i) => <path key={i} d={path(p)} fill="#1c1c1e" />)}
        {rooms.map((r) => { const xs = r.polygon.outer.map((p) => p[0]), ys = r.polygon.outer.map((p) => -p[1]), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, on = r.id === room, words = r.size[0] < r.name.length * 0.2 ? r.name.split(" ") : [r.name], fs = Math.min(0.36, Math.max(0.17, (r.size[0] / Math.max(...words.map((w) => w.length), 6)) * 1.5));
          return <g key={r.id} role="button" tabIndex={0} aria-pressed={on} aria-label={`${r.name}, ${num(r.area)} metros quadrados`} className="group cursor-pointer outline-none" onClick={() => !drag.current?.moved && select(on ? null : r.id)} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), select(on ? null : r.id))}>
            <path d={path(r.polygon)} fillRule="evenodd" className={`transition-colors ${on ? "fill-[#0071e3]" : "fill-[#2c2c2e] group-hover:fill-[#3a3a3c] "} group-focus-visible:[stroke-width:.28] ${on ? "group-focus-visible:stroke-white" : "group-focus-visible:stroke-[#7ab8ff]"}`} />
            <text x={cx} y={cy - ((words.length - 1) * fs) / 2} textAnchor="middle" fontSize={fs} fill={on ? "#fff" : "#f5f5f7"} className="pointer-events-none">{words.map((w, i) => <tspan key={i} x={cx} dy={i ? fs * 1.1 : 0}>{w}</tspan>)}<tspan x={cx} dy={fs * 1.25} fontSize={fs * 0.85} fill={on ? "#e3efff" : "#aeaeb2"}>{num(r.area)} m²</tspan></text></g>; })}
        {l.walls.map((p, i) => <path key={i} d={path(p)} fillRule="evenodd" fill="#e5e5ea" className="pointer-events-none" />)}
        <g className="pointer-events-none" fill="none">
          {scene.stairs.filter((s) => s.from === level || s.to === level).map((s) => { const dx = s.end[0] - s.start[0], dy = s.end[1] - s.start[1], L = Math.hypot(dx, dy), n = Math.max(2, Math.round(L / 0.28)), nx = ((-dy / L) * s.width) / 2, ny = ((dx / L) * s.width) / 2; return <g key={s.id} stroke="#8e8e93" strokeWidth="0.02">{Array.from({ length: n + 1 }, (_, i) => { const x = s.start[0] + (dx * i) / n, y = s.start[1] + (dy * i) / n; return <path key={i} d={`M${x + nx} ${-(y + ny)}L${x - nx} ${-(y - ny)}`} />; })}<path d={`M${s.start[0]} ${-s.start[1]}L${s.end[0]} ${-s.end[1]}`} /></g>; })}
          {scene.windows.filter((w) => w.level === level).map((w) => { const c = (Math.cos(w.angle) * w.width) / 2, s = (Math.sin(w.angle) * w.width) / 2; return <path key={w.id} d={`M${w.x - c} ${-(w.y - s)}L${w.x + c} ${-(w.y + s)}`} stroke="#64b5ff" strokeWidth={Math.max(0.05, w.thickness * 0.45)} />; })}
          {scene.doors.filter((d) => d.level === level).map((d) => { const g = d.hinge === "start" ? 1 : -1, u = [Math.cos(d.angle) * g, Math.sin(d.angle) * g], n = [-Math.sin(d.angle) * d.swing, Math.cos(d.angle) * d.swing], h = [d.x - (u[0] * d.width) / 2, d.y - (u[1] * d.width) / 2], w = d.width; if (d.type === "sliding") return <path key={d.id} d={`M${h[0]} ${-h[1]}L${h[0] + u[0] * w} ${-(h[1] + u[1] * w)}`} stroke="#64b5ff" strokeWidth="0.05" />; return <path key={d.id} d={`M${h[0]} ${-h[1]}L${h[0] + n[0] * w} ${-(h[1] + n[1] * w)}A${w} ${w} 0 0 ${g * d.swing > 0 ? 1 : 0} ${h[0] + u[0] * w} ${-(h[1] + u[1] * w)}`} stroke="#e5e5ea" strokeWidth="0.025" />; })}
        </g>
        {box && sel && <g className="pointer-events-none" stroke="#64b5ff" strokeWidth="0.03" fill="#f5f5f7"><path d={`M${box.x0} ${home.y + 0.95}V${home.y + 0.65}M${box.x0} ${home.y + 0.8}H${box.x1}M${box.x1} ${home.y + 0.95}V${home.y + 0.65}M${home.x + 0.65} ${box.y0}H${home.x + 0.95}M${home.x + 0.8} ${box.y0}V${box.y1}M${home.x + 0.65} ${box.y1}H${home.x + 0.95}`} /><text stroke="none" x={(box.x0 + box.x1) / 2} y={home.y + 0.55} fontSize="0.38" textAnchor="middle">{num(sel.size[0])} m</text><text stroke="none" fontSize="0.38" textAnchor="middle" transform={`translate(${home.x + 0.55} ${(box.y0 + box.y1) / 2}) rotate(-90)`}>{num(sel.size[1])} m</text></g>}
      </svg>
      <Glass className="!absolute right-4 top-44 grid rounded-full p-1 lg:bottom-16 lg:left-1/2 lg:right-auto lg:top-auto lg:-translate-x-1/2 lg:grid-flow-col"><button className="icon-btn text-2xl font-light" aria-label="Aproximar" onClick={() => zoom(0.75)}>+</button><button className="icon-btn text-2xl font-light" aria-label="Afastar" onClick={() => zoom(1.33)}>−</button><button className="icon-btn text-[13px] font-medium" onClick={() => setV(home)}>Tudo</button></Glass>
    </div>
  );
}
