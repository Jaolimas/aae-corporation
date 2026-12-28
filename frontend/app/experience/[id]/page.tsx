"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { Group } from "three";
import { Glass } from "@/components/glass";
import { Icon, type IconName } from "@/components/icon";
import { Session } from "@/components/session";
import { Failure } from "@/components/ui";
import { Finishes, Swatch } from "@/components/vis/finishes";
import { loading } from "@/components/vis/loading";
import { Plan } from "@/components/vis/plan";
import { useVis, type Time, type View } from "@/components/vis/store";
import { useApi } from "@/lib/api";
import { num, plural } from "@/lib/format";
import type { Level, Scene } from "@/lib/scene";

const World = dynamic(() => import("@/components/vis/world"), { ssr: false });
const VIEWS: [View, string][] = [["plan", "Planta"], ["model", "Modelo 3D"], ["walk", "Passeio"]];
const TIMES: [Time, string][] = [["day", "Dia"], ["sunset", "Pôr do sol"], ["night", "Noite"]];
type Tab = "finishes" | "look" | "controls";
const TABS: [Tab, string][] = [["finishes", "Materiais"], ["look", "Estilo e luz"], ["controls", "Controles"]];

function Choice<T extends string>({ items, value, onChange, label }: { items: [T, string][]; value: T; onChange: (v: T) => void; label: string }) {
  return <div role="group" aria-label={label} className="seg">{items.map(([k, n]) => <button key={k} aria-pressed={k === value} onClick={() => onChange(k)}>{n}</button>)}</div>;
}
function Switch({ label, on, onChange }: { label: string; on: boolean; onChange: () => void }) {
  return <button role="switch" aria-checked={on} onClick={onChange} className="flex min-h-12 w-full items-center justify-between gap-4 py-1.5 text-left text-[15px]"><span>{label}</span><span aria-hidden className="switch"><i /></span></button>;
}

function Rooms({ scene, done }: { scene: Scene; done?: () => void }) {
  const { room, select, view, level, set, enter } = useVis(), walk = view === "walk", at = scene.rooms.find((r) => r.id === room)?.level;
  return <div className="space-y-5">{scene.levels.map((l) => { const on = walk ? at === l.id : level === l.id; return <div key={l.id}><button onClick={() => (walk ? enter(l.id) : set({ level: l.id, room: null }))} aria-pressed={on} className={`mb-1 min-h-11 px-2 text-lg font-semibold tracking-tight ${on ? "" : "text-muted"}`}>{l.name}</button>
    <ul>{scene.rooms.filter((r) => r.level === l.id).map((r) => <li key={r.id}><button disabled={walk && !r.spawn} aria-pressed={room === r.id} onClick={() => { select(r.id); done?.(); }} className={`flex min-h-11 w-full items-center justify-between gap-3 rounded-md px-2.5 text-left text-[15px] transition-colors disabled:opacity-40 ${room === r.id ? "bg-white/90 text-[#1d1d1f]" : "hover:bg-white/10"}`}><span>{r.name}</span><span className={`shrink-0 text-[13px] tabular-nums ${room === r.id ? "" : "text-muted"}`}>{num(r.area)} m²</span></button></li>)}</ul></div>; })}</div>;
}

function Atmosphere({ scene }: { scene: Scene }) {
  const { style, time, set } = useVis(), s = scene.styles[style];
  return <div className="space-y-7"><div><h2 className="mb-3">Estilo</h2><ul className="-mx-2 space-y-1">{Object.entries(scene.styles).map(([k, v]) => <li key={k}><button aria-pressed={k === style} disabled={v.status !== "ready"} onClick={() => set({ style: k })} className={`flex w-full items-center gap-3 rounded-lg p-2 text-left text-[15px] font-medium transition-colors disabled:opacity-50 ${k === style ? "bg-white/90 text-[#1d1d1f]" : "hover:bg-white/10"}`}><span aria-hidden className="flex -space-x-2.5">{["floor", "accent", "fabric2"].map((m) => v.materials?.[m] ? <Swatch key={m} m={v.materials[m]} className="size-9 rounded-full ring-2 ring-white/80" /> : <i key={m} className="size-9 rounded-full bg-white/20" />)}</span>{v.name}</button></li>)}</ul><p className="mt-3 text-sm text-muted">{scene.styles["signature-residence"].status !== "ready" && style !== "signature-residence" ? `${s.description} A Signature Residence é liberada com a paleta do cliente no briefing.` : s.description}</p></div>
    <div><h2 className="mb-3">Luz natural</h2><Choice label="Luz natural" items={TIMES} value={time} onChange={(t) => set({ time: t })} /><p className="mt-3 text-sm text-muted">{time === "night" ? "À noite acendem só as luminárias que existem no modelo." : scene.sun.computed ? "Sol calculado pela localização do projeto, no equinócio de março." : "Luz ilustrativa: o modelo não informa localização e norte."}</p></div></div>;
}

