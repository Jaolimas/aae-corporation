import { create } from "zustand";
import type { Scene } from "@/lib/scene";

export type View = "plan" | "model" | "walk";
export type Time = "day" | "sunset" | "night";
type S = {
  scene: Scene | null; view: View; style: string; time: Time; level: string; roof: boolean; furniture: boolean; room: string | null; on: Record<string, boolean>; open: Record<string, boolean>;
  here: string; probe: string | null; part: string | null; lit: number; door: string | null; jump: { room: string; n: number } | null; preset: { id: "iso" | "top" | "room"; n: number }; stick: { x: number; y: number };
  init: (s: Scene) => void; set: (p: Partial<S>) => void; toggle: (id: string) => void; flip: (id: string) => void; select: (room: string | null) => void; setView: (v: View) => void; enter: (level: string) => void;
};

export const useVis = create<S>((set, get) => ({
  scene: null, view: "model", style: "", time: "day", level: "", roof: true, furniture: true, room: null, on: {}, open: {}, here: "", probe: null, lit: 0, door: null, jump: null, part: null, preset: { id: "iso", n: 0 }, stick: { x: 0, y: 0 },
  init: (scene) => set({
    scene, view: "model", time: "day", roof: true, furniture: true, room: null, here: "", probe: null, lit: 0, door: null, jump: null, preset: { id: "iso", n: 0 }, stick: { x: 0, y: 0 },
    style: scene.styles["signature-residence"]?.status === "ready" ? "signature-residence" : Object.keys(scene.styles)[0], level: scene.levels.at(-1)!.id,
    on: Object.fromEntries(scene.devices.filter((d) => d.kind === "light").map((d) => [d.id, true])), open: Object.fromEntries(scene.coverings.map((c) => [c.id, true])),
  }),
  set, toggle: (id) => set((s) => ({ on: { ...s.on, [id]: !s.on[id] } })), flip: (id) => set((s) => ({ open: { ...s.open, [id]: !s.open[id] } })),
  select: (room) => {
    const { scene, view, preset, jump } = get(), r = scene?.rooms.find((x) => x.id === room);
    if (!r) return set({ room: null });
    if (view === "walk") return set({ room, jump: { room: r.id, n: (jump?.n ?? 0) + 1 } });
    set({ room, level: r.level, ...(view === "model" ? { roof: false, preset: { id: "room", n: preset.n + 1 } } : {}) });
  },
  /** Começa o passeio no andar escolhido. */
  enter: (level) => { const { scene } = get(), rs = scene!.rooms.filter((r) => r.level === level && r.spawn), r = rs.find((x) => x.type === "living") ?? rs.find((x) => x.type === "hall") ?? rs.find((x) => x.type !== "terrace") ?? rs[0]; if (r) { set({ room: r.id }); get().setView("walk"); } },
  setView: (view) => {
    const { scene, room, jump, level } = get();
    const was = get().view, at = scene?.rooms.find((r) => r.id === room)?.level;
    if (view !== "walk") return set({ ...(view === "plan" && at ? { level: at } : {}), ...(view === "model" && was === "walk" ? { room: null, roof: true, level: scene!.levels.at(-1)!.id, preset: { id: "iso", n: get().preset.n + 1 } } : {}), view, door: null, probe: null, stick: { x: 0, y: 0 } });
    const first = scene!.rooms.find((r) => r.id === room && r.spawn) ?? scene!.rooms.find((r) => r.type === "living" && r.spawn) ?? scene!.rooms.find((r) => r.level === level && r.spawn) ?? scene!.rooms.find((r) => r.spawn);
    if (first) set({ view, jump: { room: first.id, n: (jump?.n ?? 0) + 1 } });
  },
}));
