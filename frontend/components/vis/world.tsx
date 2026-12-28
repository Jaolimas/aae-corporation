"use client";
import { Canvas, useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { EYE, isStacked, move, nearDoor, vantage, type Spot } from "@/lib/walk";
import { elementRole, floorRole, roomAt, type Covering, type Device, type Door, type Scene } from "@/lib/scene";
import { Furniture, Scan } from "./furniture";
import { Lighting } from "./light";
import { applyUV, disposePhotos, patch, plain, surface } from "./materials";
import { loading } from "./loading";
import { Post } from "./post";
import { Clock, Garden, isLow, Sky, water } from "./scenery";
import { useVis } from "./store";

const ease = (a: number, b: number, dt: number, k = 5) => (Math.abs(b - a) < 0.001 ? b : a + (b - a) * (1 - Math.exp(-k * dt)));
const levelOf = (s: Scene, id: string) => s.levels.find((l) => l.id === id)!;

type Mats = Record<string, THREE.MeshStandardMaterial>;
const OUTSIDE = new Set(["wall_ext", "floor_ext", "roof"]), DOUBLE = new Set(["floor", "floor_wet", "ceiling", "curtain"]);
function useMats(scene: Scene, style: string): Mats {
  const mats = useMemo(() => {
    const m = (scene.styles[style]?.materials ?? Object.values(scene.styles).find((s) => s.materials)!.materials)!;
    const o: Mats = Object.fromEntries(Object.entries(m).map(([k, v]) => [k, surface(v, { outside: OUTSIDE.has(k), double: DOUBLE.has(k), translucent: k === "curtain", bump: k === "rug" ? 1.4 : undefined })]));
    o.slab = surface(m.wall_ext ?? m.wall); o.white = surface(plain("#e6e4de", 0.2)); o.art = surface({ ...(m.accent.texture && m.accent.kind !== "wood" ? m.accent : { ...m.stone, texture: "travertine_vein", tint: false }), tile: null, roughness: 0.6 });
    o.trim = surface(plain("#ece9e2", 0.45)); o.hob = surface(plain("#0b0b0d", 0.06)); o.water = water();
    const glass = new THREE.MeshStandardMaterial({ color: "#20302e", roughness: 0.02, metalness: 0.1, transparent: true, opacity: 0.09, depthWrite: false, side: THREE.DoubleSide }); o.glass = patch(glass, { outside: true, clear: true });
    for (const [k, v] of Object.entries(o)) { if (!DOUBLE.has(k) && k !== "glass") v.shadowSide = THREE.FrontSide; v.userData.inside = !OUTSIDE.has(k) && k !== "water" && k !== "glass"; } return o;
  }, [scene, style]);
  useEffect(() => () => Object.values(mats).forEach((m) => m.dispose()), [mats]);
  return mats;
}

const BY_CAT: Record<string, string> = { wall_int: "wall", wall_ext: "wall_ext", slab: "slab", terrace: "floor_ext", stairs: "wood", roof: "roof", glass: "glass", railing: "glass", frame: "frame", structure: "metal", water: "water", mep: "metal", ceiling: "ceiling" };

function House({ scene, gltf, mats }: { scene: Scene; gltf: THREE.Group; mats: Mats }) {
  const { view, level, roof } = useVis(), split = !!scene.nodes.find((n) => n.kind !== undefined);
  const own = useMemo(() => new Map(scene.nodes.filter((n) => n.color).map((n) => [n.node, surface(plain(n.color!, 0.7))])), [scene]);
  const meshes = useMemo(() => { const out: { m: THREE.Mesh; n: Scene["nodes"][number] }[] = []; for (const n of scene.nodes) gltf.getObjectByName(n.node)?.traverse((o) => { if ((o as THREE.Mesh).isMesh) out.push({ m: o as THREE.Mesh, n }); }); return out; }, [scene, gltf]);
  useEffect(() => {
    const type = new Map(scene.rooms.map((r) => [r.id, r.type]));
    for (const { m, n } of meshes) {
      const role = n.category === "floor" ? floorRole(type.get(n.room!)) : n.category === "element" ? (n.island || elementRole(n) !== "stone" ? elementRole(n) : "wood") : n.category === "wall_ext" && !split ? "wall" : (BY_CAT[n.category] ?? "wall");
      const base = n.category === "slab" && n.level === scene.levels[0].id;
      if (!m.geometry.attributes.uv) applyUV(m.geometry, n.category === "element" && (elementRole(n) !== "stone") ? 1 : undefined);
      if (!m.geometry.attributes.normal) m.geometry.computeVertexNormals();
      m.material = own.get(n.node) ?? (base ? mats.wall_ext : null) ?? mats[role] ?? mats.wall; m.castShadow = !["glass", "water", "floor"].includes(n.category) && role !== "glass"; m.receiveShadow = role !== "glass";
    }
  }, [meshes, mats, own, scene, split]);
  useEffect(() => {
    const top = scene.levels.findIndex((l) => l.id === level), last = scene.levels.length - 1, all = view === "walk" || (roof && top === last);
    for (const { m, n } of meshes) { const i = scene.levels.findIndex((l) => l.id === n.level); m.visible = all || (n.level !== "roof" && i <= top && !(n.category === "ceiling" && i === top)); }
  }, [meshes, view, level, roof, scene]);
  return <><primitive object={gltf} />{meshes.filter(({ n }) => n.category === "element" && !n.color && elementRole(n) === "stone").map(({ m, n }) => <Counter key={n.node} scene={scene} mesh={m} n={n} mats={mats} />)}</>;
}

/** Acabamento das bancadas: tampo de pedra, frentes de marcenaria e metais. Não muda o volume do projeto. */
function Counter({ scene, mesh, n, mats }: { scene: Scene; mesh: THREE.Mesh; n: Scene["nodes"][number]; mats: Mats }) {
  const shown = useShown(scene, n.level), room = scene.rooms.find((r) => r.id === n.room), wet = /bath|powder|wc|lavabo/.test(room?.type ?? "");
  const k = useMemo(() => {
    mesh.geometry.computeBoundingBox(); const b = mesh.geometry.boundingBox!, s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3()), alongX = s.x >= s.z, L = Math.max(s.x, s.z), D = Math.min(s.x, s.z), mid = room ? room.polygon.outer.reduce((a, p) => [a[0] + p[0] / room.polygon.outer.length, a[1] - p[1] / room.polygon.outer.length], [0, 0]) : [c.x, c.z], front = alongX ? Math.sign(mid[1] - c.z) || 1 : Math.sign(mid[0] - c.x) || 1, turn = alongX ? (front > 0 ? 0 : Math.PI) : front * Math.PI / 2;
    const uv = (g: THREE.BufferGeometry, x = 0) => applyUV(g.index ? g.toNonIndexed() : g, 0, [c.x + x, c.z]);
    return { b, s, c, L, D, turn, top: uv(new THREE.BoxGeometry(L + 0.02, 0.035, D + 0.02)), gap: Math.max(1, Math.round(L / 0.62)) };
  }, [mesh, room]);
  const sink = !n.island && (wet || room?.type === "kitchen" || room?.type === "gourmet"), hob = n.island && room?.type === "kitchen", sinks = wet && k.L > 2 ? [-0.25, 0.25] : [0];
  if (n.island) return <group visible={shown} position={[k.c.x, k.b.max.y, k.c.z]} rotation-y={k.turn}>{hob && <mesh material={mats.hob ?? mats.frame} position={[-k.L * 0.22, 0.003, 0]}><boxGeometry args={[0.78, 0.006, 0.5]} /></mesh>}<Scan id="ceramic_vase_01" h={0.2} at={[k.L * 0.26, 0, 0]} /><Scan id="ceramic_vase_04" h={0.32} at={[k.L * 0.34, 0, 0.1]} /></group>;
  return <group visible={shown} position={[k.c.x, k.b.max.y, k.c.z]} rotation-y={k.turn}>
    <mesh geometry={k.top} material={mats.stone} position-y={-0.0155} castShadow receiveShadow />
    {Array.from({ length: k.gap - 1 }, (_, i) => <mesh key={i} material={mats.frame} position={[-k.L / 2 + (k.L * (i + 1)) / k.gap, -k.s.y / 2, k.D / 2 + 0.0005]}><boxGeometry args={[0.004, k.s.y - 0.16, 0.002]} /></mesh>)}
    <mesh material={mats.frame} position={[0, -0.05, k.D / 2 + 0.0005]}><boxGeometry args={[k.L, 0.022, 0.002]} /></mesh><mesh material={mats.frame} position={[0, -k.s.y + 0.045, k.D / 2 + 0.0005]}><boxGeometry args={[k.L, 0.09, 0.002]} /></mesh>
    {sink && sinks.map((x) => <group key={x} position-x={x * k.L}>{wet ? <mesh material={mats.white} position-y={0.055} castShadow><cylinderGeometry args={[0.21, 0.17, 0.11, 40, 1, true]} /></mesh> : <mesh material={mats.metal} position={[0, 0.003, 0.02]}><boxGeometry args={[0.72, 0.004, 0.4]} /></mesh>}{wet && <mesh material={mats.white} position-y={0.03}><cylinderGeometry args={[0.18, 0.17, 0.05, 40]} /></mesh>}
      <mesh material={mats.metal} position={[0, 0.15, -k.D / 2 + 0.09]} castShadow><cylinderGeometry args={[0.012, 0.014, 0.3, 20]} /></mesh><mesh material={mats.metal} position={[0, 0.3, -k.D / 2 + 0.18]} rotation-x={Math.PI / 2} castShadow><cylinderGeometry args={[0.011, 0.011, 0.2, 20]} /></mesh></group>)}
  </group>;
}

