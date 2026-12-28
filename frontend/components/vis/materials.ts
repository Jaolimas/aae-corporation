import * as THREE from "three";
import { loading, tick } from "./loading";
import index from "@/public/materials/index.json";
import type { Material } from "@/lib/scene";

/** Materiais fotografados (cor, relevo e brilho) aplicados em medida real: cada foto sabe quantos metros cobre. */
type Info = { size: number; avg: number[]; rough: number; mirror?: boolean };
const INFO = index as Record<string, Info>;
type Set3 = { map: THREE.Texture; normalMap: THREE.Texture; roughnessMap: THREE.Texture };
const cache = new Map<string, Set3>();
export const quality = { low: false, aniso: 8 };

export const clock = { value: 0 };
/** Dados comuns a todos os materiais: ambiente refletido, alcance das luminárias e contraluz dos tecidos. */
export const shared = {
  uBoxOn: { value: 0 }, uBoxMin: { value: new THREE.Vector3() }, uBoxMax: { value: new THREE.Vector3() }, uBoxPos: { value: new THREE.Vector3() },
  lampMin: { value: Array.from({ length: 8 }, () => new THREE.Vector3(1, 1, 1)) }, lampMax: { value: Array.from({ length: 8 }, () => new THREE.Vector3(-1, -1, -1)) }, uBack: { value: 0 },
  /** Equilíbrio de branco da câmera, como o olho faz ao entrar em casa. */
  uWB: { value: new THREE.Vector3(1, 1, 1) },
};

const dot1 = (rgba: number[]) => { const t = new THREE.Texture(new ImageData(new Uint8ClampedArray(rgba), 1, 1) as unknown as HTMLImageElement); t.needsUpdate = true; return t; };
export function loadImage(t: THREE.Texture, url: string, max: number, done?: () => void) {
  tick(1); const run = loading.run; // foto pedida numa visita anterior não conta nesta
  const size = quality.low ? max / 2 : max, opt = { imageOrientation: "flipY", premultiplyAlpha: "none", colorSpaceConversion: "none" } as ImageBitmapOptions;
  fetch(url).then((r) => { if (!r.ok) throw new Error(url); return r.blob(); }).then(async (b) => {
    let img = await createImageBitmap(b, opt);
    if (img.width > size) { const s = await createImageBitmap(img, { resizeWidth: size, resizeHeight: Math.round((img.height * size) / img.width), resizeQuality: "high", premultiplyAlpha: "none", colorSpaceConversion: "none" }); img.close(); img = s; }
    t.dispose(); t.image = img; t.flipY = false; t.needsUpdate = true; done?.();
  }).catch(() => {}).finally(() => { if (run === loading.run) tick(-1); });
}
function photo(id: string): Set3 {
  const got = cache.get(id); if (got) return got;
  const i = INFO[id], make = (rgba: number[], file: string, srgb: boolean, max: number) => {
    const t = dot1(rgba); t.wrapS = t.wrapT = i.mirror ? THREE.MirroredRepeatWrapping : THREE.RepeatWrapping; t.repeat.setScalar(1 / i.size); t.anisotropy = quality.aniso;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace; loadImage(t, `/materials/${id}/${file}.webp`, max); return t;
  };
  const avg = new THREE.Color(i.avg[0], i.avg[1], i.avg[2]).convertLinearToSRGB(), k = (v: number) => Math.round(v * 255);
  const s = { map: make([k(avg.r), k(avg.g), k(avg.b), 255], "color", true, 2048), normalMap: make([128, 128, 255, 255], "normal", false, quality.low ? 1024 : 2048), roughnessMap: make([k(i.rough), k(i.rough), k(i.rough), 255], "rough", false, 1024) };
  cache.set(id, s); return s;
}
export function disposePhotos() { for (const s of cache.values()) Object.values(s).forEach((t) => t.dispose()); cache.clear(); loading.total = loading.left = 0; loading.run++; }

