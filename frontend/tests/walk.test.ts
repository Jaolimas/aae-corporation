import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import test from "node:test";
import { inside, roomAt, type Scene } from "../lib/scene.ts";
import { arrive, blocked, floorAt, move, nearDoor, type Spot } from "../lib/walk.ts";

// Cena gerada agora pelo mesmo código do servidor, a partir da residência de demonstração
const py = process.env.AAE_PYTHON ?? "python";
const s: Scene = JSON.parse(execFileSync(py, ["-c", "import json,sys;from aae import demo;from aae.vis import build;b=build.load(json.dumps(demo.residence()).encode(),'c.json');sys.stdout.buffer.write(build.to_json(build.build(b)['scene']))"], { maxBuffer: 1e8 }).toString());
const allOpen = { open: Object.fromEntries(s.doors.map((d) => [d.id, true])), furniture: true }, closed = { open: {}, furniture: true };
const key = (p: Spot) => `${p.level}:${Math.round(p.x / 0.1)}:${Math.round(p.y / 0.1)}:${Math.round(p.z / 0.3)}`;

/** Explora tudo que uma pessoa alcança andando em passos de 10 cm. */
function explore(st: typeof allOpen, start: string) {
  const first = arrive(s, st, start)!, seen = new Map([[key(first), first]]), q = [first];
  while (q.length) { const p = q.pop()!; for (const [dx, dy] of [[0.1, 0], [-0.1, 0], [0, 0.1], [0, -0.1]]) { const n = move(s, st, p, dx, dy), k = key(n); if (!seen.has(k)) { seen.set(k, n); q.push(n); } } }
  return [...seen.values()];
}
const spots = explore(allOpen, "estar");

test("todos os ambientes são alcançados andando, inclusive pela escada", () => {
  const rooms = new Set(spots.map((p) => roomAt(s, p.level, p.x, p.y)?.id));
  assert.deepEqual(s.rooms.filter((r) => r.spawn && !rooms.has(r.id)).map((r) => r.name), []);
});
test("nunca atravessa paredes nem flutua", () => {
  for (const p of spots) {
    const l = s.levels.find((x) => x.id === p.level)!, stair = s.stairs.some((t) => p.z > t.z0 + 0.001 && p.z < t.z1 - 0.001);
    assert.ok(stair || Math.abs(p.z - l.elevation) < 0.46);
    if (!stair) assert.ok(!l.walls.some((w) => inside(w, p.x, p.y)), JSON.stringify(p));
  }
});
test("porta fechada bloqueia; aberta libera", () => {
  assert.ok(explore(closed, "estar").length < spots.length);
  const d = s.doors.find((x) => x.type === "hinged")!;
  assert.ok(blocked(s, closed, d.level, d.x, d.y) && !blocked(s, allOpen, d.level, d.x, d.y));
});
test("chegada em cada ambiente é livre", () => {
  for (const r of s.rooms.filter((x) => x.spawn)) { const p = arrive(s, closed, r.id)!; assert.equal(roomAt(s, p.level, p.x, p.y)?.id, r.id); assert.ok(!blocked(s, closed, p.level, p.x, p.y), r.name); }
});
test("porta próxima aparece quando se olha para ela", () => {
  const d = s.doors.find((x) => x.type === "hinged")!, n = [-Math.sin(d.angle), Math.cos(d.angle)], p = { x: d.x + n[0], y: d.y + n[1], z: 0, level: d.level };
  assert.equal(nearDoor(s, p, Math.atan2(n[0], -n[1]))?.id, d.id);
});
test("escadas empilhadas: a de baixo não prende quem sobe a de cima", () => {
  const a = s.stairs[0], h = a.z1 - a.z0, tall = { ...s, stairs: [a, { ...a, id: "b", from: a.to, to: "L9", z0: a.z1, z1: a.z1 + h }] } as Scene;
  const x = a.start[0] + (a.end[0] - a.start[0]) * 0.1, y = a.start[1] + (a.end[1] - a.start[1]) * 0.1, f = floorAt(tall, x, y, a.z1 + 0.05);
  assert.equal(f?.level, a.to); assert.ok(Math.abs(f!.z - (a.z1 + h * 0.1)) < 0.001);
  assert.ok(Math.abs(floorAt(tall, x, y, a.z0 + 0.05)!.z - (a.z0 + h * 0.1)) < 0.001);
});