const useShown = (scene: Scene, id: string) => useVis((s) => s.view === "walk" || scene.levels.findIndex((l) => l.id === id) <= scene.levels.findIndex((l) => l.id === s.level));

function DoorLeaf({ scene, d, mats }: { scene: Scene; d: Door; mats: Mats }) {
  const open = useVis((s) => !!s.open[d.id]), flip = useVis((s) => s.flip), shown = useShown(scene, d.level), a = useRef<THREE.Group>(null), b = useRef<THREE.Group>(null), t = useRef(0), sg = d.hinge === "start" ? 1 : -1, z = levelOf(scene, d.level).elevation;
  const slab = useMemo(() => applyUV(new THREE.BoxGeometry(d.width - 0.02, d.height - 0.02, 0.045).toNonIndexed(), 1, [d.x, d.y]), [d]);
  const stacked = isStacked(d), leaf = stacked ? d.width / 2 : d.width;
  useFrame((_, dt) => {
    t.current = ease(t.current, open ? 1 : 0, dt);
    if (!a.current) return;
    if (d.type === "hinged") a.current.rotation.y = sg * d.swing * t.current * 1.5;
    else if (stacked) b.current!.position.x = sg * (d.width * 0.25 - t.current * d.width * 0.5);
    else a.current.position.x = -sg * t.current * d.width * 0.97;
  });
  const tap = (e: ThreeEvent<MouseEvent>) => { if (e.delta > 6 || e.distance > (useVis.getState().view === "walk" ? 4 : 1e3)) return; e.stopPropagation(); flip(d.id); };
  const Glass = () => <><mesh material={mats.glass}><boxGeometry args={[leaf - 0.08, d.height - 0.1, 0.012]} /></mesh>{[-1, 1].map((s) => <mesh key={s} material={mats.frame} position-x={s * (leaf / 2 - 0.025)} castShadow><boxGeometry args={[0.05, d.height, 0.04]} /></mesh>)}{[-1, 1].map((s) => <mesh key={s} material={mats.frame} position-y={s * (d.height / 2 - 0.025)}><boxGeometry args={[leaf, 0.05, 0.04]} /></mesh>)}</>;
  return <group visible={shown} position={[d.x, z + d.height / 2 + 0.005, -d.y]} rotation-y={d.angle} onClick={tap}>
    {d.type === "hinged" ? <group ref={a} position-x={(-sg * d.width) / 2}><mesh geometry={slab} material={mats.door} position-x={(sg * d.width) / 2} castShadow receiveShadow />{[-1, 1].map((s) => <mesh key={s} material={mats.metal} position={[sg * (d.width - 0.09), -0.05, s * 0.05]}><boxGeometry args={[0.13, 0.02, 0.03]} /></mesh>)}</group>
      : stacked ? <><group ref={a} position={[-sg * d.width * 0.25, 0, 0.03]}><Glass /></group><group ref={b} position={[sg * d.width * 0.25, 0, -0.03]}><Glass /></group></>
        : <group ref={a} position-z={d.thickness / 2 + 0.03}><mesh geometry={slab} material={mats.door} castShadow receiveShadow /></group>}
  </group>;
}

