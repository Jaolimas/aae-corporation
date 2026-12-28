"use client";
import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import sky from "@/public/sky/index.json";
import trees from "@/public/trees/index.json";
import { inside, type Scene } from "@/lib/scene";
import { clock, loadImage, patch, plain, quality, shared, surface } from "./materials";
import type { Time } from "./store";

/** Cenário padrão da AAE: o mesmo gramado, as mesmas árvores e o mesmo céu para qualquer casa. Só a distância acompanha o tamanho dela. */
export const LIGHT: Record<Time, { sky: number; sun: string; power: number; tint: string; out: number; inn: number; back: number; lamp: number; wb: [number, number, number] }> = {
  day: { sky: 1.05, sun: "#fff0dc", power: 7.2, tint: "#ffffff", out: 0.72, inn: 1.55, back: 0.3, lamp: 0.2, wb: [0.93, 1, 1.16] },
  sunset: { sky: 0.62, sun: "#ffb27a", power: 4.6, tint: "#fff0e2", out: 1.15, inn: 2, back: 0.2, lamp: 0.5, wb: [0.92, 1, 1.16] },
  night: { sky: 0.05, sun: "#c3d0e8", power: 0.14, tint: "#a3b1cf", out: 2.3, inn: 1.5, back: 0.004, lamp: 1, wb: [0.98, 1, 1.05] },
};
const far = 1; // camada fora do cálculo da luz indireta
export const FAR_LAYER = far;
const rnd = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

const DOME = /* glsl */ `varying vec3 d;uniform sampler2D map;uniform float turn,gain,rows,night;uniform vec3 tint,ground,horizon;
float h(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
void main(){vec3 n=normalize(d);float el=asin(clamp(n.y,-1.,1.));vec2 uv=vec2(atan(n.z,n.x)/6.2831853+.5+turn,1.-(.5-max(el,.004)/3.1415927)*rows);
 vec2 g=vec2(dFdx(el),dFdy(el))/3.1415927*rows;vec3 c=textureLod(map,uv,0.).rgb;c=min(c/max(vec3(1.)-c,vec3(.06)),vec3(9.))*tint*gain;
 if(night>.5&&n.y>0.){vec3 q=floor(n*210.);float s=h(q);c+=smoothstep(.9965,1.,s)*vec3(.5,.55,.7)*smoothstep(.02,.4,n.y)*smoothstep(.75,.0,length(fract(n*210.)-.5));}
 c=mix(ground,c,smoothstep(-.03,.004,n.y));gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`;

export function Sky({ scene, time, low }: { scene: Scene; time: Time; low: boolean }) {
  const { gl, scene: root } = useThree(), light = useRef<THREE.DirectionalLight>(null), L = LIGHT[time], info = sky[time], [a, b] = scene.bounds, [ready, setReady] = useState(0);
  const c = useMemo(() => new THREE.Vector3((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), [a, b]), R = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 2 + 1;
  const mat = useMemo(() => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, vertexShader: "varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: DOME, uniforms: { map: { value: null }, turn: { value: 0 }, gain: { value: 1 }, rows: { value: 1.9 }, night: { value: 0 }, tint: { value: new THREE.Color() }, ground: { value: new THREE.Color() }, horizon: { value: new THREE.Color() } } }), []);
  useEffect(() => () => mat.dispose(), [mat]);
  useEffect(() => {
    let live = true; const t = new THREE.Texture(new ImageData(new Uint8ClampedArray(time === "night" ? [90, 110, 150, 255] : [150, 165, 185, 255]), 1, 1) as unknown as HTMLImageElement);
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
    const d = scene.sun[time], u = mat.uniforms, h = info.horizon.map((v) => v * info.exposure * L.sky), tint = new THREE.Color(L.tint);
    u.map.value = t; u.turn.value = info.sunAzimuth / 360 - 0.5 - Math.atan2(d[2], d[0]) / (2 * Math.PI); u.gain.value = L.sky; u.rows.value = info.height / info.rows; u.night.value = time === "night" ? 1 : 0; u.tint.value.copy(tint);
    const fog = new THREE.Color(h[0] * tint.r, h[1] * tint.g, h[2] * tint.b).multiplyScalar(0.8); u.ground.value.set("#5a5c4c").multiplyScalar(L.sky * 0.8 + L.power * 0.12); root.fog = new THREE.Fog(fog, 120, 1500); shared.uBack.value = L.back;
    loadImage(t, `/sky/${time}.webp`, 4096, () => { if (live) setReady((n) => n + 1); });
    return () => { live = false; t.dispose(); };
  }, [time, scene, mat, root, L, info]);
  useEffect(() => {
    // A luz do ambiente nasce do próprio céu mostrado
    const p = new THREE.PMREMGenerator(gl), s = new THREE.Scene(), m = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), mat); s.add(m); const env = p.fromScene(s, 0.01, 0.1, 50).texture; root.environment = env; root.environmentIntensity = 1; p.dispose(); m.geometry.dispose();
    root.dispatchEvent({ type: "relight" } as never);
    return () => { root.environment = null; env.dispose(); };
  }, [gl, root, mat, time, ready]);
  useEffect(() => { const l = light.current!, d = scene.sun[time], S = R + 7; l.position.set(d[0], Math.max(d[1], 0.06), d[2]).normalize().multiplyScalar(R * 3).add(c); l.target.position.copy(c); l.target.updateMatrixWorld(); const s = l.shadow.camera; s.left = s.bottom = -S; s.right = s.top = S; s.near = 0.5; s.far = R * 6.5; s.updateProjectionMatrix(); gl.shadowMap.needsUpdate = true; }, [time, scene, c, R, gl]);
  return <><mesh material={mat} scale={1500} frustumCulled={false} renderOrder={-1} position={[c.x, a[1], c.z]}><sphereGeometry args={[1, 48, 24]} /></mesh>
    <directionalLight ref={light} castShadow color={L.sun} intensity={L.power} shadow-mapSize={low ? [2048, 2048] : [4096, 4096]} shadow-bias={-0.0003} shadow-normalBias={0.025} shadow-radius={time === "sunset" ? 2.6 : 1.8} /></>;
}