const C = THREE.ShaderChunk, sub = (chunk: string, a: string, b: string) => { if (!chunk.includes(a)) throw new Error(`Trecho ausente no motor 3D: ${a}`); return chunk.replaceAll(a, b); };
const HEAD = /* glsl */ `
varying vec3 vWPos;
uniform float uBoxOn, uBack; uniform vec3 uBoxMin, uBoxMax, uBoxPos;
#if NUM_POINT_LIGHTS > 0
uniform vec3 lampMin[ NUM_POINT_LIGHTS ]; uniform vec3 lampMax[ NUM_POINT_LIGHTS ];
#endif
float lampIn(vec3 a, vec3 b){ return all(greaterThan(vWPos,a)) && all(lessThan(vWPos,b)) ? 1. : 0.; }
vec3 boxed(vec3 r){
  if (uBoxOn < .5 || any(lessThan(vWPos, uBoxMin - .3)) || any(greaterThan(vWPos, uBoxMax + .3))) return r;
  vec3 k = max((uBoxMax - vWPos) / r, (uBoxMin - vWPos) / r); return normalize(vWPos + r * min(min(k.x, k.y), k.z) - uBoxPos);
}
uniform vec2 uTile; uniform float uSize, uCalm; uniform vec3 uAvg;
vec2 h22(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031,.1030,.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
vec2 tuv, tdx, tdy;
`;
const ENV = sub(C.envmap_physical_pars_fragment, "reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );", "reflectVec = boxed( transformDirectionByInverseViewMatrix( reflectVec, viewMatrix ) );");
const LAMPS = sub(sub(C.lights_fragment_begin, "isInsideLightProbeGrid( probeWorldPos, probeWorldNormal, probesMin[ i ], probesMax[ i ], probesResolution[ i ] )", "all( greaterThan( vWPos, probesMin[ i ] - .35 ) ) && all( lessThan( vWPos, probesMax[ i ] + .35 ) )"), "getPointLightInfo( pointLight, geometryPosition, directLight );", "getPointLightInfo( pointLight, geometryPosition, directLight ); directLight.color *= lampIn( lampMin[ i ], lampMax[ i ] );");
// Dentro da casa a luz difusa vem das sondas; o céu só ilumina o que está fora
const IN = sub(C.lights_fragment_maps, "irradiance += getIBLIrradiance( geometryNormal );", `
  #if NUM_LIGHT_PROBE_GRIDS > 0
    if (probeGrid < 0) irradiance += getIBLIrradiance( geometryNormal );
  #else
    irradiance += getIBLIrradiance( geometryNormal );
  #endif`);
const OUT = sub(LAMPS, "if ( probeGrid == UNROLLED_LOOP_INDEX )", "if ( false )");
const grad = (chunk: string, map: string, uv: string) => sub(chunk, `texture2D( ${map}, ${uv} )`, `textureGrad( ${map}, tuv, tdx, tdy )`);

export type Look = { outside?: boolean; double?: boolean; translucent?: boolean; bump?: number; fade?: boolean; clear?: boolean };
export function patch(mat: THREE.MeshStandardMaterial, o: Look & { tile?: number[] | null; size?: number; avg?: number[]; calm?: number } = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared, { uTile: { value: new THREE.Vector2(...((o.tile ?? [1, 1]) as [number, number])) }, uSize: { value: o.size ?? 1 }, uCalm: { value: o.calm ?? 0 }, uAvg: { value: new THREE.Vector3(...((o.avg ?? [1, 1, 1]) as [number, number, number])) } });
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWPos;").replace("#include <project_vertex>", "#include <project_vertex>\nvWPos=(modelMatrix*vec4(transformed,1.)).xyz;");
    let f = s.fragmentShader.replace("#include <common>", `#include <common>\n${HEAD}`).replace("#include <envmap_physical_pars_fragment>", ENV)
      .replace("#include <lights_fragment_begin>", o.outside ? OUT : LAMPS).replace("#include <lights_fragment_maps>", o.outside ? C.lights_fragment_maps : IN);
    if (mat.map) f = f.replace("#include <map_fragment>", `tuv=vMapUv;tdx=dFdx(vMapUv);tdy=dFdy(vMapUv);float joint=0.;
      ${o.tile ? "{vec2 c=vMapUv*uSize/uTile,i=floor(c),e=min(fract(c),1.-fract(c))*uTile,w=fwidth(c)*uTile;tuv+=h22(i);vec2 j=(1.-smoothstep(vec2(.0009),.0016+w,e))*clamp(.004/max(w,vec2(1e-5)),0.,1.);joint=max(j.x,j.y);}" : ""}
      ${o.fade ? "float far=smoothstep(14.,70.,length(vViewPosition));float macro=.86+.28*(sin(vWPos.x*.21+sin(vWPos.z*.17)*1.7)*.5+.5)*(sin(vWPos.z*.13+sin(vWPos.x*.11)*2.)*.5+.5);" : ""}
      ${sub(grad(C.map_fragment, "map", "vMapUv"), "diffuseColor *= sampledDiffuseColor;", (o.fade ? "sampledDiffuseColor.rgb=mix(sampledDiffuseColor.rgb,textureGrad(map,tuv*.071,tdx*.071,tdy*.071).rgb,far*.85);" : "") + "sampledDiffuseColor.rgb = mix( sampledDiffuseColor.rgb, uAvg, uCalm ); diffuseColor *= sampledDiffuseColor;")}
 diffuseColor.rgb*=1.-.42*joint; ${o.fade ? "diffuseColor.rgb*=macro;" : ""}`)
      .replace("#include <roughnessmap_fragment>", `${grad(C.roughnessmap_fragment, "roughnessMap", "vRoughnessMapUv")}
 roughnessFactor=min(1.,roughnessFactor+.5*joint);`)
      .replace("#include <normal_fragment_maps>", grad(C.normal_fragment_maps, "normalMap", "vNormalMapUv"));
    if (o.translucent) f = f.replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*uBack;");
    if (o.clear) f = f.replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\nreflectedLight.directSpecular=vec3(0.);reflectedLight.directDiffuse=vec3(0.);");
    s.fragmentShader = f;
  };
  mat.customProgramCacheKey = () => `aae${o.outside ? "o" : "i"}${o.tile ? "t" : ""}${o.translucent ? "b" : ""}${o.fade ? "f" : ""}${o.clear ? "c" : ""}${mat.map ? "m" : ""}`;
  return mat;
}

