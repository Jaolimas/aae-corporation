"""Building -> scene.json, model.glb, plantas SVG, relatório de fidelidade e testes automáticos."""
import io
import json
import math
from html import escape

import numpy as np
import shapely
import trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import polylabel, unary_union

from ..errors import said
from . import solar, staging, styles
from .ifc import from_ifc
from .model import Building, ModelError, Residence, find_missing, from_residence, polygons

BODY = 0.20
NOTICE = "Visualização de projeto. Não substitui documento executivo nem validação de profissional habilitado."
Y_UP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)


def load(data: bytes, filename: str) -> Building:
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "ifc":
        b = from_ifc(data)
    elif ext == "json":
        try:
            r = Residence.model_validate_json(data)
        except ValueError as e:
            errs = getattr(e, "errors", lambda: [])()
            msg = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'modelo'}: {said(x)}" for x in errs[:5]) or str(e)
            raise ModelError(f"JSON fora do formato aae.residence/1. {msg}") from e
        b = from_residence(r)
    else:
        raise ModelError("Envie o modelo em IFC ou em JSON aae.residence/1. RVT e DWG precisam ser exportados para IFC.")
    if not b.parts:
        raise ModelError("O modelo não tem paredes, lajes nem outros elementos para desenhar.")
    find_missing(b)
    return b


def ring(p: Polygon) -> dict:
    r = lambda cs: [[round(x, 3), round(y, 3)] for x, y in list(cs)[:-1]]
    return {"outer": r(p.exterior.coords), "holes": [r(h.coords) for h in p.interiors]}


def walkable(b: Building, lid: str):
    doors = [d.rect(d.thickness * 1.6 + 0.1) for d in b.doors if d.level == lid]
    stairs = [s.polygon() for s in b.stairs if lid in (s.from_level, s.to_level)]
    floor = unary_union([*b.floors.get(lid, []), *(r.polygon for r in b.rooms if r.level == lid), *doors])
    voids = unary_union(b.voids.get(lid, []))
    blocked = unary_union([b.wall_union(lid).difference(unary_union(doors)), *b.obstacles.get(lid, [])])
    area = unary_union([floor.difference(voids).buffer(0.01), *stairs]).difference(blocked)
    return area.buffer(-BODY, join_style="mitre").buffer(0)


def _reach(b: Building, walk: dict, spawns: dict) -> set[str]:
    """Ambientes alcançáveis a pé a partir da entrada, passando por portas e escadas."""
    import networkx as nx
    g = nx.Graph()
    comps = {l: polygons(w) for l, w in walk.items()}
    def comp(l, pt):
        c = comps.get(l) or []
        i = min(range(len(c)), key=lambda k: c[k].distance(Point(pt)), default=None)
        return (l, i) if i is not None and c[i].distance(Point(pt)) < 0.6 else None
    g.add_nodes_from((l, i) for l, c in comps.items() for i in range(len(c)))
    for s in b.stairs:
        a, z = comp(s.from_level, s.start), comp(s.to_level, s.end)
        if a and z:
            g.add_edge(a, z)
    where = {rid: comp(l, p) for rid, (l, p) in spawns.items()}
    if not where:
        return set()
    best = max(nx.connected_components(g), key=lambda c: sum(w in c for w in where.values()))
    return {r for r, w in where.items() if w in best}