type Tree = { height: number; parts: { g: THREE.BufferGeometry; m: THREE.MeshStandardMaterial; name: string }[] };
const WIND = (amp: string) => `vec4 wp=vec4(position,1.);\n#ifdef USE_INSTANCING\nwp=instanceMatrix*wp;\n#endif\nwp=modelMatrix*wp;transformed+=vec3(sin(uClock*1.3+wp.x*.6+wp.z*.4),0.,cos(uClock*1.1+wp.z*.7))*${amp};`;
function sway(m: THREE.MeshStandardMaterial, amp: string, key: string) {
  const old = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => { old.call(m, s, r); s.uniforms.uClock = clock; s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nuniform float uClock;").replace("#include <begin_vertex>", `#include <begin_vertex>\n{${WIND(amp)}}`); };
  m.customProgramCacheKey = () => key; return m;
}
async function loadTree(id: keyof typeof trees): Promise<Tree> {
  const t = trees[id], buf = await fetch(`/trees/${id}.bin`).then((r) => r.arrayBuffer());
  const tex = (f: string, srgb = true) => { const x = new THREE.Texture(); x.wrapS = x.wrapT = THREE.RepeatWrapping; if (srgb) x.colorSpace = THREE.SRGBColorSpace; x.anisotropy = 4; if (f.startsWith("leaf")) { x.generateMipmaps = false; x.minFilter = THREE.LinearFilter; } loadImage(x, `/trees/${f}.webp`, f.startsWith("leaf") ? 256 : 512); return x; };
  return { height: t.height, parts: t.parts.map((p) => {
    const g = new THREE.BufferGeometry(), view = <T,>(k: [number, number], A: new (b: ArrayBuffer, o: number, n: number) => T) => new A(buf, k[0], k[1]), r = p as unknown as Record<string, [number, number]>;
    const pos = view(r.position, Float32Array), nor = view(r.normal, Int8Array), leaves = p.name === "leaves";
    if (leaves) { // copa com volume: normais apontam para fora do centro
      const box = new THREE.Box3().setFromArray(pos as unknown as number[]), c = box.getCenter(new THREE.Vector3()), v = new THREE.Vector3(); c.y -= (box.max.y - box.min.y) * 0.2;
      for (let i = 0; i < p.count; i++) { v.set(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]).sub(c).normalize(); for (let j = 0; j < 3; j++) nor[i * 4 + j] = Math.round(THREE.MathUtils.clamp(nor[i * 4 + j] / 127 * 0.35 + v.getComponent(j) * 0.75, -1, 1) * 127); }
    }
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(nor, 4), 3, 0, true)); g.setAttribute("uv", new THREE.BufferAttribute(view(r.uv, Float32Array), 2)); g.setIndex(new THREE.BufferAttribute(view(r.index, Uint32Array), 1));
    const m = leaves ? sway(new THREE.MeshStandardMaterial({ map: tex(`leaf_${t.leaf}`), alphaTest: 0.45, side: THREE.DoubleSide, roughness: 1, color: id === "aspen" ? "#93b46a" : "#b4c48c", emissive: "#5b7a2a", emissiveIntensity: 0.1 }), ".045", "aae-leaf")
      : new THREE.MeshStandardMaterial({ map: tex(`bark_${t.bark}`), normalMap: tex(`bark_${t.bark}_n`, false), roughness: 0.95, color: t.bark === "birch" ? "#e2ded4" : "#a79684" });
    return { g, m, name: p.name };
  }) };
}