const RELIEF: Record<string, number> = { plaster: 0.35, travertine: 0.4, travertine_vein: 0.35, herringbone: 0.6, grass: 1.2 };
export function surface(m: Material, o: Look = {}) {
  const i = m.texture ? INFO[m.texture] : undefined, color = new THREE.Color(m.color);
  const mat = new THREE.MeshStandardMaterial({ color, roughness: m.roughness, metalness: m.metalness, side: o.double ? THREE.DoubleSide : THREE.FrontSide });
  if (i) {
    Object.assign(mat, photo(m.texture!)); mat.normalScale.setScalar(o.bump ?? RELIEF[m.texture!] ?? 0.7);
    mat.color.set("#fff"); if (m.tint) mat.color.setRGB(color.r / i.avg[0], color.g / i.avg[1], color.b / i.avg[2]);
    mat.roughness = m.roughness / i.rough;
  }
  return patch(mat, { ...o, tile: m.tile, size: i?.size, avg: i?.avg, calm: m.texture === "plaster" ? 0.78 : 0 });
}
export const plain = (color: string, roughness = 0.8, metalness = 0): Material => ({ color, texture: null, label: "", finish: "", kind: "plain", roughness, metalness });

type Axis = 0 | 1 | 2;
/** Coordenadas em metros pela face dominante. `grain` é o eixo do veio: por padrão x no chão e horizontal nas paredes. */
export function applyUV(g: THREE.BufferGeometry, grain?: Axis, off: [number, number] = [0, 0]) {
  const p = g.attributes.position, idx = g.index, uv = new Float32Array(p.count * 2), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), tri = idx ? idx.count / 3 : p.count / 3;
  for (let t = 0; t < tri; t++) {
    const id = [0, 1, 2].map((k) => (idx ? idx.getX(t * 3 + k) : t * 3 + k)); a.fromBufferAttribute(p, id[0]); b.fromBufferAttribute(p, id[1]).sub(a); c.fromBufferAttribute(p, id[2]).sub(a); b.cross(c);
    const n = [Math.abs(b.x), Math.abs(b.y), Math.abs(b.z)], d = n[1] >= n[0] && n[1] >= n[2] ? 1 : n[0] > n[2] ? 0 : 2; let u: Axis = d === 0 ? 2 : 0, v: Axis = d === 1 ? 2 : 1; if (v === grain) [u, v] = [v, u];
    for (const k of id) { const q = [p.getX(k), p.getY(k), p.getZ(k)]; uv[k * 2] = q[u] + off[0]; uv[k * 2 + 1] = q[v] + off[1]; }
  }
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); return g;
}