function Controls({ scene }: { scene: Scene }) {
  const { room, on, open, toggle, flip, furniture, roof, view, set, level } = useVis(), r = scene.rooms.find((x) => x.id === room), lv = r?.level ?? level;
  const near = (x: number, y: number) => !r || r.polygon.outer.some((_, i, a) => { const p = a[i], q = a[(i + 1) % a.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, t = Math.max(0, Math.min(1, ((x - p[0]) * (q[0] - p[0]) + (y - p[1]) * (q[1] - p[1])) / (L * L))); return Math.hypot(p[0] + t * (q[0] - p[0]) - x, p[1] + t * (q[1] - p[1]) - y) < 0.35; });
  const dev = scene.devices.filter((d) => d.level === lv && (!r || r.devices.includes(d.id))), doors = scene.doors.filter((d) => d.level === lv && near(d.x, d.y)), cov = scene.coverings.filter((c) => c.level === lv && near(c.x, c.y)), lights = scene.devices.filter((d) => d.kind === "light"), all = lights.some((d) => on[d.id]);
  const act = dev.filter((d) => d.kind === "light" || d.kind === "fireplace"), info = dev.filter((d) => !act.includes(d));
  return <div className="space-y-5"><div><h2 className="mb-1">{r ? r.name : scene.levels.find((l) => l.id === lv)!.name}</h2>{r && <p className="mb-2 text-sm text-muted">{num(r.size[0])} × {num(r.size[1])} m, pé-direito de {num(r.height)} m</p>}
    {act.map((d) => <Switch key={d.id} label={d.name} on={!!on[d.id]} onChange={() => toggle(d.id)} />)}{doors.map((d) => <Switch key={d.id} label={`${d.name}: ${open[d.id] ? "aberta" : "fechada"}`} on={!!open[d.id]} onChange={() => flip(d.id)} />)}{cov.map((c) => <Switch key={c.id} label={`${c.kind === "curtain" ? "Cortina" : "Persiana"}${cov.filter((x) => x.kind === c.kind).length > 1 ? ` ${cov.filter((x) => x.kind === c.kind).indexOf(c) + 1}` : ""}: ${open[c.id] ? "aberta" : "fechada"}`} on={!!open[c.id]} onChange={() => flip(c.id)} />)}
    {info.map((d) => <p key={d.id} className="py-1.5 text-sm text-muted">{d.name}</p>)}{!act.length && !doors.length && !cov.length && !info.length && <p className="text-sm text-muted">O modelo não traz itens controláveis aqui.</p>}</div>
    <div className="rounded-lg bg-white/10 px-4 py-1.5">{lights.length > 0 && <Switch label="Todas as luzes" on={all} onChange={() => set({ on: { ...on, ...Object.fromEntries(lights.map((d) => [d.id, !all])) } })} />}{view === "model" && <Switch label="Cobertura" on={roof} onChange={() => set({ roof: !roof, room: null, level: scene.levels.at(-1)!.id, preset: { id: "iso", n: useVis.getState().preset.n + 1 } })} />}{scene.staging.length > 0 && <Switch label="Mobiliário ilustrativo" on={furniture} onChange={() => set({ furniture: !furniture })} />}</div></div>;
}

/** Desenho do andar, para a pessoa reconhecer onde vai entrar. */
function Mini({ scene, l }: { scene: Scene; l: Level }) {
  const [a, b] = scene.bounds, d = (r: { outer: number[][]; holes: number[][][] }) => [r.outer, ...r.holes].map((q) => "M" + q.map(([x, y]) => `${x} ${-y}`).join("L") + "Z").join("");
  return <svg aria-hidden viewBox={`${a[0] - 0.5} ${a[2] - 0.5} ${b[0] - a[0] + 1} ${b[2] - a[2] + 1}`} className="h-32 w-full sm:h-40">{scene.rooms.filter((r) => r.level === l.id).map((r) => <path key={r.id} d={d(r.polygon)} fill="rgb(255 255 255 / .16)" />)}{l.walls.map((r, i) => <path key={i} d={d(r)} fillRule="evenodd" fill="#fff" />)}</svg>;
}
/** Antes de entrar numa casa com mais de um andar, a pessoa escolhe por onde começa. */
function Floors({ scene, close }: { scene: Scene; close: () => void }) {
  const enter = useVis((s) => s.enter), ref = useRef<HTMLDialogElement>(null), list = walkable(scene), shut = () => ref.current?.close(); // fechar pelo próprio diálogo devolve o foco a quem o abriu
  useEffect(() => { ref.current?.showModal(); }, []);
  return <dialog ref={ref} aria-labelledby="andar" onClose={close} onClick={(e) => e.target === e.currentTarget && shut()} className="on-scene pop m-auto w-[calc(100%-1.5rem)] max-w-3xl overflow-visible bg-transparent text-ink"><Glass className="rounded-3xl p-5 sm:p-8"><div className="mb-6 flex items-start justify-between gap-4"><div><h2 id="andar" className="text-2xl sm:text-3xl">Por qual andar você quer começar?</h2><p className="mt-2 text-muted">Dentro da casa, use a escada ou troque de andar quando quiser.</p></div><button className="icon-btn -mr-1 -mt-1 bg-white/12" aria-label="Fechar" onClick={shut}><Icon name="close" size={18} /></button></div>
    <div className="grid gap-3 sm:grid-cols-2">{list.map((l) => { const rs = scene.rooms.filter((r) => r.level === l.id); return <button key={l.id} aria-label={`Entrar pelo andar ${l.name}`} onClick={() => { enter(l.id); shut(); }} className="group rounded-xl bg-white/10 p-4 text-left transition-colors hover:bg-white/20"><Mini scene={scene} l={l} /><span className="mt-4 flex items-center justify-between gap-3"><span><span className="block text-xl font-semibold tracking-tight">{l.name}</span><span className="block text-sm text-muted">{plural(rs.length, "ambiente", "ambientes")}, {num(rs.reduce((t, r) => t + r.area, 0), 0)} m²</span></span><span aria-hidden className="grid size-10 place-items-center rounded-full bg-white text-[#1d1d1f] transition-transform group-hover:translate-x-1"><Icon name="chevron" size={18} /></span></span></button>; })}</div></Glass></dialog>;
}
const walkable = (s: Scene) => s.levels.filter((l) => s.rooms.some((r) => r.level === l.id && r.spawn));

function Stick({ fine }: { fine: boolean }) {
  const set = useVis((s) => s.set), [k, setK] = useState({ x: 0, y: 0 }), id = useRef<number | null>(null), R = 40;
  const go = (e: React.PointerEvent<HTMLElement>) => { const b = e.currentTarget.getBoundingClientRect(); let x = (e.clientX - b.left - b.width / 2) / R, y = (e.clientY - b.top - b.height / 2) / R; const n = Math.max(1, Math.hypot(x, y)); x /= n; y /= n; setK({ x, y }); set({ stick: { x, y: -y } }); }, end = () => { id.current = null; setK({ x: 0, y: 0 }); set({ stick: { x: 0, y: 0 } }); };
  return <Glass aria-label="Controle de movimento" role="group" className={`!absolute bottom-24 left-5 z-10 grid size-28 touch-none place-items-center rounded-full ${fine ? "lg:hidden" : "lg:left-72"}`} onPointerDown={(e) => { id.current = e.pointerId; e.currentTarget.setPointerCapture(e.pointerId); go(e); }} onPointerMove={(e) => id.current === e.pointerId && go(e)} onPointerUp={end} onPointerCancel={end}><i className="size-12 rounded-full bg-white/90 shadow-lg" style={{ transform: `translate(${k.x * R}px,${k.y * R}px)` }} /></Glass>;
}

/** Ensina os gestos na entrada e sai do caminho. */
function Hint({ fine }: { fine: boolean }) {
  const [on, set] = useState(true); useEffect(() => { const t = setTimeout(() => set(false), 12000); return () => clearTimeout(t); }, []);
  return on ? <Glass className="pop pointer-events-none !absolute left-1/2 top-52 z-10 w-max max-w-[92vw] -translate-x-1/2 rounded-full px-5 py-2.5 text-center text-sm lg:top-24">{fine ? "Arraste para olhar, WASD para andar" : "Arraste para olhar, use o direcional para andar"}<br />Toque numa superfície para ver o material</Glass> : null;
}

/** O que a pessoa tocou durante o passeio. */
function Probe({ scene }: { scene: Scene }) {
  const { probe, style, set } = useVis(), m = probe ? scene.styles[style].materials?.[probe] : null;
  useEffect(() => { if (!probe) return; const t = setTimeout(() => set({ probe: null }), 9000); return () => clearTimeout(t); }, [probe, set]);
  return m && probe ? <Glass key={probe} role="status" className="pop pointer-events-auto flex max-w-[92vw] items-center gap-3.5 rounded-2xl p-2.5 pr-5"><Swatch m={m} className="size-16 shrink-0 rounded-lg" /><span><span className="block text-[13px] text-muted">{scene.material_roles?.[probe] ?? "Material"}</span><span className="block text-lg font-semibold leading-tight tracking-tight">{m.label}</span><span className="block text-sm text-muted">{m.finish}</span></span></Glass> : null;
}

/** Só some quando fotos, modelo e luz estão prontos: ninguém vê a casa pela metade. */
function useReady(gltf: boolean) {
  const [photos, setPhotos] = useState(0), [ok, setOk] = useState(false);
  useEffect(() => { const f = () => setPhotos(loading.total ? 1 - loading.left / loading.total : 0); loading.listeners.add(f); return () => { loading.listeners.delete(f); }; }, []);
  useEffect(() => { if (!gltf || ok) return; const s = performance.now(), t = setInterval(() => { if ((loading.total > 0 && loading.left === 0 && performance.now() - s > 600) || performance.now() - s > 20000) setOk(true); }, 150); return () => clearInterval(t); }, [gltf, ok]);
  return { photos, ok };
}

function Viewer({ id }: { id: string }) {
  const { data: e, error } = useApi<any>(`/experiences/${id}`), { data: scene, error: bad } = useApi<Scene>(`/experiences/${id}/scene`, { revalidateOnFocus: false, revalidateIfStale: false });
  const s = useVis(), [gltf, setGltf] = useState<Group | null>(null), [pct, setPct] = useState(0), [fail, setFail] = useState(""), [clean, setClean] = useState(false), [tab, setTab] = useState<Tab>("finishes"), [sheet, setSheet] = useState<"" | "rooms" | Tab>(""), [ask, setAsk] = useState(false), ready = !!scene && s.scene === scene, booted = useRef(""), { photos, ok } = useReady(!!gltf);
  useEffect(() => { if (scene && booted.current !== id) { booted.current = id; s.init(scene); } }, [scene, id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    let live = true;
    const c = document.createElement("canvas"), gl = c.getContext("webgl2");
    if (!gl) { setFail("Este navegador não oferece WebGL 2. A planta interativa continua disponível."); useVis.setState({ view: "plan" }); return; }
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    import("three/examples/jsm/loaders/GLTFLoader.js").then(({ GLTFLoader }) => new GLTFLoader().load(`/api/experiences/${id}/model.glb`, (g) => live && setGltf(g.scene), (p) => live && p.total && setPct(p.loaded / p.total), () => live && setFail("Não foi possível carregar o modelo 3D. A planta continua disponível.")));
    return () => { live = false; };
  }, [id]);
  useEffect(() => { if (e) document.title = `${e.project} | AAE Corporation`; }, [e]);
  useEffect(() => { if (s.probe) setTab("finishes"); }, [s.probe]);
  useEffect(() => { if (!sheet) return; const k = (x: KeyboardEvent) => { if (x.key === "Escape") { x.stopImmediatePropagation(); setSheet(""); } }; addEventListener("keydown", k, true); return () => removeEventListener("keydown", k, true); }, [sheet]); // o primeiro Esc fecha a folha, não o passeio
  if (error || bad) return <main className="p-10"><Failure error={error ?? bad} /><Link className="btn mt-6" href="/visualization">Voltar para Visualização</Link></main>;
  const door = scene?.doors.find((d) => d.id === s.door), fine = typeof matchMedia !== "undefined" && matchMedia("(pointer: fine)").matches, walk = s.view === "walk", floors = ready ? walkable(scene) : [], floor = scene?.rooms.find((r) => r.id === s.room)?.level ?? "", three = s.view !== "plan", tabs = TABS.filter(([k]) => three || k !== "look"), cur = tabs.some(([k]) => k === tab) ? tab : "finishes";
  const go = (v: View) => { if (fail && v !== "plan") return; if (v === "plan" && sheet === "look") setSheet(""); if (v === "walk" && !walk && floors.length > 1) return setAsk(true); s.setView(v); };
  const body = (k: "rooms" | Tab, done?: () => void) => k === "rooms" ? <Rooms scene={scene!} done={done} /> : k === "finishes" ? <Finishes scene={scene!} /> : k === "look" ? <Atmosphere scene={scene!} /> : <Controls scene={scene!} />;
  const wait = three && !fail && (!gltf || !ok), entering = walk && !wait && s.lit < 0.34;
  return (
    <main className="on-scene fixed inset-0 overflow-hidden bg-[#0d0f12] text-ink">
      <h1 className="sr-only">{e?.project ?? "Experiência"}</h1>
      {ready && gltf && <div className={`absolute inset-0 transition-[filter,scale] duration-1000 ${three ? "" : "invisible"} ${entering ? "scale-105 blur-2xl brightness-125" : ""}`}><World scene={scene} gltf={gltf} /></div>}
      {ready && !three && <Plan scene={scene} />}
      <div role="status" className={`absolute inset-0 z-10 grid place-items-center transition-opacity duration-700 ${wait ? "bg-[#0d0f12]" : entering ? "" : "pointer-events-none opacity-0"}`}>{(wait || entering) && <div className="w-64 text-center"><p className="mb-5 text-2xl font-semibold tracking-tight">{wait ? "Montando a residência" : "Entrando na casa"}</p><div className="h-1.5 overflow-hidden rounded-full bg-white/20"><div className="h-full rounded-full bg-white transition-[width] duration-300" style={{ width: `${Math.round(100 * (wait ? pct * 0.4 + photos * 0.6 : Math.min(1, s.lit * 3)))}%` }} /></div></div>}</div>
      <header className="absolute inset-x-0 top-0 z-20 flex flex-wrap items-center justify-between gap-3 p-3 lg:p-5">
        <Link href={e ? `/projects/${e.project_id}?tab=experience` : "/visualization"} aria-label={`Voltar a ${e?.project ?? "projeto"}`} className="min-w-0 max-w-[70vw] lg:max-w-72"><Glass className="flex min-h-12 items-center gap-2 rounded-full pl-3 pr-5 font-medium"><Icon name="back" size={20} /><span className="truncate">{e?.project ?? "Projeto"}</span></Glass></Link>
        {ready && <Glass className="flex rounded-full p-0.5"><button className="icon-btn" aria-label={clean ? "Mostrar painéis" : "Ocultar painéis"} aria-pressed={clean} onClick={() => { setClean(!clean); setSheet(""); }}><Icon name="eye" /></button><button className="icon-btn max-sm:hidden" aria-label="Tela cheia" onClick={() => { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => {}); }}><Icon name="full" size={20} /></button></Glass>}
        {ready && !clean && <Glass className="w-full rounded-full p-1 sm:w-auto lg:!absolute lg:left-1/2 lg:-translate-x-1/2 [&_.seg]:bg-transparent [&_.seg]:p-0"><Choice label="Modo de visualização" items={VIEWS} value={s.view} onChange={go} /></Glass>}
      </header>
      {fail && <p role="alert" className="note absolute left-1/2 top-32 z-20 w-max max-w-[90vw] -translate-x-1/2 !bg-[#3a2a12]">{fail}</p>}
      {ready && <>
        {!clean && <><Glass as="aside" aria-label="Ambientes" className="!absolute left-5 top-24 z-10 hidden max-h-[calc(100%-10rem)] w-64 flex-col overflow-hidden rounded-2xl lg:flex"><div className="scroll-soft overflow-y-auto p-4">{body("rooms")}</div></Glass>
          <Glass as="aside" aria-label="Ambientação e controles" className="!absolute right-5 top-24 z-10 hidden max-h-[calc(100%-10rem)] w-80 flex-col overflow-hidden rounded-2xl lg:flex"><div className="p-3 pb-0 [&_.seg>button]:px-2"><Choice label="Painel" items={tabs} value={cur} onChange={setTab} /></div><div className="scroll-soft overflow-y-auto p-5">{body(cur)}</div></Glass></>}
        <div className="pointer-events-none absolute inset-x-0 bottom-24 z-10 flex flex-col items-center gap-3 px-3 lg:bottom-14 lg:px-[23rem]">
          {walk && <Probe scene={scene} />}
          {walk && door && <button className="btn btn-main pointer-events-auto max-lg:ml-32" onClick={() => s.flip(door.id)}>{s.open[door.id] ? "Fechar" : "Abrir"} {door.name.toLowerCase()}{fine && " (E)"}</button>}
          <div className="flex flex-wrap items-center justify-center gap-2 max-lg:pl-32">
            {walk && floors.length > 1 && <Glass className="pointer-events-auto rounded-full p-1 [&_.seg]:bg-transparent [&_.seg]:p-0"><Choice label="Andar do passeio" items={floors.map((l) => [l.id, l.name] as [string, string])} value={floor} onChange={(l) => s.enter(l)} /></Glass>}
            {walk && <Glass className="rounded-full px-5 py-2.5 text-[15px]"><p aria-live="polite"><strong className="font-semibold">{s.here}</strong></p></Glass>}
            {s.view === "model" && gltf && !clean && <Glass className="pointer-events-auto hidden gap-1 rounded-full p-1 lg:flex"><button className="btn btn-sm !bg-transparent hover:!bg-white/15" onClick={() => s.set({ preset: { id: "iso", n: s.preset.n + 1 }, room: null })}>Fachada</button><button className="btn btn-sm !bg-transparent hover:!bg-white/15" onClick={() => s.set({ preset: { id: "top", n: s.preset.n + 1 }, room: null })}>De cima</button></Glass>}
          </div>
        </div>
        {walk && <Stick fine={fine} />}{walk && <Hint fine={fine} />}
        {!clean && <div className="absolute inset-x-3 bottom-3 z-20 lg:hidden">{sheet && <Glass className="pop mb-2 flex max-h-[52dvh] flex-col overflow-hidden rounded-2xl"><div className="overflow-y-auto p-5">{body(sheet, () => setSheet(""))}</div></Glass>}
          <Glass as="nav" aria-label="Painéis" className="grid grid-cols-4 rounded-full p-1.5 text-[11px] font-medium">{([["rooms", "Ambientes", "rooms"], ["finishes", "Materiais", "palette"], ["look", "Estilo e luz", "sun"], ["controls", "Controles", "sliders"]] as ["rooms" | Tab, string, IconName][]).map(([k, n, i]) => <button key={k} aria-expanded={sheet === k} disabled={k === "look" && !three} className={`flex flex-col items-center gap-0.5 rounded-full py-1.5 disabled:opacity-40 ${sheet === k ? "bg-white/90 text-[#1d1d1f]" : ""}`} onClick={() => setSheet(sheet === k ? "" : k)}><Icon name={i} />{n}</button>)}</Glass></div>}
        <p className={`pointer-events-none absolute z-10 text-xs leading-snug text-white max-lg:inset-x-4 max-lg:top-32 lg:inset-x-6 lg:bottom-4 lg:text-center ${sheet || (walk && clean) ? "max-lg:hidden" : ""}`}><span className="inline-block rounded-xl bg-black/60 px-3 py-1">{scene.demo && "Projeto de demonstração com dados fictícios. "}{scene.notice} O mobiliário e o jardim são ilustrativos.</span></p>
        {ask && <Floors scene={scene} close={() => setAsk(false)} />}
      </>}
    </main>
  );
}

export default function Experience() { const { id } = useParams<{ id: string }>(); return <Session><Viewer key={id} id={id} /></Session>; }