function Forest({ tree, at, shadow }: { tree: Tree; at: THREE.Matrix4[]; shadow: boolean }) {
  const meshes = useMemo(() => tree.parts.map((p) => { const m = new THREE.InstancedMesh(p.g, p.m, at.length); at.forEach((x, i) => m.setMatrixAt(i, x)); m.castShadow = shadow; m.receiveShadow = shadow && p.name === "bark"; m.layers.set(far); m.raycast = () => {}; m.computeBoundingSphere(); return m; }), [tree, at, shadow]);
  useEffect(() => () => meshes.forEach((m) => m.dispose()), [meshes]);
  return <>{meshes.map((m) => <primitive key={m.uuid} object={m} />)}</>;
}

// Ângulo (0 = leste, 90 = fundos), afastamento da casa em metros, espécie e escala: poucas árvores, fora da frente
const NEAR: [number, number, keyof typeof trees, number][] = [[62, 7, "oak", 1], [112, 9, "ash", 1.05], [146, 6.5, "aspen", 0.9], [186, 8.5, "oak", 0.86], [18, 8, "aspen", 1], [-14, 13, "ash", 0.9], [212, 15, "aspen", 0.95], [88, 16, "oak", 1.15]];
const SHRUBS: [number, number, number][] = [[40, 3, 1], [44, 4.4, 0.8], [96, 2.6, 0.9], [130, 3, 1.1], [134, 4.2, 0.75], [170, 2.8, 0.9], [200, 4, 1], [0, 3.2, 0.95], [-4, 4.6, 0.7]];

