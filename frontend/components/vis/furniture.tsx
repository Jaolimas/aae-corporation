"use client";
import { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { Piece } from "@/lib/scene";
import { applyUV, patch } from "./materials";

type Mats = Record<string, THREE.Material>;
type Shape = "box" | "pad" | "cyl" | "cone" | "tub";
type B = { m: string; s: [number, number, number]; p: [number, number, number]; r?: number; k?: Shape; ry?: number; rx?: number; rz?: number; puff?: number };

/** Banheira oval de apoio, com a cuba aberta e a borda fina. */
const TUB = ([[0, .13], [.3, .135], [.385, .18], [.43, .3], [.462, .55], [.474, .572], [.488, .572], [.497, .55], [.47, .3], [.425, .1], [.405, .02], [.395, 0], [0, 0]] as [number, number][]).map(([x, y]) => new THREE.Vector2(x, y));
/** Almofada: cantos macios em toda a volta e centro mais alto. */
function pad(w: number, h: number, d: number, puff = 0.35) {
  const g = new THREE.BoxGeometry(2, 2, 2, 22, 8, 22).toNonIndexed(), p = g.attributes.position, H = [w / 2, h / 2, d / 2], r = Math.min(...H) * 0.96, v = new THREE.Vector3(), bend = (t: number) => Math.sign(t) * (1 - (1 - Math.abs(t)) ** 2);
  for (let i = 0; i < p.count; i++) {
    const q = [p.getX(i), p.getY(i), p.getZ(i)].map((t, k) => bend(t) * H[k]), c = q.map((t, k) => THREE.MathUtils.clamp(t, r - H[k], H[k] - r)); v.set(q[0] - c[0], q[1] - c[1], q[2] - c[2]).setLength(r);
    const X = c[0] + v.x, Y = c[1] + v.y, Z = c[2] + v.z, ax = Math.abs(X / H[0]), az = Math.abs(Z / H[2]), pinch = 1 - puff * 0.07 * (1 - az * az) * ax ** 4, pinchZ = 1 - puff * 0.07 * (1 - ax * ax) * az ** 4;
    p.setXYZ(i, X * pinch, Y * (1 - puff * Math.min(1, ax ** 3 * 0.6 + az ** 3 * 0.6)), Z * pinchZ);
  }
  return smooth(g);
}
function smooth(g: THREE.BufferGeometry) {
  g.computeVertexNormals(); const p = g.attributes.position, n = g.attributes.normal, map = new Map<string, THREE.Vector3>(), key = (i: number) => `${p.getX(i).toFixed(4)},${p.getY(i).toFixed(4)},${p.getZ(i).toFixed(4)}`;
  for (let i = 0; i < p.count; i++) { const k = key(i), v = map.get(k) ?? new THREE.Vector3(); v.x += n.getX(i); v.y += n.getY(i); v.z += n.getZ(i); map.set(k, v); }
  for (const v of map.values()) v.normalize(); for (let i = 0; i < p.count; i++) { const v = map.get(key(i))!; n.setXYZ(i, v.x, v.y, v.z); } return g;
}
export function make(b: B) {
  const [w, h, d] = b.s, r = b.r ?? 0; let g: THREE.BufferGeometry;
  if (b.k === "pad") g = pad(w, h, d, b.puff); else if (b.k === "tub") { g = new THREE.LatheGeometry(new THREE.SplineCurve(TUB).getPoints(70), 72).toNonIndexed(); g.scale(w, h / 0.572, d); g.translate(0, -h / 2, 0); } else if (b.k === "cyl" || b.k === "cone") g = new THREE.CylinderGeometry(b.k === "cone" ? w * 0.36 : w / 2, w / 2, h, 32).toNonIndexed();
  else g = r ? new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.05, h / 2.05, d / 2.05)) : new THREE.BoxGeometry(w, h, d).toNonIndexed();
  if (g.index) g = g.toNonIndexed();
  const long = ([w, h, d].indexOf(Math.max(w, h, d)) as 0 | 1 | 2); applyUV(g, long, [b.p[0] * 0.73 + b.p[1] * 0.31, b.p[2] * 0.57]);
  if (b.rx) g.rotateX(b.rx); if (b.rz) g.rotateZ(b.rz); if (b.ry) g.rotateY(b.ry); return g.translate(b.p[0], b.p[1] + (b.rx || b.rz ? 0 : h / 2), b.p[2]);
}

