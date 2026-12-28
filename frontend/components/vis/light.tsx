"use client";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { LightProbeGridWebGL as LightProbeGrid } from "three/examples/jsm/lighting/LightProbeGridWebGL.js";
import type { Device, Scene } from "@/lib/scene";
import { shared } from "./materials";
import { LIGHT } from "./scenery";
import { useVis } from "./store";

const elev = (s: Scene, id: string) => s.levels.find((l) => l.id === id)!;
const WARM = new THREE.Color("#ffe0bd"), FIRE = new THREE.Color("#ff8a3d");
type Lamp = { d: Device; p: THREE.Vector3; min: THREE.Vector3; max: THREE.Vector3 };

/** Luminárias do modelo, cada uma limitada ao próprio ambiente, e a luz que elas e o sol devolvem ao bater nas superfícies. */
export function Lighting({ scene, mats, low, group }: { scene: Scene; mats: Record<string, THREE.MeshStandardMaterial>; low: boolean; group: React.RefObject<THREE.Group | null> }) {
  const { gl, scene: root, camera } = useThree(), N = low ? 4 : 8, pool = useRef<(THREE.PointLight | null)[]>([]), v = useMemo(() => new THREE.Vector3(), []);
  const lamps = useMemo<Lamp[]>(() => scene.devices.filter((d) => d.kind === "light" || d.kind === "fireplace").map((d) => {
    const l = elev(scene, d.level), f = d.kind === "fireplace", p = new THREE.Vector3(d.position[0], l.elevation + d.position[2] + (f ? 0.15 : -0.2), -d.position[1] + 0), r = scene.rooms.find((r) => r.devices.includes(d.id)), xs = r?.polygon.outer.map((q) => q[0]) ?? [p.x - 5, p.x + 5], ys = r?.polygon.outer.map((q) => -q[1]) ?? [p.z - 5, p.z + 5];
    return { d, p, min: new THREE.Vector3(Math.min(...xs) - 0.16, l.elevation - 0.05, Math.min(...ys) - 0.16), max: new THREE.Vector3(Math.max(...xs) + 0.16, l.elevation + l.height - 0.02, Math.max(...ys) + 0.16) };
  }), [scene]);
  const aim = (eye: THREE.Vector3, time: number) => {
    const st = useVis.getState(), k = LIGHT[st.time].lamp, near = lamps.filter((l) => st.on[l.d.id]).map((l) => ({ l, s: l.p.distanceTo(eye) + (Math.abs(l.p.y - eye.y) > 2.4 ? 40 : 0) })).sort((a, b) => a.s - b.s);
    pool.current.forEach((o, i) => { if (!o) return; const l = near[i]?.l; if (!l) { o.intensity = 0; shared.lampMin.value[i].setScalar(1e6); shared.lampMax.value[i].setScalar(-1e6); return; } const f = l.d.kind === "fireplace"; o.position.copy(l.p); shared.lampMin.value[i].copy(l.min); shared.lampMax.value[i].copy(l.max); o.color.copy(f ? FIRE : WARM); o.intensity = (f ? 5 + Math.sin(time * 11) * 0.7 + Math.sin(time * 23) * 0.4 : 11) * k; });
  };

  const grid = useMemo(() => {
    const b = new THREE.Box3(); for (const r of scene.rooms) if (r.type !== "terrace") { const l = elev(scene, r.level); for (const [x, y] of r.polygon.outer) b.expandByPoint(v.set(x, l.elevation, -y)).expandByPoint(v.set(x, l.elevation + l.height - 0.24, -y)); }
    if (b.isEmpty()) return null;
    const s = b.getSize(new THREE.Vector3()), ny = scene.levels.length * 2; let step = low ? 2 : 1.25; while (Math.ceil(s.x / step) * Math.ceil(s.z / step) * ny > (low ? 220 : 720)) step *= 1.12;
    const g = new LightProbeGrid(s.x, s.y, s.z, Math.max(2, Math.ceil(s.x / step)), ny, Math.max(2, Math.ceil(s.z / step))); b.getCenter(g.position); g.intensity = 1.15; return g;
  }, [scene, low, v]);
  useEffect(() => { if (!grid) return; root.add(grid); return () => { root.remove(grid); grid.dispose(); }; }, [grid, root]);

  // Recalcula aos poucos, sem travar a navegação, sempre que a luz muda
  const job = useRef({ sig: "", at: 0, pass: 0, i: 0, done: 0 }), sky = useRef(0), cube = useMemo(() => { const t = new THREE.WebGLCubeRenderTarget(low ? 128 : 256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), c = new THREE.CubeCamera(0.05, 400, t); c.layers.enable(1); c.children.forEach((x) => x.layers.enable(1)); return { t, c, room: "", ver: -1, env: null as THREE.WebGLRenderTarget | null }; }, [low]), pmrem = useMemo(() => new THREE.PMREMGenerator(gl), [gl]);
  useEffect(() => { const f = () => { sky.current++; }; root.addEventListener("relight" as never, f); return () => root.removeEventListener("relight" as never, f); }, [root]);
  useEffect(() => () => { cube.t.dispose(); cube.env?.dispose(); pmrem.dispose(); shared.uBoxOn.value = 0; }, [cube, pmrem]);
  useFrame(({ clock }) => {
    const st = useVis.getState(), j = job.current, now = performance.now();
    if (grid) {
      const sig = [sky.current, st.time, st.style, JSON.stringify(st.on), JSON.stringify(st.open)].join("|");
      if (sig !== j.sig) { j.sig = sig; j.at = now + 700; j.pass = j.i = 0; }
      const total = grid.resolution.x * grid.resolution.y * grid.resolution.z;
      if (now > j.at && j.pass < 3) {
        const hidden: THREE.Object3D[] = []; group.current?.traverse((o) => { if (!o.visible) { hidden.push(o); o.visible = true; } });
        const end = now + (st.view === "walk" && !j.done ? 45 : 10); do { const n = Math.min(4, grid.resolution.x - (j.i % grid.resolution.x), total - j.i), nx = grid.resolution.x; grid.getProbePosition(Math.min(nx - 1, (j.i % nx) + 1), Math.floor(j.i / (nx * grid.resolution.z)), Math.floor(j.i / nx) % grid.resolution.z, v); aim(v, 0); grid.bake(gl, root, { cubemapSize: 16, near: 0.03, far: 400, start: j.i, count: n, pass: j.pass }); j.i += n; if (j.i >= total) { j.i = 0; j.pass++; } } while (performance.now() < end && j.pass < 3 && j.i);
        hidden.forEach((o) => { o.visible = false; }); gl.shadowMap.needsUpdate = true; if (j.pass === 3) j.done++; const lit = j.done ? 1 : (j.pass + j.i / total) / 3; if (lit === 1 ? st.lit !== 1 : lit - st.lit > 0.04) useVis.setState({ lit });
      }
    }
    else if (st.lit !== 1) useVis.setState({ lit: 1 });
    aim(st.view === "walk" ? camera.position : v.set((scene.bounds[0][0] + scene.bounds[1][0]) / 2, elev(scene, st.level).elevation + 1.5, (scene.bounds[0][2] + scene.bounds[1][2]) / 2), clock.elapsedTime);
    // Reflexos do próprio ambiente em pisos e bancadas polidas
    const room = st.view === "walk" ? scene.rooms.find((r) => r.id === st.room && r.type !== "terrace") : undefined;
    if (room && (cube.room !== room.id || cube.ver !== j.done)) {
      cube.room = room.id; cube.ver = j.done; const l = elev(scene, room.level), xs = room.polygon.outer.map((p) => p[0]), zs = room.polygon.outer.map((p) => -p[1]);
      shared.uBoxMin.value.set(Math.min(...xs), l.elevation, Math.min(...zs)); shared.uBoxMax.value.set(Math.max(...xs), l.elevation + l.height - 0.24, Math.max(...zs)); cube.c.position.set((Math.min(...xs) + Math.max(...xs)) / 2, l.elevation + 1.35, (Math.min(...zs) + Math.max(...zs)) / 2); shared.uBoxPos.value.copy(cube.c.position);
      const old = cube.env; for (const m of Object.values(mats)) m.envMap = null; cube.c.update(gl, root); cube.env = pmrem.fromCubemap(cube.t.texture); old?.dispose(); shared.uBoxOn.value = 1;
    }
    const env = room && cube.env ? cube.env.texture : null; if (!env) { shared.uBoxOn.value = 0; } else shared.uBoxOn.value = 1;
    for (const [k, m] of Object.entries(mats)) if (m.userData.inside && m.envMap !== env) { m.envMap = env; void k; }
    // O olho se adapta: dentro abre, fora fecha
    const L = LIGHT[st.time], goal = st.view === "walk" && room ? L.inn : L.out; const ease = clock.elapsedTime < 1 ? 1 : 0.05; gl.toneMappingExposure += (goal - gl.toneMappingExposure) * ease; shared.uWB.value.lerp(v.fromArray(room ? L.wb : [1, 1, 1]), ease);
  });
  return <>{Array.from({ length: N }, (_, i) => <pointLight key={i} ref={(l) => { pool.current[i] = l; }} distance={12} decay={2} intensity={0} />)}</>;
}