export function Garden({ scene, time, low }: { scene: Scene; time: Time; low: boolean }) {
  const [a, b] = scene.bounds, y = a[1] + 0.02, cx = (a[0] + b[0]) / 2, cz = (a[2] + b[2]) / 2, hx = (b[0] - a[0]) / 2, hz = (b[2] - a[2]) / 2, [lib, setLib] = useState<Record<string, Tree> | null>(null);
  useEffect(() => { for (const t of Object.values(lib ?? {})) for (const p of t.parts) if (p.name === "leaves") p.m.emissiveIntensity = 0.1 * Math.min(1, LIGHT[time].power / 7); }, [lib, time]);
  useEffect(() => { let live = true; const made: Tree[] = []; Promise.all((Object.keys(trees) as (keyof typeof trees)[]).map(async (k) => { const t = await loadTree(k); made.push(t); return [k, t] as const; })).then((x) => live && setLib(Object.fromEntries(x))).catch(() => {}); return () => { live = false; made.forEach((t) => t.parts.forEach((p) => { p.g.dispose(); p.m.map?.dispose(); p.m.normalMap?.dispose(); p.m.dispose(); })); }; }, []);
  const lawn = useMemo(() => surface({ ...plain("#4d6a2b", 0.95), texture: "grass", tint: true }, { outside: true, fade: true }), []), hills = useMemo(() => { const m = surface({ ...plain("#ffffff", 0.95), texture: "grass", tint: true }, { outside: true, fade: true }); m.vertexColors = true; return m; }, []);
  useEffect(() => () => { lawn.dispose(); hills.dispose(); }, [lawn, hills]);
  const place = useMemo(() => {
    const out: Record<string, THREE.Matrix4[]> = {}, back: Record<string, THREE.Matrix4[]> = {}, q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), put = (to: Record<string, THREE.Matrix4[]>, k: string, deg: number, gap: number, s: number, turn: number, dy = 0) => {
      const r = (deg * Math.PI) / 180, c = Math.cos(r), n = Math.sin(r), t = Math.min(hx / Math.max(1e-6, Math.abs(c)), hz / Math.max(1e-6, Math.abs(n))) + gap;
      (to[k] ??= []).push(new THREE.Matrix4().compose(new THREE.Vector3(cx + c * t, y + dy, cz - n * t), q.setFromAxisAngle(up, turn).clone(), new THREE.Vector3(s, s, s)));
    };
    NEAR.forEach(([d, g, k, s], i) => put(out, k, d, g, s, i * 1.7)); SHRUBS.forEach(([d, g, s], i) => put(out, "bush", d, g, s, i * 2.1));
    const r = rnd(4211); for (let i = 0; i < (low ? 26 : 64); i++) put(back, i % 3 ? "oak" : "aspen", r() * 360, 48 + r() * 95, 0.8 + r() * 0.6, r() * 6.3, -0.2);
    return { out, back };
  }, [cx, cz, hx, hz, y, low]);
  const land = useMemo(() => {
    const g = new THREE.RingGeometry(150, 700, 128, 14), p = g.attributes.position, col = new Float32Array(p.count * 3), c = new THREE.Color(), n = (x: number, z: number) => Math.sin(x * 0.011) * Math.cos(z * 0.013) + 0.5 * Math.sin(x * 0.027 + 1.3) * Math.sin(z * 0.023 + 0.4);
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getY(i), r = Math.hypot(x, z), k = THREE.MathUtils.smoothstep(r, 150, 420), h = k * (18 + 20 * n(x, z)) + (r > 600 ? -(r - 600) * 0.2 : 0); p.setXYZ(i, x, h - (1 - k) * 0.3, z); const f = THREE.MathUtils.smoothstep(n(x * 2.1, z * 2.3), -0.2, 0.5); c.set("#5f7638").lerp(new THREE.Color("#4b6330"), f).toArray(col, i * 3); }
    g.setAttribute("color", new THREE.BufferAttribute(col, 3)); const i = g.index!; for (let t = 0; t < i.count; t += 3) { const v = i.getX(t + 1); i.setX(t + 1, i.getX(t + 2)); i.setX(t + 2, v); } g.computeVertexNormals(); const uv = new Float32Array(p.count * 2); for (let k = 0; k < p.count; k++) { uv[k * 2] = p.getX(k); uv[k * 2 + 1] = p.getZ(k); } g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); return g;
  }, []);
  const ground = useMemo(() => { const g = new THREE.CircleGeometry(160, 72); g.rotateX(-Math.PI / 2); const p = g.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[i * 2] = p.getX(i); uv[i * 2 + 1] = p.getZ(i); } g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); return g; }, []);
  useEffect(() => () => { land.dispose(); ground.dispose(); }, [land, ground]);
  return <>
    <mesh geometry={ground} material={lawn} position={[cx, y, cz]} receiveShadow /><mesh geometry={land} material={hills} position={[cx, y, cz]} />
    {!low && <Grass scene={scene} y={y} />}
    {lib && Object.entries(place.out).map(([k, at]) => <Forest key={k} tree={lib[k]} at={at} shadow />)}{lib && Object.entries(place.back).map(([k, at]) => <Forest key={`b${k}`} tree={lib[k]} at={at} shadow={false} />)}
  </>;
}