def build(b: Building, briefing: dict | None = None, approved: bool = False) -> dict:
    walk = {l.id: walkable(b, l.id) for l in b.levels}
    # --- malhas por pavimento e categoria
    scene, nodes, groups = trimesh.Scene(), [], {}
    for p in b.parts:
        solo = p.category in ("element", "water") or p.color
        groups.setdefault((p.category, p.level, p.id if solo else None), []).append(p)
    def add(cat, level, mesh, **extra):
        n = f"n{len(nodes)}"
        mesh = mesh.copy()
        mesh.unmerge_vertices()  # faces planas: normais por face
        mesh.apply_transform(Y_UP)
        mesh.visual = trimesh.visual.ColorVisuals()
        scene.add_geometry(mesh, node_name=n, geom_name=n)
        nodes.append({"node": n, "category": cat, "level": level, **extra})
    for (cat, level, solo), ps in groups.items():
        mesh = trimesh.util.concatenate([p.mesh for p in ps])
        if solo:
            add(cat, level, mesh, id=ps[0].id, name=ps[0].name, color=ps[0].color, kind=ps[0].kind, island=_free_standing(b, ps[0]), room=_room_of(b, ps[0]))
        elif cat == "wall_ext":  # face de dentro recebe o acabamento interno, a de fora o da fachada
            inner = _faces_inside(b, level, mesh)
            for name, mask in (("wall_int", inner), ("wall_ext", ~inner)):
                if mask.any():
                    add(name, level, mesh.submesh([np.flatnonzero(mask)], append=True, repair=False), kind="split")
        else:
            add(cat, level, mesh)
    rooms, spawns, items = [], {}, []
    for r in b.rooms:
        l = b.level(r.level)
        flat = trimesh.creation.extrude_polygon(shapely.simplify(r.polygon, 0.002), 0.004)
        flat.apply_translation([0, 0, l.elevation + 0.001])
        add("floor", r.level, flat, room=r.id)
        if r.type != "terrace":
            top = trimesh.creation.extrude_polygon(shapely.simplify(r.polygon, 0.002), 0.01)
            top.apply_translation([0, 0, l.elevation + l.height - 0.24])
            add("ceiling", r.level, top, room=r.id)
        free = max(polygons(walk[r.level].intersection(r.polygon)), key=lambda p: p.area, default=None)
        spawn = None
        if free is not None and free.area > 0.05:
            pt = polylabel(free, 0.05)
            spawn = [round(pt.x, 3), round(pt.y, 3)]
            spawns[r.id] = (r.level, spawn)
        x0, y0, x1, y1 = r.polygon.bounds
        rooms.append({"id": r.id, "name": r.name, "type": r.type, "level": r.level, "polygon": ring(r.polygon), "area": round(r.polygon.area, 2),
                      "size": [round(x1 - x0, 2), round(y1 - y0, 2)], "height": l.height, "spawn": spawn,
                      "devices": [d["id"] for d in b.devices if d["level"] == r.level and r.polygon.buffer(0.1).contains(Point(d["position"][:2]))]})
        items += staging.stage(b, r, walk[r.level])
    reachable = _reach(b, walk, spawns)
    glb = scene.export(file_type="glb")
    bounds = scene.bounds
    essential = [m for m in b.missing if m["essential"]]
    faithful = approved and not essential
    style = styles.for_project(briefing or {})
    data = {
        "format": "aae.scene/1", "name": b.name, "demo": b.demo, "source_format": b.source_format,
        "notice": NOTICE if faithful else f"Prévia aproximada. {NOTICE}", "fidelity": "source_faithful" if faithful else "approximate",
        "bounds": bounds.round(3).tolist(), "north_deg": b.north_deg, "sun": solar.scene_suns(b.latitude, b.longitude, b.north_deg),
        "levels": [{"id": l.id, "name": l.name, "elevation": l.elevation, "height": l.height, "walkable": [ring(p) for p in polygons(shapely.simplify(walk[l.id], 0.005))],
                    "walls": [ring(p) for p in polygons(b.wall_union(l.id))], "floor": [ring(p) for p in polygons(unary_union(b.floors.get(l.id, [])))]} for l in b.levels],
        "rooms": rooms,
        "doors": [{"id": d.id, "name": d.name, "level": d.level, "x": round(d.center[0], 3), "y": round(d.center[1], 3), "angle": round(d.angle, 4), "width": round(d.width, 3),
                   "height": round(d.height, 3), "thickness": d.thickness, "hinge": d.hinge, "swing": d.swing, "type": d.type} for d in b.doors if d.leaf],
        "passages": [{"id": d.id, "level": d.level, "x": round(d.center[0], 3), "y": round(d.center[1], 3), "angle": round(d.angle, 4), "width": round(d.width, 3), "thickness": d.thickness} for d in b.doors if not d.leaf],
        "windows": [{"id": w.id, "level": w.level, "x": round(w.center[0], 3), "y": round(w.center[1], 3), "angle": round(w.angle, 4), "width": round(w.width, 3), "sill": round(w.sill, 3), "thickness": w.thickness} for w in b.windows],
        "coverings": [{"id": f"{w.id}-{k}", "kind": k, "window": w.id, "level": w.level, "x": round(w.center[0], 3), "y": round(w.center[1], 3), "angle": round(w.angle, 4),
                       "width": w.width, "height": w.height, "sill": w.sill, "side": _inside(b, w), "thickness": w.thickness} for w in [*b.windows, *b.doors] for k in w.coverings],
        "stairs": [{"id": s.id, "from": s.from_level, "to": s.to_level, "start": s.start, "end": s.end, "width": s.width, "z0": s.z0, "z1": s.z1} for s in b.stairs],
        "devices": b.devices, "nodes": nodes, "styles": style, "material_roles": styles.ROLES, "staging": items,
    }
    report = _report(b, data, glb, reachable, approved)
    return {"scene": data, "glb": glb, "plans": {l.id: plan_svg(data, l.id) for l in b.levels}, "report": report}


