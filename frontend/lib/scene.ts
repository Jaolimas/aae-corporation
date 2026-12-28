export type Ring = { outer: number[][]; holes: number[][][] };
export type Material = { label: string; finish: string; color: string; texture: string | null; kind: "plain" | "wood" | "marble" | "stone" | "fabric"; roughness: number; metalness: number; tint?: boolean; tile?: number[] | null };
export type Style = { name: string; status: "ready" | "pending"; description: string; materials: Record<string, Material> | null };
export type Level = { id: string; name: string; elevation: number; height: number; walkable: Ring[]; walls: Ring[]; floor: Ring[] };
export type Room = { id: string; name: string; type: string; level: string; polygon: Ring; area: number; size: [number, number]; height: number; spawn: [number, number] | null; devices: string[] };
export type Door = { id: string; name: string; level: string; x: number; y: number; angle: number; width: number; height: number; thickness: number; hinge: "start" | "end"; swing: 1 | -1; type: "hinged" | "sliding" };
export type Covering = { id: string; kind: "curtain" | "blind"; window: string; level: string; x: number; y: number; angle: number; width: number; height: number; sill: number; side: number; thickness: number };
export type Stair = { id: string; from: string; to: string; start: [number, number]; end: [number, number]; width: number; z0: number; z1: number };
export type Device = { id: string; level: string; kind: string; name: string; position: [number, number, number] };
export type Piece = { kind: string; level: string; room: string; x: number; y: number; angle: number; w: number; d: number; seats?: number };
export type Scene = {
  name: string; demo: boolean; notice: string; fidelity: "source_faithful" | "approximate"; bounds: [number[], number[]]; north_deg: number;
  sun: { computed: boolean; day: number[]; sunset: number[]; night: number[] };
  levels: Level[]; rooms: Room[]; doors: Door[]; windows: { id: string; level: string; x: number; y: number; angle: number; width: number; thickness: number; sill?: number }[]; passages?: { id: string; level: string; x: number; y: number; angle?: number; width: number; thickness: number }[]; coverings: Covering[]; stairs: Stair[]; devices: Device[];
  nodes: { node: string; category: string; level: string; room?: string; id?: string; name?: string; color?: string | null; kind?: string; island?: boolean }[]; styles: Record<string, Style>; material_roles?: Record<string, string>; staging: Piece[];
};

const inRing = (r: number[][], x: number, y: number) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > y !== r[j][1] > y && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
export const inside = (p: Ring, x: number, y: number) => inRing(p.outer, x, y) && !p.holes.some((h) => inRing(h, x, y));
export const roomAt = (s: Scene, level: string, x: number, y: number) => s.rooms.find((r) => r.level === level && inside(r.polygon, x, y));

const WET = new Set(["bath", "bathroom", "powder", "wc", "laundry", "kitchen", "service", "gourmet", "pool"]);
export const floorRole = (type?: string) => (type === "terrace" ? "floor_ext" : WET.has(type ?? "") ? "floor_wet" : "floor");
type Node = Scene["nodes"][number];
/** Função do material de cada elemento do modelo. Sem `kind`, vale o nome. */
export function elementRole(n: Node): string {
  const k = n.kind || (/arm[aá]rio|closet|estante/i.test(n.name ?? "") ? "cabinet" : /lareira/i.test(n.name ?? "") ? "fireplace" : /guarda-corpo/i.test(n.name ?? "") ? "railing" : "counter");
  return k === "cabinet" ? "wood" : k === "fireplace" ? "accent" : k === "railing" ? "glass" : "stone";
}
export type Surface = { role: string; label: string; note?: string };
/** O que reveste cada superfície do ambiente, na ordem em que o olho percorre. */
export function surfaces(s: Scene, r: Room): Surface[] {
  const out: Surface[] = [{ role: floorRole(r.type), label: "Piso" }];
  if (r.type !== "terrace") out.push({ role: "wall", label: "Paredes" }, { role: "ceiling", label: "Teto" });
  for (const n of s.nodes) if (n.category === "element" && n.room === r.id && !n.color && elementRole(n) !== "glass") { const role = elementRole(n); out.push({ role, label: n.name || "Elemento" }); if (role === "stone" && !n.island) out.push({ role: "wood", label: "Armários da bancada" }); }
  const near = (x: number, y: number) => r.polygon.outer.some((p, i, a) => { const q = a[(i + 1) % a.length], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, t = Math.max(0, Math.min(1, ((x - p[0]) * (q[0] - p[0]) + (y - p[1]) * (q[1] - p[1])) / (L * L))); return Math.hypot(p[0] + t * (q[0] - p[0]) - x, p[1] + t * (q[1] - p[1]) - y) < 0.35; });
  if (s.doors.some((d) => d.level === r.level && d.type === "hinged" && near(d.x, d.y))) out.push({ role: "door", label: "Portas" });
  if (s.windows.some((d) => d.level === r.level && near(d.x, d.y))) out.push({ role: "frame", label: "Esquadrias" });
  if (s.coverings.some((c) => c.level === r.level && c.kind === "curtain" && near(c.x, c.y))) out.push({ role: "curtain", label: "Cortinas" });
  const has = (...k: string[]) => s.staging.some((p) => p.room === r.id && k.includes(p.kind));
  if (has("sofa", "bed")) out.push({ role: "fabric", label: has("bed") ? "Roupa de cama" : "Sofá" }); if (has("armchair", "dining_table", "bed", "bench")) out.push({ role: "fabric2", label: has("armchair") ? "Poltronas" : has("dining_table") ? "Cadeiras" : "Cabeceira" }); if (has("rug")) out.push({ role: "rug", label: "Tapete" });
  return out.filter((x, i) => out.findIndex((y) => y.role === x.role && y.label === x.label) === i);
}