/** Grama em folhas de verdade em volta da casa; mais longe, a foto do gramado basta. */
function Grass({ scene, y }: { scene: Scene; y: number }) {
  const mesh = useMemo(() => {
    const v: number[] = [], n: number[] = [], c: number[] = [], r = rnd(97), g = new THREE.BufferGeometry();
    for (let i = 0; i < 9; i++) { const a = r() * 6.28, x = (r() - 0.5) * 0.2, z = (r() - 0.5) * 0.2, h = 0.028 + r() * 0.036, w = 0.0035 + r() * 0.002, lean = 0.02 + r() * 0.035, ca = Math.cos(a), sa = Math.sin(a), P = (t: number, s: number) => [x + ca * w * s * (1 - t * 0.8) - sa * lean * t * t, h * t, z + sa * w * s * (1 - t * 0.8) + ca * lean * t * t]; for (const tri of [[0, -1, 0, 1, 0.55, 1], [0, -1, 0.55, 1, 0.55, -1], [0.55, -1, 0.55, 1, 1, 0]]) for (let k = 0; k < 6; k += 2) { v.push(...P(tri[k], tri[k + 1])); n.push(-sa * 0.25, 0.95, ca * 0.25); const l = 0.8 + 0.35 * tri[k]; c.push(l, l, l * 0.92); } }
    g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(n, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
    const m = sway(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, side: THREE.DoubleSide }), "smoothstep(.0,.08,position.y)*.008", "aae-grass");
    const [a, b] = scene.bounds, base = scene.levels[0].floor, N = 62000, o = new THREE.InstancedMesh(g, m, N), M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color(); let k = 0;
    for (let i = 0; i < N * 1.6 && k < N; i++) { const E = 10, u = r(), w = r(), x = a[0] - E + u * (b[0] - a[0] + 2 * E), z = a[2] - E + w * (b[2] - a[2] + 2 * E), out = Math.max(a[0] - x, x - b[0], a[2] - z, z - b[2], 0) / E; if (r() < out * out || base.some((p) => inside(p, x, -z))) continue; const s = 0.8 + r() * 0.7; M.compose(new THREE.Vector3(x, y - 0.004, z), q.setFromAxisAngle(up, r() * 6.28), new THREE.Vector3(s, s * (1 - out * 0.4), s)); o.setMatrixAt(k, M); o.setColorAt(k, col.setHSL(0.225 + r() * 0.05, 0.42 + r() * 0.14, 0.2 + r() * 0.1)); k++; }
    o.count = k; o.receiveShadow = true; o.layers.set(far); o.raycast = () => {}; o.computeBoundingSphere(); return o;
  }, [scene, y]);
  useEffect(() => () => { mesh.geometry.dispose(); (mesh.material as THREE.Material).dispose(); mesh.dispose(); }, [mesh]);
  return <primitive object={mesh} />;
}

/** Água com fundo aparente: o raio refratado encontra o revestimento da piscina. Profundidade só visual. */
export function water() {
  const m = new THREE.MeshStandardMaterial({ color: "#fff", roughness: 0.04, metalness: 0 });
  patch(m, { outside: true }); const old = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    old.call(m, s, r); s.uniforms.uClock = clock;
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>\nuniform float uClock;
float wv(vec2 p){float t=uClock;return sin(p.x*3.1+t*.9+sin(p.y*2.3+t*.6)*1.3)+sin(p.y*3.7-t*.8+sin(p.x*2.9-t*.5)*1.2)+.5*sin((p.x+p.y)*7.3+t*1.7)+.35*sin((p.x-p.y)*11.-t*2.1);}
float caus(vec2 p){float t=uClock*.7;vec2 q=p*6.5;for(int i=0;i<3;i++)q+=vec2(sin(q.y*1.7+t+float(i)),cos(q.x*1.6-t*.9+float(i)*2.))*.55;return pow(.5+.5*sin(q.x+q.y),5.)+pow(.5+.5*sin(q.x-q.y*1.2),6.);}`)
      .replace("#include <color_fragment>", `vec3 V=normalize(vWPos-cameraPosition);vec2 e=vec2(.03,0.);vec3 wn=normalize(vec3((wv(vWPos.xz-e.xy)-wv(vWPos.xz+e.xy))*.10,1.,(wv(vWPos.xz-e.yx)-wv(vWPos.xz+e.yx))*.10));
vec3 T=refract(V,wn,.75);float len=1.35/max(.15,-T.y);vec2 b=vWPos.xz+T.xz*len;vec2 c=abs(fract(b/.3)-.5),w=fwidth(b/.3);float j=max(smoothstep(.485-w.x,.485+w.x,c.x),smoothstep(.485-w.y,.485+w.y,c.y))*clamp(.12/max(w.x,w.y),0.,1.);
vec3 tile=mix(vec3(.52,.72,.72),vec3(.8,.86,.84),j*.6)*(.86+.3*caus(b));diffuseColor.rgb=tile*exp(-len*vec3(.62,.13,.10));`)
      .replace("#include <normal_fragment_maps>", "normal=normalize((viewMatrix*vec4(wn,0.)).xyz);");
  };
  m.customProgramCacheKey = () => "aae-water"; return m;
}
export const Clock = () => { useFrame((_, dt) => { if (!matchMedia("(prefers-reduced-motion: reduce)").matches) clock.value += Math.min(dt, 0.1); }); return null; };
export const isLow = () => (quality.low = matchMedia("(pointer: coarse)").matches || innerWidth < 768);