/** Peças ilustrativas. Frente local: +y da planta, ou seja, -z aqui. */
function parts(p: Piece): B[] {
  const { w, d } = p, o: B[] = [], box = (m: string, W: number, h: number, D: number, x: number, y: number, z: number, r = 0.006, more: Partial<B> = {}) => { o.push({ m, s: [W, h, D], p: [x, y, z], r, ...more }); }, soft = (m: string, W: number, h: number, D: number, x: number, y: number, z: number, more: Partial<B> = {}) => box(m, W, h, D, x, y, z, 0, { k: "pad", ...more });
  const legs = (m: string, W: number, D: number, h: number, t = 0.03) => { for (const x of [-1, 1]) for (const z of [-1, 1]) box(m, t, h, t, x * (W / 2 - t), 0, z * (D / 2 - t), 0.004); };
  const chair = (x: number, z: number, back: number) => { soft("fabric2", 0.48, 0.1, 0.48, x, 0.4, z, { puff: 0.2 }); box("fabric2", 0.46, 0.36, 0.05, x, 0.52, z + back * 0.225, 0.024); box("metal", 0.46, 0.025, 0.46, x, 0.385, z, 0.01); for (const a of [-1, 1]) { box("metal", 0.022, 0.4, 0.022, x + a * 0.2, 0, z - back * 0.2, 0.008); box("metal", 0.022, 0.72, 0.022, x + a * 0.2, 0, z + back * 0.21, 0.008); } };
  switch (p.kind) {
    case "sofa": {
      box("wood", w - 0.1, 0.05, d - 0.12, 0, 0.09, 0, 0.012); legs("metal", w - 0.3, d - 0.2, 0.09); box("fabric", w, 0.2, d, 0, 0.14, 0, 0.05); box("fabric", w, 0.5, 0.2, 0, 0.2, d / 2 - 0.1, 0.07);
      for (const s of [-1, 1]) box("fabric", 0.2, 0.42, d, s * (w / 2 - 0.1), 0.18, 0, 0.07);
      const n = Math.max(2, Math.round((w - 0.4) / 0.9)), cw = (w - 0.42) / n; for (let i = 0; i < n; i++) { const x = -w / 2 + 0.21 + cw * (i + 0.5); soft("fabric", cw - 0.004, 0.19, d - 0.2, x, 0.32, -0.1, { puff: 0.16 }); soft("fabric", cw - 0.02, 0.42, 0.2, x, 0.66, d / 2 - 0.29, { rx: 0.2, puff: 0.25 }); }
      soft("fabric2", 0.46, 0.46, 0.16, -w / 2 + 0.47, 0.68, d / 2 - 0.45, { rx: 0.32, rz: 0.06, puff: 0.5 }); soft("rug", 0.4, 0.4, 0.15, w / 2 - 0.45, 0.66, d / 2 - 0.46, { rx: 0.34, rz: -0.08, puff: 0.5 }); break;
    }
    case "rug": box("rug", w, 0.016, d, 0, 0, 0, 0.007); break;
    case "coffee_table": box("stone", w, 0.04, d, 0, 0.3, 0, 0.006); box("wood", w * 0.52, 0.3, d * 0.52, 0, 0, 0, 0.006); box("fabric2", 0.3, 0.028, 0.22, -w * 0.22, 0.341, 0.05, 0.004, { ry: 0.2 }); box("wall", 0.27, 0.022, 0.2, -w * 0.22, 0.37, 0.05, 0.004, { ry: 0.06 }); break;
    case "dining_table": {
      const n = Math.max(1, Math.round(((p.seats ?? 6) - 2) / 2)), td = Math.max(0.85, Math.min(1.15, d - 1)), tw = w - (w > 2.4 ? 0.7 : 0.2);
      box("stone", tw, 0.035, td, 0, 0.715, 0, 0.008); for (const s of [-1, 1]) box("wood", 0.42, 0.715, 0.42, s * tw * 0.27, 0, 0, 0, { k: "cone" });
      for (let i = 0; i < n; i++) for (const s of [-1, 1]) chair((-0.5 + (i + 0.5) / n) * tw * 0.94, s * Math.min(d / 2 - 0.26, td / 2 + 0.14), s); break;
    }
    case "bed": {
      box("fabric2", w + 0.1, 1.05, 0.12, 0, 0.12, d / 2 - 0.06, 0.05); const n = 4; for (let i = 1; i < n; i++) box("fabric2", 0.008, 0.9, 0.126, -w / 2 + (w * i) / n, 0.18, d / 2 - 0.062, 0.003);
      box("wood", w, 0.2, d - 0.12, 0, 0.1, -0.05, 0.02); box("metal", w - 0.3, 0.1, d - 0.4, 0, 0, -0.03, 0); soft("curtain", w - 0.06, 0.28, d - 0.18, 0, 0.29, -0.05, { puff: 0.06 }); soft("fabric", w + 0.05, 0.24, d * 0.66, 0, 0.36, -d * 0.16, { puff: 0.1 }); soft("fabric2", w + 0.07, 0.09, d * 0.26, 0, 0.545, -d * 0.3, { puff: 0.14 });
      for (const s of [-1, 1]) { soft("curtain", w * 0.45, 0.46, 0.18, s * w * 0.24, 0.76, d / 2 - 0.27, { rx: 0.42, puff: 0.5 }); soft("fabric", w * 0.38, 0.4, 0.16, s * w * 0.22, 0.73, d / 2 - 0.43, { rx: 0.5, puff: 0.5 }); } soft("fabric2", w * 0.32, 0.26, 0.13, 0, 0.68, d / 2 - 0.55, { rx: 0.5, puff: 0.5 }); break;
    }
    case "nightstand": box("wood", w, 0.36, d, 0, 0.14, 0, 0.008); box("metal", w * 0.94, 0.006, 0.01, 0, 0.31, -d / 2, 0); legs("metal", w - 0.06, d - 0.06, 0.14, 0.022); box("metal", 0.13, 0.015, 0.13, 0.08, 0.5, 0, 0, { k: "cyl" }); box("metal", 0.014, 0.26, 0.014, 0.08, 0.5, 0, 0, { k: "cyl" }); box("curtain", 0.24, 0.17, 0.24, 0.08, 0.72, 0, 0, { k: "cone" }); break;
    case "bench": soft("fabric2", w, 0.16, d, 0, 0.31, 0, { puff: 0.12 }); legs("metal", w - 0.05, d - 0.05, 0.33, 0.025); break;
    case "desk": box("wood", w, 0.035, 0.75, 0, 0.71, -0.2, 0.006); box("wood", 0.42, 0.6, 0.68, w / 2 - 0.24, 0.1, -0.2, 0.006); for (const z of [-0.5, 0.1]) box("metal", 0.03, 0.71, 0.03, -w / 2 + 0.05, 0, z, 0.006); box("metal", 0.36, 0.008, 0.25, -0.12, 0.748, -0.15, 0.004); box("metal", 0.36, 0.24, 0.008, -0.12, 0.86, -0.3, 0.004, { rx: -0.25 }); chair(-0.1, 0.36, 1); break;
    case "lounger": box("wood", w, 0.06, d * 0.98, 0, 0.2, 0, 0.012); legs("wood", w - 0.04, d - 0.1, 0.2, 0.06); soft("curtain", w - 0.04, 0.13, d * 0.64, 0, 0.26, -d * 0.17, { puff: 0.1 }); soft("curtain", w - 0.04, 0.12, d * 0.4, 0, 0.44, d * 0.31, { rx: -0.6, puff: 0.1 }); soft("fabric2", w * 0.5, 0.11, 0.2, 0, 0.62, d * 0.4, { rx: -0.6, puff: 0.4 }); break;
    case "bathtub": box("white", w, 0.58, d, 0, 0, 0, 0, { k: "tub" }); box("metal", 0.05, 0.004, 0.05, 0, 0.135, 0, 0, { k: "cyl" }); box("metal", 0.028, 0.95, 0.028, w / 2 - 0.12, 0, d / 2 + 0.02, 0, { k: "cyl" }); box("metal", 0.024, 0.024, 0.24, w / 2 - 0.12, 0.93, d / 2 - 0.1, 0.01); break;
    case "toilet": box("white", w * 0.92, 0.3, d * 0.8, 0, 0.12, -d * 0.02, 0.13); box("white", w * 0.94, 0.03, d * 0.78, 0, 0.425, -d * 0.03, 0.014); box("wall", w * 1.5, 1.05, 0.12, 0, 0, d / 2 - 0.06, 0.004); box("metal", 0.2, 0.1, 0.006, 0, 0.88, d / 2 - 0.124, 0.002); break;
  }
  return o;
}