function Cover({ scene, c, mats }: { scene: Scene; c: Covering; mats: Mats }) {
  const open = useVis((s) => !!s.open[c.id]), shown = useShown(scene, c.level), ref = useRef<THREE.Group>(null), t = useRef(1), z = levelOf(scene, c.level).elevation, curtain = c.kind === "curtain", W = c.width + (curtain ? 0.3 : 0), H = c.height + (curtain ? Math.min(c.sill, 0.1) + 0.1 : 0.06);
  const geo = useMemo(() => { if (!curtain) return new THREE.BoxGeometry(W, H, 0.012); const g = new THREE.PlaneGeometry(W / 2, H, 60, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin(((p.getX(i) + W / 4) / (W / 2)) * Math.PI * 2 * Math.max(4, Math.round(W * 3))) * 0.035); g.computeVertexNormals(); return g; }, [W, H, curtain]);
  useFrame((_, dt) => {
    t.current = ease(t.current, open ? 1 : 0, dt, 3.5);
    const k = 1 - 0.8 * t.current;
    ref.current?.children.forEach((m, i) => { if (curtain) { m.scale.x = k; m.position.x = (i ? 1 : -1) * (W / 2 - (W / 4) * k); } else { const v = 1 - 0.94 * t.current; m.scale.y = v; m.position.y = (H / 2) * (1 - v); } });
  });
  return <group visible={shown} position={[c.x - Math.sin(c.angle) * c.side * (c.thickness / 2 + 0.07), z + c.sill + c.height + 0.06 - H / 2, -(c.y + Math.cos(c.angle) * c.side * (c.thickness / 2 + 0.07))]} rotation-y={c.angle}><group ref={ref}>{(curtain ? [0, 1] : [0]).map((i) => <mesh key={i} geometry={geo} material={curtain ? mats.curtain : mats.fabric} castShadow receiveShadow />)}</group></group>;
}

