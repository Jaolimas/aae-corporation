import { inside, type Door, type Scene } from "./scene.ts";

/** Colisão do passeio. Espelha as regras do gerador: corpo de 0,20 m, degrau máximo de 0,45 m, escada como rampa. */
export const EYE = 1.6, BODY = 0.2, STEP = 0.45;
export type Spot = { x: number; y: number; z: number; level: string };
type State = { open: Record<string, boolean>; furniture: boolean };

/** Vão livre de uma porta de correr aberta: as folhas ficam recolhidas do lado da dobradiça. */
export const isStacked = (d: Door) => d.type === "sliding" && d.width >= 1.6;

function doorBlocks(d: Door, open: boolean, x: number, y: number) {
  const dx = x - d.x, dy = y - d.y, c = Math.cos(d.angle), s = Math.sin(d.angle), along = dx * c + dy * s, across = -dx * s + dy * c;
  if (Math.abs(across) > d.thickness / 2 + BODY * 0.6 || Math.abs(along) > d.width / 2 + 0.02) return false;
  if (!open) return true;
  return isStacked(d) && (d.hinge === "start" ? along < BODY : along > -BODY);
}

/** Piso sob o ponto, se for possível chegar ali a partir da altura atual. */
export function floorAt(s: Scene, x: number, y: number, z: number): { z: number; level: string } | null {
  let best: { z: number; level: string } | null = null, ramp = false;
  const take = (h: number, level: string) => { if (Math.abs(h - z) <= STEP && (!best || Math.abs(h - z) < Math.abs(best.z - z))) best = { z: h, level }; };
  for (const st of s.stairs) {
    const vx = st.end[0] - st.start[0], vy = st.end[1] - st.start[1], L = Math.hypot(vx, vy), t = ((x - st.start[0]) * vx + (y - st.start[1]) * vy) / (L * L), off = Math.abs((x - st.start[0]) * -vy + (y - st.start[1]) * vx) / L;
    if (t < 0 || t > 1 || off > st.width / 2 + 0.01) continue;
    const h = st.z0 + (st.z1 - st.z0) * t, side = off <= st.width / 2 - BODY * 0.9;
    if (side) take(h, t < 0.5 ? st.from : st.to);
    // Dentro da projeção da escada só a rampa sustenta, no trecho entre os dois pisos
    if (z > st.z0 - STEP && z < st.z1 + STEP) ramp = true;
  }
  if (ramp) return best;
  for (const l of s.levels) if (Math.abs(l.elevation - z) <= STEP && l.walkable.some((p) => inside(p, x, y))) take(l.elevation, l.id);
  return best;
}

export function blocked(s: Scene, st: State, level: string, x: number, y: number) {
  if (s.doors.some((d) => d.level === level && doorBlocks(d, !!st.open[d.id], x, y))) return true;
  if (!st.furniture) return false;
  return s.staging.some((f) => {
    if (f.level !== level || f.kind === "rug" || f.kind === "art") return false;
    const dx = x - f.x, dy = y - f.y, c = Math.cos(f.angle), n = Math.sin(f.angle);
    return Math.abs(dx * c + dy * n) < f.w / 2 + BODY * 0.8 && Math.abs(-dx * n + dy * c) < f.d / 2 + BODY * 0.8;
  });
}

export function move(s: Scene, st: State, p: Spot, dx: number, dy: number): Spot {
  const stuck = blocked(s, st, p.level, p.x, p.y);
  const go = (x: number, y: number) => { const f = floorAt(s, x, y, p.z); return f && (stuck || !blocked(s, st, f.level, x, y)) ? { x, y, ...f } : null; };
  return go(p.x + dx, p.y + dy) ?? go(p.x + dx, p.y) ?? go(p.x, p.y + dy) ?? p;
}

