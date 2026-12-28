// Gera as árvores do cenário padrão com ez-tree (MIT) e grava só a geometria e as texturas usadas. Uso: node scripts/arvores.mjs
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import sharp from "sharp";
globalThis.document ??= { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, style: {} }) };
const { Tree } = await import("@dgreenheck/ez-tree");
const lib = join(import.meta.dirname, "../node_modules/@dgreenheck/ez-tree/src/lib/assets"), out = join(import.meta.dirname, "../public/trees"); await mkdir(out, { recursive: true });
const index = {};
for (const [id, preset, seed, height, bark, leaf, tweak] of [["oak", "Oak Medium", 35729, 9.5, "oak", "oak", [1.7, 0.95]], ["ash", "Ash Medium", 1203, 11, "oak", "ash", [1.5, 0.95]], ["aspen", "Aspen Medium", 881, 10, "birch", "aspen", [4.5, 0.8]], ["bush", "Bush 1", 77, 1.3, "oak", "ash"]]) {
  const t = new Tree(); t.loadPreset(preset); t.options.seed = seed; if (id !== "bush") { t.options.leaves.count = Math.round(t.options.leaves.count * tweak[0]); t.options.leaves.size *= tweak[1]; } t.generate();
  const parts = []; let at = 0, k = 0, top = 0; const chunks = [];
  for (const m of [t.branchesMesh, t.leavesMesh]) { m.geometry.computeBoundingBox(); top = Math.max(top, m.geometry.boundingBox.max.y); } k = height / top;
  for (const [name, m] of [["bark", t.branchesMesh], ["leaves", t.leavesMesh]]) {
    const g = m.geometry, n = g.attributes.position.count, P = Float32Array.from(g.attributes.position.array, (v) => v * k), N = Int8Array.from({ length: n * 4 }, (_, i) => (i % 4 === 3 ? 0 : Math.round(g.attributes.normal.array[((i / 4) | 0) * 3 + (i % 4)] * 127))), U = Float32Array.from(g.attributes.uv.array), I = Uint32Array.from(g.index.array);
    const p = { name, count: n, tris: I.length / 3 }; for (const [key, a] of [["position", P], ["normal", N], ["uv", U], ["index", I]]) { p[key] = [at, a.length]; chunks.push(Buffer.from(a.buffer)); at += a.byteLength; } parts.push(p);
  }
  await writeFile(join(out, `${id}.bin`), Buffer.concat(chunks)); index[id] = { height, bark, leaf, parts }; console.log(id, parts.map((p) => `${p.name} ${p.tris} tri`).join(", "), (at / 1e6).toFixed(2), "MB");
}
for (const b of ["oak", "birch"]) { await sharp(join(lib, `bark/${b}_color_1k.jpg`)).resize(512).webp({ quality: 80 }).toFile(join(out, `bark_${b}.webp`)); await sharp(join(lib, `bark/${b}_normal_1k.jpg`)).resize(512).webp({ quality: 85 }).toFile(join(out, `bark_${b}_n.webp`)); }
for (const l of ["oak", "ash", "aspen"]) await sharp(join(lib, `leaves/${l}_color.png`)).resize(256, 256, { fit: "inside" }).modulate(l === "aspen" ? { hue: 42, saturation: 0.8, brightness: 0.85 } : {}).webp({ quality: 85, alphaQuality: 95 }).toFile(join(out, `leaf_${l}.webp`));
await writeFile(join(out, "index.json"), JSON.stringify(index));