function Fixture({ scene, d }: { scene: Scene; d: Device }) {
  const on = useVis((s) => !!s.on[d.id]), shown = useShown(scene, d.level), fire = useRef<THREE.Group>(null), z = d.position[2] + levelOf(scene, d.level).elevation;
  useFrame(({ clock }) => fire.current?.children.forEach((m, i) => { m.scale.y = 0.75 + 0.35 * Math.abs(Math.sin(clock.elapsedTime * (3 + i * 0.7) + i * 2)); }));
  if (d.kind === "light") return <mesh visible={shown} position={[d.position[0], z, -d.position[1]]}><cylinderGeometry args={[0.13, 0.13, 0.04, 40]} /><meshStandardMaterial color="#e9e7e2" roughness={0.5} emissive={on ? "#ffd9a8" : "#000"} emissiveIntensity={on ? 5 : 0} /></mesh>;
  return on ? <group ref={fire} visible={shown} position={[d.position[0], z - 0.2, -d.position[1]]}>{Array.from({ length: 7 }, (_, i) => <mesh key={i} position={[(i - 3) * 0.13, 0.14, 0]}><coneGeometry args={[0.075, 0.34 - Math.abs(i - 3) * 0.045, 7]} /><meshBasicMaterial color={i % 2 ? [3.2, 1.5, 0.45] : [3, 0.8, 0.2]} transparent opacity={0.85} depthWrite={false} /></mesh>)}</group> : null;
}

/** Contorno do ambiente escolhido: destaca sem cobrir o material do piso. */
function Highlight({ scene }: { scene: Scene }) {
  const { room, view } = useVis(), r = scene.rooms.find((x) => x.id === room);
  const geo = useMemo(() => { if (!r) return null; const g = [r.polygon.outer, ...r.polygon.holes].flatMap((ring) => ring.map((p, i) => { const q = ring[(i + 1) % ring.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]), x = new THREE.BoxGeometry(L + 0.07, 0.012, 0.07); x.rotateY(Math.atan2(q[1] - p[1], q[0] - p[0])); x.translate((p[0] + q[0]) / 2, 0, -(p[1] + q[1]) / 2); return x; })), m = mergeGeometries(g); g.forEach((x) => x.dispose()); return m; }, [r]);
  useEffect(() => () => geo?.dispose(), [geo]);
  return r && geo && view === "model" ? <mesh geometry={geo} position-y={levelOf(scene, r.level).elevation + 0.02}><meshBasicMaterial color="#0a84ff" /></mesh> : null;
}