def _faces_inside(b: Building, level: str, mesh) -> np.ndarray:
    rooms = unary_union([r.polygon for r in b.rooms if r.level == level and r.type != "terrace"]).buffer(0.15)
    return shapely.contains_xy(rooms, *(mesh.triangles_center + mesh.face_normals * 0.08)[:, :2].T)


def _room_of(b: Building, p) -> str | None:
    (x0, y0, _), (x1, y1, _) = p.mesh.bounds
    c = Point((x0 + x1) / 2, (y0 + y1) / 2)
    return next((r.id for r in b.rooms if r.level == p.level and r.polygon.buffer(0.1).contains(c)), None)


def _free_standing(b: Building, p) -> bool:
    """Bancada solta das paredes, como uma ilha."""
    (x0, y0, _), (x1, y1, _) = p.mesh.bounds
    return p.kind == "counter" and b.wall_union(p.level).distance(shapely.box(x0, y0, x1, y1)) > 0.3


def _inside(b: Building, w) -> int:
    """Lado do ambiente interno em relação à janela: +1 ou -1 na normal."""
    n = (-math.sin(w.angle), math.cos(w.angle))
    for side in (1, -1):
        p = Point(w.center[0] + n[0] * side * 0.5, w.center[1] + n[1] * side * 0.5)
        if any(r.level == w.level and r.type != "terrace" and r.polygon.contains(p) for r in b.rooms):
            return side
    return 1


def _report(b: Building, s: dict, glb: bytes, reachable: set, approved: bool) -> dict:
    checks = []
    def check(name, ok, detail="", critical=True):
        checks.append({"name": name, "ok": bool(ok), "critical": critical, "detail": detail})
    got = {"levels": len(s["levels"]), "rooms": len(s["rooms"]), "doors": len(s["doors"]), "windows": len(s["windows"]), "stairs": len(s["stairs"])}
    src = b.source_counts
    for k, label, crit in (("levels", "Pavimentos", True), ("rooms", "Ambientes", True), ("doors", "Portas", True), ("windows", "Janelas", True), ("stairs", "Escadas", False)):
        check(f"{label} iguais aos da origem", got[k] == src[k], f"origem {src[k]}, experiência {got[k]}", crit)
    dev = {r["id"]: abs(r["area"] - b.source_areas[r["id"]]) / max(b.source_areas[r["id"]], 0.01) * 100 for r in s["rooms"] if r["id"] in b.source_areas}
    worst, names = max(dev.values(), default=0), {r["id"]: r["name"] for r in s["rooms"]}
    check("Áreas com desvio de até 0,5%", worst <= 0.5, f"maior desvio {worst:.2f}%" + (f" em {names[max(dev, key=dev.get)]}" if worst > .5 else ""))
    back = trimesh.load(io.BytesIO(glb), file_type="glb")
    names = set(back.graph.nodes_geometry)
    check("Modelo GLB abre com todos os elementos", all(n["node"] in names for n in s["nodes"]), f"{len(names)} malhas")
    walk = {l["id"]: unary_union([Polygon(p["outer"], p["holes"]) for p in l["walkable"]]) for l in s["levels"]}
    check("Destinos em área caminhável", all(walk[r["level"]].buffer(0.02).contains(Point(r["spawn"])) for r in s["rooms"] if r["spawn"]))
    lost = [r["name"] for r in s["rooms"] if r["id"] not in reachable]
    check("Ambientes ligados por portas e escadas", not lost, "sem acesso a pé: " + ", ".join(lost) if lost else f"{len(reachable)} ambientes ligados", False)
    known = {d["id"] for d in b.devices}
    check("Controles correspondem a itens da origem", all(d["id"] in known for d in s["devices"]) and len(s["coverings"]) == sum(len(w.coverings) for w in [*b.windows, *b.doors]),
          f"{len(s['devices'])} dispositivos, {len(s['coverings'])} cortinas e persianas")
    check("Cinco estilos presentes", len(s["styles"]) == 5, ", ".join(v["name"] for v in s["styles"].values() if v["status"] == "pending") or "todos prontos")
    tris, n = sum(len(g.faces) for g in back.geometry.values()), len(s["nodes"])
    check("Metas de desempenho", n <= 400 and tris <= 1_500_000 and len(glb) <= 40e6, f"{n} malhas, {tris} triângulos, {len(glb) / 1e6:.1f} MB", False)
    return {"fidelity": s["fidelity"], "approved_source": approved, "passed": all(c["ok"] for c in checks if c["critical"]), "checks": checks,
            "missing": b.missing + ([] if approved else [{"item": "Aprovação do modelo", "why": "O arquivo de origem ainda não foi aprovado.", "essential": True}]),
            "notes": b.notes + ["O mobiliário é ambientação ilustrativa e pode ser desligado."], "counts": got, "sun_computed": s["sun"]["computed"]}