type Model = { root: THREE.Group; size: THREE.Vector3 };
const models = new Map<string, Promise<Model>>();
function model(id: string) {
  if (!models.has(id)) models.set(id, new GLTFLoader().loadAsync(`/models/${id}/model.gltf`).then((g) => {
    g.scene.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(g.scene), c = b.getCenter(new THREE.Vector3()); g.scene.position.set(-c.x, -b.min.y, -c.z);
    g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; const t = m.material as THREE.MeshStandardMaterial; if (t.name.includes("lea") || t.transparent) { t.transparent = false; t.alphaTest = 0.5; t.side = THREE.DoubleSide; t.depthWrite = true; } patchModel(t); });
    const root = new THREE.Group(); root.add(g.scene); return { root, size: b.getSize(new THREE.Vector3()) };
  }));
  return models.get(id)!;
}
const patchModel = (t: THREE.MeshStandardMaterial) => { const m = t.map; t.map = null; patch(t); t.map = m; const f = t.onBeforeCompile; t.onBeforeCompile = (s, r) => { t.map = null; f.call(t, s, r); t.map = m; }; t.customProgramCacheKey = () => "aae-model"; };

/** Modelo escaneado. `cloth` troca o tecido original pelo do estilo escolhido. */
export function Scan({ id, h, at, turn = 0, cloth }: { id: string; h: number; at: [number, number, number]; turn?: number; cloth?: THREE.Material }) {
  const [m, set] = useState<Model | null>(null);
  useEffect(() => { let live = true; model(id).then((x) => live && set(x)).catch(() => {}); return () => { live = false; }; }, [id]);
  const node = useMemo(() => { if (!m) return null; const n = m.root.clone(true), k = h / m.size.y; n.scale.setScalar(k); if (cloth) n.traverse((o) => { const x = o as THREE.Mesh; x.userData.role = "fabric2"; if (x.isMesh && /pillow|cushion|fabric|leather/i.test((x.material as THREE.Material).name)) { const g = x.geometry.clone(); if (!g.userData.metric) { applyUV(g); } x.geometry = g; x.material = cloth; } }); return n; }, [m, h, cloth]);
  return node ? <primitive object={node} position={at} rotation-y={turn} /> : null;
}

