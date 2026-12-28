// Converte os materiais originais (Poly Haven e ambientCG, licença CC0) para os arquivos leves em public/materials.
// Uso: node scripts/materiais.mjs <pasta com tex/, acg/ extraído e hdr/>
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import sharp from "sharp";

const src = process.argv[2], out = join(import.meta.dirname, "../public/materials");
// id: [origem, lado real em metros, resolução]
const LIST = {
  herringbone: ["ph:herringbone_parquet", 3.4, 2048], oak_planks: ["ph:laminate_floor_02", 1.7, 2048], dark_planks: ["ph:oak_wood_planks", 1.2, 2048],
  walnut: ["ph:walnut_veneer", 1.8, 2048], smoked_oak: ["ph:white_oak_veneer", 0.5, 1024], oak: ["ph:oak_veneer_01", 1.83, 2048], ash: ["ph:ash_veneer", 1, 1024],
  plaster: ["ph:painted_plaster_wall", 2, 1024], linen: ["ph:rough_linen", 0.27, 1024], boucle: ["ph:curly_teddy_natural", 0.336, 1024], wool: ["ph:poly_wool_herringbone", 0.27, 1024], leather: ["ph:fabric_leather_01", 0.4, 1024], weave: ["ph:hessian_380", 0.274, 1024],
  carrara: ["acg:Marble012", 2.4, 2048], marquina: ["acg:Marble016", 2.4, 2048], botticino: ["acg:Marble020", 2.4, 2048], statuario: ["acg:Marble021", 2.4, 2048], travertine: ["acg:Travertine009", 2, 2048], travertine_vein: ["acg:Travertine004", 2, 2048],
  grass: ["acg:Grass004", 2.2, 2048],
};
// Veio sempre na horizontal da imagem; couro sem a costura; Carrara sem dominante azul
const TURN = new Set(["walnut", "oak", "smoked_oak"]), CROP = { leather: [0.27, 0.71] }, GREY = { carrara: 0.75 };
const lin = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const index = {};
await Promise.all(Object.entries(LIST).map(async ([id, [ref, size, px]]) => {
  const [lib, name] = ref.split(":"), dir = join(out, id);
  const f = lib === "ph" ? { color: `tex/${name}/Diffuse.jpg`, normal: `tex/${name}/nor_gl.jpg`, rough: `tex/${name}/arm.jpg`, ao: `tex/${name}/arm.jpg` } : { color: `acg/${name}_2K-JPG_Color.jpg`, normal: `acg/${name}_2K-JPG_NormalGL.jpg`, rough: `acg/${name}_2K-JPG_Roughness.jpg` };
  await mkdir(dir, { recursive: true });
  const meta = await sharp(join(src, f.color)).metadata();
  const open = (k) => { let i = sharp(join(src, f[k])); if (CROP[id]) { const w = Math.round(meta.width * CROP[id][1]); i = i.extract({ left: Math.round(meta.width * CROP[id][0]), top: 0, width: w, height: w }); } i = i.resize(px, px); return TURN.has(id) ? i.rotate(90) : i; };
  let color = await open("color").removeAlpha().toColourspace("srgb").raw().toBuffer();
  if (f.ao) { const ao = await open("ao").extractChannel(0).raw().toBuffer(); for (let i = 0; i < ao.length; i++) { const k = 0.35 + (0.65 * ao[i]) / 255; for (let c = 0; c < 3; c++) color[i * 3 + c] *= k; } }
  if (GREY[id]) for (let i = 0; i < color.length; i += 3) { const l = color[i] * 0.21 + color[i + 1] * 0.72 + color[i + 2] * 0.07; for (let c = 0; c < 3; c++) color[i + c] += (l - color[i + c]) * GREY[id]; }
  const avg = [0, 0, 0]; for (let i = 0; i < color.length; i += 3) for (let c = 0; c < 3; c++) avg[c] += lin(color[i + c]);
  let normal = open("normal");
  if (TURN.has(id)) { const n = await normal.removeAlpha().raw().toBuffer(); for (let i = 0; i < n.length; i += 3) { const x = n[i]; n[i] = n[i + 1]; n[i + 1] = 255 - x; } normal = sharp(n, { raw: { width: px, height: px, channels: 3 } }); }
  let rough = open("rough"); rough = f.ao ? rough.extractChannel(1) : rough.greyscale(); const rb = await rough.clone().raw().toBuffer(); let rm = 0; for (const v of rb) rm += v / rb.length;
  await Promise.all([sharp(color, { raw: { width: px, height: px, channels: 3 } }).webp({ quality: 80 }).toFile(join(dir, "color.webp")), normal.webp({ quality: 86, smartSubsample: true }).toFile(join(dir, "normal.webp")), rough.resize(px / 2).webp({ quality: 78 }).toFile(join(dir, "rough.webp"))]);
  index[id] = { size: +(size * (CROP[id]?.[1] ?? 1)).toFixed(3), mirror: CROP[id] ? true : undefined, avg: avg.map((v) => +(v / (color.length / 3)).toFixed(5)), rough: +(rm / 255).toFixed(3) };
}));
await writeFile(join(out, "index.json"), JSON.stringify(Object.fromEntries(Object.entries(index).sort()), null, 1));