# --- Plantas -----------------------------------------------------------------
def plan_svg(s: dict, lid: str) -> str:
    l = next(x for x in s["levels"] if x["id"] == lid)
    x0, y0, x1, y1 = s["bounds"][0][0], -s["bounds"][1][2], s["bounds"][1][0], -s["bounds"][0][2]
    m, k = 1.0, 100
    X, Y = lambda x: round((x - x0 + m) * k, 1), lambda y: round((y1 - y + m) * k, 1)
    path = lambda p: " ".join("M" + "L".join(f"{X(a)} {Y(b)}" for a, b in r) + "Z" for r in [p["outer"], *p["holes"]])
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {round((x1 - x0 + 2 * m) * k)} {round((y1 - y0 + 2 * m) * k)}" font-family="sans-serif">',
         f"<title>{escape(s['name'])}: {escape(l['name'])}</title><desc>{escape(s['notice'])} 1 unidade = 1 cm.</desc>"]
    o += [f'<path d="{path(p)}" fill="#eceae5"/>' for p in l["floor"]]
    o += [f'<path d="{path(r["polygon"])}" fill="#f8f6f1"/>' for r in s["rooms"] if r["level"] == lid]
    o += [f'<path d="{path(p)}" fill="#2a3238" fill-rule="evenodd"/>' for p in l["walls"]]
    for w in s["windows"]:
        if w["level"] == lid:
            c, sn = math.cos(w["angle"]) * w["width"] / 2, math.sin(w["angle"]) * w["width"] / 2
            o.append(f'<path d="M{X(w["x"] - c)} {Y(w["y"] - sn)}L{X(w["x"] + c)} {Y(w["y"] + sn)}" stroke="#fff" stroke-width="7"/>')
    for d in s["doors"]:
        if d["level"] == lid:
            sg = 1 if d["hinge"] == "start" else -1
            u, n = (math.cos(d["angle"]), math.sin(d["angle"])), (-math.sin(d["angle"]) * d["swing"], math.cos(d["angle"]) * d["swing"])
            hx, hy, w = d["x"] - u[0] * sg * d["width"] / 2, d["y"] - u[1] * sg * d["width"] / 2, d["width"]
            if d["type"] == "hinged":
                e, f = (hx + n[0] * w, hy + n[1] * w), (hx + u[0] * sg * w, hy + u[1] * sg * w)
                sweep = 1 if sg * d["swing"] > 0 else 0
                o.append(f'<path d="M{X(hx)} {Y(hy)}L{X(e[0])} {Y(e[1])}A{w * k} {w * k} 0 0 {sweep} {X(f[0])} {Y(f[1])}" fill="none" stroke="#2a3238" stroke-width="2"/>')
    for r in s["rooms"]:
        if r["level"] == lid:
            c = polylabel(Polygon(r["polygon"]["outer"]), 0.1)
            fs = max(13, min(26, r["size"][0] * k / max(len(r["name"]), 6) * 1.3))
            o.append(f'<text x="{X(c.x)}" y="{Y(c.y)}" text-anchor="middle" font-size="{fs:.0f}" fill="#2a3238">{escape(r["name"])}'
                     f'<tspan x="{X(c.x)}" dy="1.25em" font-size="{fs * .85:.0f}" fill="#5b666c">{str(r["area"]).replace(".", ",")} m²</tspan></text>')
    return "".join(o) + "</svg>"


# --- Análises usadas pelos agentes -------------------------------------------
def summary(b: Building) -> dict:
    return {"name": b.name, "format": b.source_format, "demo": b.demo, "counts": b.source_counts,
            "levels": [{"name": l.name, "elevation_m": l.elevation, "height_m": l.height, "rooms": [
                {"name": r.name, "type": r.type, "area_m2": round(r.polygon.area, 2)} for r in b.rooms if r.level == l.id]} for l in b.levels],
            "doors": [{"name": d.name, "level": d.level, "width_m": round(d.width, 2)} for d in b.doors],
            "windows": [{"name": w.name, "level": w.level, "width_m": round(w.width, 2), "height_m": round(w.height, 2)} for w in b.windows],
            "devices": [{"name": d["name"], "kind": d["kind"], "level": d["level"]} for d in b.devices], "missing": b.missing, "notes": b.notes}