function Art({ p, mats }: { p: Piece; mats: Mats }) {
  const art = useMemo(() => { const g = new THREE.PlaneGeometry(p.w - 0.3, 0.72); applyUV(g, undefined, [p.x * 0.7, p.y * 0.9]); return g; }, [p]);
  return <group position-y={1.55}><mesh material={mats.metal} position-z={0.01}><boxGeometry args={[p.w, 1.02, 0.03]} /></mesh><mesh material={mats.white} position-z={-0.0065} rotation-y={Math.PI}><planeGeometry args={[p.w - 0.03, 0.99]} /></mesh><mesh material={mats.art} geometry={art} position-z={-0.008} rotation-y={Math.PI} /></group>;
}

export function Furniture({ p, mats, y }: { p: Piece; mats: Mats; y: number }) {
  const list = useMemo(() => { const by: Record<string, THREE.BufferGeometry[]> = {}; for (const b of parts(p)) (by[b.m] ??= []).push(make(b)); return Object.entries(by).map(([m, gs]) => ({ m, g: mergeGeometries(gs.map((g) => { for (const k of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(k)) g.deleteAttribute(k); g.clearGroups(); return g; }))! })); }, [p]);
  useEffect(() => () => list.forEach((l) => l.g.dispose()), [list]);
  return <group position={[p.x, y + 0.006, -p.y]} rotation-y={p.angle}>{list.map((b) => <mesh key={b.m} geometry={b.g} material={mats[b.m]} castShadow={p.kind !== "rug" && b.m !== "water"} receiveShadow />)}
    {p.kind === "armchair" && <Scan id="modern_arm_chair_01" h={0.78} at={[0, 0, 0]} turn={Math.PI} cloth={mats.fabric2} />}{p.kind === "plant" && <Scan id="potted_plant_02" h={1.25} at={[0, 0, 0]} turn={p.x} />}
    {p.kind === "coffee_table" && <Scan id="ceramic_vase_02" h={0.24} at={[p.w * 0.22, 0.34, 0]} />}{p.kind === "dining_table" && <><Scan id="ceramic_vase_04" h={0.3} at={[0, 0.75, 0]} /><Scan id="ceramic_vase_01" h={0.18} at={[0.3, 0.75, 0.06]} /></>}
    {p.kind === "art" && <Art p={p} mats={mats} />}
  </group>;
}