// Céus: fundo nítido, que também gera a luz ambiente
function rgbe(b) {
  let p = b.indexOf("\n\n") + 2; const e = b.indexOf("\n", p), [, h, , w] = b.toString("ascii", p, e).split(" "), W = +w, H = +h, o = new Float32Array(W * H * 3); p = e + 1; const row = new Uint8Array(W * 4);
  for (let y = 0; y < H; y++) { p += 4; for (let c = 0; c < 4; c++) for (let x = 0; x < W;) { let n = b[p++]; if (n > 128) { n -= 128; row.fill(b[p++], c * W + x, c * W + x + n); } else { row.set(b.subarray(p, p + n), c * W + x); p += n; } x += n; }
    for (let x = 0; x < W; x++) { const m = row[3 * W + x] ? 2 ** (row[3 * W + x] - 136) : 0; for (let c = 0; c < 3; c++) o[(y * W + x) * 3 + c] = row[c * W + x] * m; } }
  return { W, H, o };
}
const sky = join(out, "../sky"); await mkdir(sky, { recursive: true }); const info = {};
for (const [id, name] of [["day", "kloofendal_48d_partly_cloudy_puresky"], ["sunset", "qwantani_sunset_puresky"], ["night", "qwantani_moonrise_puresky"]]) {
  const { W, H, o } = rgbe(await readFile(join(src, `hdr/${name}.hdr`))), k = W / 512, w = 512, h = H / k, s = new Float32Array(w * h * 3); let best = 0, at = [0, 0]; const lum = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) for (let c = 0; c < 3; c++) s[(y * w + x) * 3 + c] += o[((y * k + j) * W + x * k + i) * 3 + c] / (k * k); const q = (y * w + x) * 3, l = s[q] * 0.21 + s[q + 1] * 0.72 + s[q + 2] * 0.07; if (y < h / 2) lum.push(l); if (l > best) { best = l; at = [x, y]; } }
  lum.sort((a, b) => a - b); const med = lum[lum.length >> 1], hor = [0, 0, 0]; for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) hor[c] += s[((h / 2 - 3) * w + x) * 3 + c] / w;
  // Fundo: metade de cima do céu, com realces comprimidos (x / (1 + x)) para caber em 8 bits
  const px = Buffer.alloc(W * (H / 2 + 64) * 3), ex = 0.6 / med; for (let i = 0; i < px.length; i++) { const v = o[i] * ex, t = v / (1 + v); px[i] = Math.min(255, 255 * (t <= 0.0031308 ? 12.92 * t : 1.055 * t ** (1 / 2.4) - 0.055)); }
  await sharp(px, { raw: { width: W, height: H / 2 + 64, channels: 3 } }).webp({ quality: 84 }).toFile(join(sky, `${id}.webp`));
  info[id] = { exposure: +ex.toFixed(4), median: +med.toFixed(4), sunAzimuth: +((at[0] / w) * 360).toFixed(1), sunElevation: +(90 - (at[1] / h) * 180).toFixed(1), horizon: hor.map((v) => +v.toFixed(4)), rows: H / 2 + 64, height: H };
}
await writeFile(join(sky, "index.json"), JSON.stringify(info, null, 1)); console.log(info);

// Modelos de ambientação: mesma geometria, texturas menores
const models = join(out, "../models");
for (const [id, px] of Object.entries({ modern_arm_chair_01: 1024, potted_plant_02: 1024, ceramic_vase_01: 512, ceramic_vase_02: 512, ceramic_vase_04: 512, })) {
  const d = join(src, "mod", id), to = join(models, id); await mkdir(to, { recursive: true });
  const g = JSON.parse(await readFile(join(d, `${id}.gltf`), "utf8"));
  for (const b of g.buffers) { const n = b.uri.split("/").pop(); await writeFile(join(to, n), await readFile(join(d, b.uri))); b.uri = n; }
  for (const i of g.images ?? []) { const n = i.uri.split("/").pop().replace(/\.\w+$/, ".webp"); await sharp(join(d, i.uri)).resize(px, px, { fit: "inside" }).webp({ quality: 82 }).toFile(join(to, n)); i.uri = n; i.mimeType = "image/webp"; }
  await writeFile(join(to, "model.gltf"), JSON.stringify(g));
}