/** Ponto livre mais próximo do ponto de chegada do ambiente. */
export function arrive(s: Scene, st: State, roomId: string): Spot | null {
  const r = s.rooms.find((x) => x.id === roomId), l = s.levels.find((x) => x.id === r?.level);
  if (!r?.spawn || !l) return null;
  for (let d = 0; d < 4; d += 0.1) for (let a = 0; a < (d ? 24 : 1); a++) {
    const x = r.spawn[0] + d * Math.cos((a * Math.PI) / 12), y = r.spawn[1] + d * Math.sin((a * Math.PI) / 12);
    if (inside(r.polygon, x, y) && l.walkable.some((p) => inside(p, x, y)) && !blocked(s, st, l.id, x, y)) return { x, y, z: l.elevation, level: l.id };
  }
  return { x: r.spawn[0], y: r.spawn[1], z: l.elevation, level: l.id };
}

export function nearDoor(s: Scene, p: Spot, yaw: number, max = 1.7) {
  let best: Door | undefined, bd = max;
  for (const d of s.doors) if (d.level === p.level) { const dx = d.x - p.x, dy = d.y - p.y, k = Math.max(0, Math.hypot(dx, dy) - (d.type === "sliding" ? d.width / 2 - 0.4 : 0)); if (k < bd && (dx * -Math.sin(yaw) + dy * Math.cos(yaw) > 0 || k < 0.6)) { best = d; bd = k; } }
  return best;
}

/** Melhor ponto para começar a olhar um ambiente: de costas para um canto, com janelas e móveis no quadro. */
export function vantage(s: Scene, st: State, roomId: string): (Spot & { yaw: number }) | null {
  const base = arrive(s, st, roomId), r = s.rooms.find((x) => x.id === roomId), l = s.levels.find((x) => x.id === r?.level); if (!base || !r || !l) return null;
  const ring = r.polygon.outer, xs = ring.map((p) => p[0]), ys = ring.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), near = (x: number, y: number) => x > x0 - 0.5 && x < x1 + 0.5 && y > y0 - 0.5 && y < y1 + 0.5;
  const see: [number, number, number][] = r.type === "terrace" ? s.rooms.filter((o) => o.level === r.level && o.type !== "terrace" && o.spawn).map((o) => [o.spawn![0], o.spawn![1], 1.5]) : [[(x0 + x1) / 2, (y0 + y1) / 2, 1.5], ...s.windows.filter((w) => w.level === l.id && near(w.x, w.y)).map((w): [number, number, number] => [w.x, w.y, 1.2 + w.width * 0.3]), ...s.doors.filter((d) => d.level === l.id && isStacked(d) && near(d.x, d.y)).map((d): [number, number, number] => [d.x, d.y, 1.8])];
  if (st.furniture) for (const f of s.staging) if (f.room === roomId && f.kind !== "rug") see.push([f.x, f.y, 0.5 + Math.min(1.6, f.w * f.d * 0.45)]);
  let best = { ...base, yaw: 0 }, top = -Infinity; const step = Math.max(0.35, Math.min(x1 - x0, y1 - y0) / 9), pts: [number, number][] = [[base.x, base.y]];
  for (let x = x0 + 0.35; x < x1 - 0.3; x += step) for (let y = y0 + 0.35; y < y1 - 0.3; y += step) if (inside(r.polygon, x, y) && l.walkable.some((p) => inside(p, x, y)) && !blocked(s, st, l.id, x, y)) pts.push([x, y]);
  for (const [x, y] of pts) for (let i = 0; i < 24; i++) {
    const yaw = (i * Math.PI) / 12, dx = -Math.sin(yaw), dy = Math.cos(yaw); let score = 0;
    for (const [a, b, w] of see) { const d = Math.hypot(a - x, b - y), c = ((a - x) * dx + (b - y) * dy) / (d || 1); if (c > 0.72) score += w * (d < 1.3 ? -0.4 : Math.min(1, d / 3.2)) * (0.6 + c * 0.4); }
    const tx = dx > 0 ? (x1 - x) / dx : dx < 0 ? (x0 - x) / dx : 99, ty = dy > 0 ? (y1 - y) / dy : dy < 0 ? (y0 - y) / dy : 99; score += Math.min(7, tx, ty) * 0.3 - Math.max(0, 0.6 - Math.min(x - x0, x1 - x, y - y0, y1 - y)) * 0.5;
    if (score > top) { top = score; best = { x, y, z: l.elevation, level: l.id, yaw }; }
  }
  return best;
}