/** Rodapé: arremate visual entre parede e piso, interrompido nas portas e nos vãos. */
function Skirting({ scene, mats }: { scene: Scene; mats: Mats }) {
  const parts = useMemo(() => scene.rooms.filter((r) => r.type !== "terrace" && !/bath/.test(r.type)).map((r) => {
    const g: THREE.BufferGeometry[] = [], z = levelOf(scene, r.level).elevation, gaps = [...scene.doors, ...(scene.passages ?? [])].filter((d) => d.level === r.level), low = scene.windows.filter((w) => w.level === r.level && (w.sill ?? 1) < 0.12);
    for (const ring of [r.polygon.outer, ...r.polygon.holes]) ring.forEach((p, i) => {
      const q = ring[(i + 1) % ring.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L < 0.12) return; const u = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
      const cuts = [...gaps, ...low].map((d) => ({ t: (d.x - p[0]) * u[0] + (d.y - p[1]) * u[1], o: Math.abs((d.x - p[0]) * u[1] - (d.y - p[1]) * u[0]), w: d.width / 2 + 0.02, k: d.thickness })).filter((c) => c.o < c.k / 2 + 0.08).map((c) => [c.t - c.w, c.t + c.w]).sort((a, b) => a[0] - b[0]);
      let at = 0; for (const [s, e] of [...cuts, [L, L]]) { const a = at, b = Math.min(L, s); if (b - a > 0.04) { const x = new THREE.BoxGeometry(b - a, 0.09, 0.028).toNonIndexed(); x.rotateY(Math.atan2(u[1], u[0])); x.translate(p[0] + u[0] * (a + b) / 2, z + 0.045, -(p[1] + u[1] * (a + b) / 2)); g.push(x); } at = Math.max(at, e); }
    });
    const m = g.length ? mergeGeometries(g) : null; g.forEach((x) => x.dispose()); return { m, level: r.level, id: r.id };
  }), [scene]);
  useEffect(() => () => parts.forEach((p) => p.m?.dispose()), [parts]);
  return <>{parts.map((p) => p.m && <Trim key={p.id} scene={scene} level={p.level} g={p.m} mat={mats.trim} />)}</>;
}
/** Soleiras: o piso do ambiente continua por baixo de portas e vãos. */
function Sills({ scene, mats }: { scene: Scene; mats: Mats }) {
  const parts = useMemo(() => [...scene.doors, ...(scene.passages ?? [])].flatMap((d) => {
    const hit = (a: number) => [1, -1].map((s) => roomAt(scene, d.level, d.x - Math.sin(a) * s * (d.thickness / 2 + 0.12), d.y + Math.cos(a) * s * (d.thickness / 2 + 0.12))), a = d.angle ?? [0, Math.PI / 2].find((x) => hit(x).every(Boolean)) ?? 0, rs = hit(a), r = rs.find((x) => x && !["terrace", "bath", "bathroom"].includes(x.type)) ?? rs.find(Boolean); if (!r) return [];
    const g = new THREE.BoxGeometry(d.width, 0.02, d.thickness + 0.01).toNonIndexed(); g.rotateY(a); g.translate(d.x, levelOf(scene, d.level).elevation - 0.006, -d.y); applyUV(g); return [{ id: d.id, level: d.level, g, role: floorRole(r.type) }];
  }), [scene]);
  useEffect(() => () => parts.forEach((p) => p.g.dispose()), [parts]);
  return <>{parts.map((p) => <Trim key={p.id} scene={scene} level={p.level} g={p.g} mat={mats[p.role]} />)}</>;
}
function Trim({ scene, level, g, mat }: { scene: Scene; level: string; g: THREE.BufferGeometry; mat: THREE.Material }) { return <mesh visible={useShown(scene, level)} geometry={g} material={mat} receiveShadow />; }