def quantities(b: Building) -> dict:
    per = lambda f: {l.name: round(f(l.id), 2) for l in b.levels}
    ww = b.wall_quantities
    out = {"room_area_m2": per(lambda i: sum(r.polygon.area for r in b.rooms if r.level == i)),
           "floor_slab_area_m2": per(lambda i: unary_union(b.floors.get(i, [])).area),
           "wall_volume_m3": per(lambda i: sum(w["volume"] or 0 for w in ww if w["level"] == i)),
           "doors": per(lambda i: sum(d.level == i and d.leaf for d in b.doors)), "windows": per(lambda i: sum(w.level == i for w in b.windows)),
           "window_area_m2": per(lambda i: sum(w.width * w.height for w in b.windows if w.level == i)),
           "criteria": ["Ambientes medidos pelo contorno interno do modelo", "Volume de parede com vãos descontados; encontros de paredes contados nas duas"]}
    if ww and all("net_area" in w for w in ww):
        out["wall_net_area_m2"] = per(lambda i: sum(w["net_area"] for w in ww if w["level"] == i))
        out["wall_gross_area_m2"] = per(lambda i: sum(w["gross_area"] for w in ww if w["level"] == i))
    if any(w["volume"] is None for w in ww):
        out["criteria"].append(f"{sum(w['volume'] is None for w in ww)} paredes sem sólido fechado ficaram fora do volume")
    return out


def clashes(data: bytes, filename: str, tolerance_m=0.01) -> dict:
    """IFC: estrutura e paredes contra instalações, e estrutura contra esquadrias. JSON AAE: elementos contra portas e entre si."""
    found, scope = [], ""
    if filename.lower().endswith(".ifc"):
        from .ifc import meshes_of, open_ifc
        f = open_ifc(data)
        t = lambda *cs: list({e.id(): e for c in cs for e in f.by_type(c)}.values())
        st, mep, opn = t("IfcBeam", "IfcColumn", "IfcFooting", "IfcSlab"), t("IfcDistributionElement"), t("IfcDoor", "IfcWindow")
        meshes, open_solids = meshes_of(f), set()
        for a, z, label, sev in ((st, mep, "estrutura x instalações", "alta"), (t("IfcBeam", "IfcColumn"), opn, "estrutura x esquadrias", "alta"),
                                 (t("IfcWall"), mep, "paredes x instalações", "média")):
            for ea in a:
                for eb in z:
                    ma, mb = meshes.get(ea.id()), meshes.get(eb.id())
                    if ma is None or mb is None or (np.minimum(ma.bounds[1], mb.bounds[1]) - np.maximum(ma.bounds[0], mb.bounds[0])).min() <= tolerance_m:
                        continue
                    bad = [e for e, m in ((ea, ma), (eb, mb)) if not m.is_volume]
                    if bad:
                        open_solids.update(e.GlobalId for e in bad)
                        continue
                    x = trimesh.boolean.intersection([ma, mb], engine="manifold")
                    if x.is_empty or x.extents.min() <= tolerance_m:
                        continue
                    found.append({"type": label, "severity": sev, "a": f"{ea.is_a()} {ea.Name or ''} ({ea.GlobalId})", "b": f"{eb.is_a()} {eb.Name or ''} ({eb.GlobalId})",
                                  "volume_m3": round(float(x.volume), 5), "point": [round(float(v), 2) for v in x.bounds.mean(0)]})
        scope = f"{len(st)} elementos estruturais, {len(mep)} de instalações, {len(opn)} esquadrias"
        if open_solids:
            scope += f". {len(open_solids)} elementos sem sólido fechado não puderam ser verificados"
    else:
        b = load(data, filename)
        r = Residence.model_validate_json(data)
        el = [(e, Polygon(e.footprint)) for e in r.elements]
        for i, (e, p) in enumerate(el):
            for d in b.doors:
                if d.level == e.level and e.base < d.height and (x := p.intersection(d.rect(d.width))).area > tolerance_m:
                    found.append({"type": "elemento x abertura de porta", "severity": "alta", "a": e.name, "b": d.name, "overlap_m2": round(x.area, 3)})
            for f2, q in el[i + 1:]:
                if e.level == f2.level and max(e.base, f2.base) < min(e.base + e.height, f2.base + f2.height) and (x := p.intersection(q)).area > tolerance_m:
                    found.append({"type": "elemento x elemento", "severity": "média", "a": e.name, "b": f2.name, "overlap_m2": round(x.area, 3)})
        scope = f"{len(el)} elementos fixos e {len(b.doors)} portas. Este formato não contém estrutura nem instalações"
    return {"count": len(found), "tolerance_m": tolerance_m, "scope": scope, "clashes": found[:300]}


def to_json(x) -> bytes:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode()