/** Sombras só são recalculadas quando algo muda, e a resolução cai se o aparelho não acompanhar. */
function Tuning({ onDpr }: { onDpr: (v: number) => void }) {
  const { gl, setDpr } = useThree(), until = useRef(0), acc = useRef({ t: 0, n: 0, dpr: 0 });
  useEffect(() => { gl.shadowMap.autoUpdate = false; until.current = performance.now() + 3000; return useVis.subscribe((s, p) => { if (s.open !== p.open || s.view !== p.view || s.level !== p.level || s.roof !== p.roof || s.time !== p.time || s.furniture !== p.furniture || s.style !== p.style) until.current = performance.now() + 2500; }); }, [gl]);
  useFrame((_, dt) => {
    if (loading.left) until.current = Math.max(until.current, performance.now() + 600);
    if (performance.now() < until.current) gl.shadowMap.needsUpdate = true;
    const a = acc.current; if (!a.dpr) a.dpr = gl.getPixelRatio(); if (dt > 0.5) return;
    if (loading.left || useVis.getState().lit < 1) { a.t = a.n = 0; return; } // preparar a luz é lento em qualquer aparelho: não conta
    a.t += dt; a.n++;
    if (a.t > 2.5) { const fps = a.n / a.t; if (fps < 28 && a.dpr > 0.7) { setDpr((a.dpr = Math.max(0.7, a.dpr * 0.8))); onDpr(a.dpr); } a.t = a.n = 0; }
  });
  return null;
}

function Orbit({ scene }: { scene: Scene }) {
  const { camera, gl } = useThree(), preset = useVis((s) => s.preset), ctl = useRef<OrbitControls | null>(null), goal = useRef<{ p: THREE.Vector3; t: THREE.Vector3 } | null>(null), first = useRef(true), [a, b] = scene.bounds;
  useEffect(() => {
    const cam = camera as THREE.PerspectiveCamera; cam.fov = 32; cam.rotation.order = "XYZ"; cam.updateProjectionMatrix();
    const c = new OrbitControls(cam, gl.domElement); Object.assign(c, { enableDamping: true, dampingFactor: 0.08, maxPolarAngle: Math.PI / 2 - 0.04, minDistance: 3, maxDistance: Math.hypot(b[0] - a[0], b[2] - a[2]) * 4 });
    const stop = () => { goal.current = null; }; c.addEventListener("start", stop); ctl.current = c; first.current = true;
    return () => { c.removeEventListener("start", stop); c.dispose(); ctl.current = null; };
  }, [camera, gl, a, b]);
  useEffect(() => {
    const cam = camera as THREE.PerspectiveCamera, st = useVis.getState(), r = preset.id === "room" ? scene.rooms.find((x) => x.id === st.room) : undefined, k = Math.max(1, 1.05 / cam.aspect);
    const t = r ? new THREE.Vector3(...((xs) => [xs[0], levelOf(scene, r.level).elevation + 0.6, -xs[1]])(["0", "1"].map((i) => { const v = r.polygon.outer.map((p) => p[+i]); return (Math.min(...v) + Math.max(...v)) / 2; }))) : new THREE.Vector3((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
    const R = (r ? Math.max(...r.size, 4) * 2.6 : Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) * 1.42) * k;
    const dir = preset.id === "top" ? new THREE.Vector3(0, 1, 0.001) : r ? new THREE.Vector3(0.45, 1.15, 0.75) : st.roof && st.level === scene.levels.at(-1)!.id ? new THREE.Vector3(0.62, 0.115, 1) : new THREE.Vector3(0.7, 0.95, 1);
    const p = t.clone().add(dir.normalize().multiplyScalar(R));
    if (first.current || matchMedia("(prefers-reduced-motion: reduce)").matches) { camera.position.copy(p); ctl.current!.target.copy(t); first.current = false; } else goal.current = { p, t };
  }, [preset, camera, scene, a, b]);
  useFrame((_, dt) => { const g = goal.current, c = ctl.current; if (!c) return; if (g) { const k = 1 - Math.exp(-4 * dt); const now = new THREE.Spherical().setFromVector3(camera.position.clone().sub(c.target)), end = new THREE.Spherical().setFromVector3(g.p.clone().sub(g.t)), turn = Math.atan2(Math.sin(end.theta - now.theta), Math.cos(end.theta - now.theta)); c.target.lerp(g.t, k); now.radius += (end.radius - now.radius) * k; now.phi += (end.phi - now.phi) * k; now.theta += turn * k; camera.position.setFromSpherical(now.makeSafe()).add(c.target); if (Math.abs(turn) < 0.002 && camera.position.distanceTo(g.p) < 0.03) goal.current = null; } c.update(); });
  return null;
}

const KEYS: Record<string, [number, number]> = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };
function Walk({ scene }: { scene: Scene }) {
  const { camera, gl } = useThree(), jump = useVis((s) => s.jump), at = useRef<Spot | null>(null), yaw = useRef(0), pitch = useRef(0), eye = useRef(0), down = useRef(new Set<string>()), clean = useRef("");
  useEffect(() => { const c = camera as THREE.PerspectiveCamera; c.fov = c.aspect < 1 ? 76 : 62; c.near = 0.06; c.updateProjectionMatrix(); c.rotation.order = "YXZ"; }, [camera]);
  useEffect(() => {
    if (!jump) return;
    const p = vantage(scene, useVis.getState(), jump.room), r = scene.rooms.find((x) => x.id === jump.room);
    if (!p || !r) return;
    yaw.current = p.yaw;
    pitch.current = -0.06; at.current = p; eye.current = p.z; useVis.setState({ here: r.name });
  }, [jump, scene]);
  useEffect(() => {
    const el = gl.domElement, typing = (e: KeyboardEvent) => (e.target as HTMLElement)?.closest?.("input,select,textarea"), keys = down.current; let drag: { id: number; x: number; y: number } | null = null;
    const turn = (dx: number, dy: number, k: number) => { yaw.current -= dx * k; pitch.current = Math.max(-1.35, Math.min(1.35, pitch.current - dy * k)); };
    const kd = (e: KeyboardEvent) => { if (typing(e)) return; if (e.code in KEYS || e.code.startsWith("Shift")) { keys.add(e.code); if (e.code.startsWith("Arrow")) e.preventDefault(); } if (e.code === "KeyE") { const s = useVis.getState(); if (s.door) s.flip(s.door); } if (e.code === "Escape" && !document.pointerLockElement) useVis.getState().setView("model"); };
    const ku = (e: KeyboardEvent) => keys.delete(e.code), blur = () => keys.clear();
    const pd = (e: PointerEvent) => { drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; el.setPointerCapture(e.pointerId); };
    const pm = (e: PointerEvent) => { if (document.pointerLockElement === el) return turn(e.movementX, e.movementY, 0.0022); if (drag?.id !== e.pointerId) return; turn(e.clientX - drag.x, e.clientY - drag.y, e.pointerType === "touch" ? 0.005 : 0.0038); drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; };
    const pu = () => { drag = null; }, dbl = () => { if (!document.pointerLockElement && matchMedia("(pointer: fine)").matches) Promise.resolve(el.requestPointerLock()).catch(() => {}); };
    addEventListener("keydown", kd); addEventListener("keyup", ku); addEventListener("blur", blur); el.addEventListener("pointerdown", pd); el.addEventListener("pointermove", pm); el.addEventListener("pointerup", pu); el.addEventListener("pointercancel", pu); el.addEventListener("dblclick", dbl); el.style.touchAction = "none";
    return () => { removeEventListener("keydown", kd); removeEventListener("keyup", ku); removeEventListener("blur", blur); el.removeEventListener("pointerdown", pd); el.removeEventListener("pointermove", pm); el.removeEventListener("pointerup", pu); el.removeEventListener("pointercancel", pu); el.removeEventListener("dblclick", dbl); if (document.pointerLockElement === el) document.exitPointerLock(); };
  }, [gl]);
  useFrame((_, dt) => {
    let p = at.current; if (!p) return;
    const st = useVis.getState(); let x = st.stick.x, y = st.stick.y;
    for (const k of down.current) if (KEYS[k]) { x += KEYS[k][0]; y += KEYS[k][1]; }
    const n = Math.hypot(x, y);
    if (n > 0.05) {
      const v = (down.current.has("ShiftLeft") || down.current.has("ShiftRight") ? 3.4 : 1.9) * Math.min(1, n), s = Math.sin(yaw.current), c = Math.cos(yaw.current); let left = v * Math.min(dt, 0.25);
      // Passos curtos: nenhum quadro lento atravessa parede
      while (left > 0) { const q = Math.min(left, 0.06); p = move(scene, st, p, ((x * c - y * s) / n) * q, ((x * s + y * c) / n) * q); left -= q; }
      at.current = p;
    }
    eye.current = ease(eye.current, p.z, dt, 12); camera.position.set(p.x, eye.current + EYE, -p.y); camera.rotation.set(pitch.current, yaw.current, 0);
    const room = roomAt(scene, p.level, p.x, p.y), here = room?.name ?? "", door = nearDoor(scene, p, yaw.current)?.id ?? null, sig = `${here}|${door}`;
    if (sig !== clean.current) { clean.current = sig; useVis.setState({ door, ...(here ? { here, room: room!.id } : {}) }); }
  });
  return null;
}

export default function World({ scene, gltf }: { scene: Scene; gltf: THREE.Group }) {
  const { view, style, furniture, level, time, select } = useVis(), [low] = useState(isLow), [dpr, setDpr] = useState<number | [number, number]>([1, low ? 1.5 : 2]), mats = useMats(scene, style), house = useRef<THREE.Group>(null), top = scene.levels.findIndex((l) => l.id === level);
  useEffect(() => disposePhotos, []);
  const pick = (e: ThreeEvent<MouseEvent>) => {
    if (view !== "model" || e.delta > 6) return;
    e.stopPropagation(); const l = [...scene.levels].slice(0, top + 1).reverse().find((x) => e.point.y > x.elevation - 0.1); const r = l && roomAt(scene, l.id, e.point.x, -e.point.z); if (r) select(r.id);
  };
  // No passeio, tocar em qualquer superfície diz do que ela é feita
  const ask = (e: ThreeEvent<MouseEvent>) => {
    if (view !== "walk" || e.delta > 6) return; e.stopPropagation();
    let o: THREE.Object3D | null = e.object, n: Scene["nodes"][number] | undefined; while (o && !n) { const id = o.name; n = scene.nodes.find((x) => x.node === id); o = o.parent; }
    const m = (e.object as THREE.Mesh).material, role: string | undefined = Object.keys(mats).find((k) => mats[k] === m) ?? e.object.userData.role; useVis.setState({ probe: role && scene.styles[style].materials?.[role] ? role : null, part: n?.category === "element" ? n.name : null });
  };
  return (
    <Canvas shadows={{ type: THREE.PCFShadowMap }} dpr={dpr} camera={{ fov: 32, near: 0.1, far: 2000, position: [40, 30, 40] }} gl={{ antialias: low, powerPreference: "high-performance", toneMapping: THREE.AgXToneMapping }} onCreated={({ camera }) => camera.layers.enable(1)} frameloop={view === "plan" ? "never" : "always"} aria-label="Modelo 3D da residência" role="img">
      <Sky scene={scene} time={time} low={low} /><Garden scene={scene} time={time} low={low} /><Clock /><Tuning onDpr={setDpr} />
      <group ref={house} onClick={ask}><group onClick={pick}><House scene={scene} gltf={gltf} mats={mats} /><Skirting scene={scene} mats={mats} /><Sills scene={scene} mats={mats} /></group>
      {scene.doors.map((d) => <DoorLeaf key={d.id} scene={scene} d={d} mats={mats} />)}{scene.coverings.map((c) => <Cover key={c.id} scene={scene} c={c} mats={mats} />)}
      {furniture && scene.staging.filter((p) => view === "walk" || scene.levels.findIndex((l) => l.id === p.level) <= top).map((p, i) => <Furniture key={`${p.room}${p.kind}${i}`} p={p} mats={mats} y={levelOf(scene, p.level).elevation} />)}</group>
      {scene.devices.filter((d) => d.kind === "light" || d.kind === "fireplace").map((d) => <Fixture key={d.id} scene={scene} d={d} />)}
      <Lighting scene={scene} mats={mats} low={low} group={house} /><Highlight scene={scene} />
      {view === "walk" ? <Walk scene={scene} /> : <Orbit scene={scene} />}{!low && <Post />}
    </Canvas>
  );
}
