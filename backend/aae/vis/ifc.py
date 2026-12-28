"""Importação de IFC2X3 e IFC4 com ifcopenshell. Nada é completado: o que falta vai para a lista de pendências."""
import math
import tempfile
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import MultiPoint, Polygon
from shapely.ops import unary_union

from .model import (Building, DoorInfo, Level, ModelError, Part, RoomInfo, StairInfo, WindowInfo, _window_parts, polygons, room_type)

CATEGORY = [("IfcCurtainWall", "glass"), ("IfcPlate", "glass"), ("IfcMember", "frame"), ("IfcWall", "wall"), ("IfcSlab", "slab"), ("IfcRoof", "roof"),
            ("IfcStairFlight", "stairs"), ("IfcStair", "stairs"), ("IfcRamp", "stairs"), ("IfcColumn", "structure"), ("IfcBeam", "structure"), ("IfcFooting", "structure"),
            ("IfcRailing", "railing"), ("IfcDistributionElement", "mep"), ("IfcFurnishingElement", "element"), ("IfcBuildingElementProxy", "element")]


def open_ifc(data: bytes):
    import ifcopenshell
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.ifc"
        p.write_bytes(data)
        try:
            return ifcopenshell.open(str(p))
        except Exception as e:
            raise ModelError("O arquivo IFC não pôde ser lido. Exporte novamente em IFC4 ou IFC2X3.") from e


def _section(mesh: trimesh.Trimesh, z: float):
    """Polígonos do corte horizontal, em coordenadas do mundo."""
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return []
    rings = [Polygon(d[:, :2]) for d in s.discrete if len(d) >= 4]
    rings = sorted((r.buffer(0) for r in rings if r.area > 1e-4), key=lambda r: -r.area)
    out = None
    for r in rings:  # anel dentro de anel é furo
        out = r if out is None else (out.difference(r) if out.contains(r.representative_point()) else out.union(r))
    return polygons(out) if out is not None else []


def meshes_of(f) -> dict[int, trimesh.Trimesh]:
    """Geometria de cada produto, em metros e coordenadas do mundo."""
    import ifcopenshell.geom
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    meshes: dict[int, trimesh.Trimesh] = {}
    skip = [*f.by_type("IfcOpeningElement"), *f.by_type("IfcSite")]
    it = ifcopenshell.geom.iterator(settings, f, 1, exclude=skip) if skip else ifcopenshell.geom.iterator(settings, f, 1)
    if it.initialize():
        while True:
            s = it.get()
            v = np.array(s.geometry.verts).reshape(-1, 3)
            if len(v):
                meshes[s.id] = trimesh.Trimesh(v, np.array(s.geometry.faces).reshape(-1, 3), process=True)
            if not it.next():
                break
    return meshes


def from_ifc(data: bytes) -> Building:
    import ifcopenshell.util.element as ue
    import ifcopenshell.util.placement as up
    import ifcopenshell.util.unit as uu

    f = open_ifc(data)
    scale = uu.calculate_unit_scale(f)
    meshes = meshes_of(f)
    if not meshes:
        raise ModelError("O IFC não contém geometria 3D.")

    def storey_of(e):
        c = ue.get_container(e)
        while c is not None and not c.is_a("IfcBuildingStorey"):
            c = ue.get_aggregate(c) or ue.get_container(c)
        if c is None:
            a = ue.get_aggregate(e)
            return a if a is not None and a.is_a("IfcBuildingStorey") else (storey_of(a) if a is not None and a.is_a("IfcProduct") and not a.is_a("IfcBuilding") else None)
        return c

    used = {}
    for cls in ("IfcWall", "IfcSpace"):
        for e in f.by_type(cls):
            if (s := storey_of(e)) is not None:
                used[s.id()] = s
    if not used:
        raise ModelError("Nenhum pavimento (IfcBuildingStorey) contém paredes ou ambientes.")
    st = sorted(used.values(), key=lambda s: up.get_storey_elevation(s))
    elev = [up.get_storey_elevation(s) * scale for s in st]
    b = Building((f.by_type("IfcProject")[0].Name or "Residência"), f.schema, [])
    for i, s in enumerate(st):
        if i + 1 < len(st):
            h = elev[i + 1] - elev[i]
        else:
            tops = [meshes[e.id()].bounds[1][2] - elev[i] for c in ("IfcSpace", "IfcWall") for e in f.by_type(c)
                    if e.id() in meshes and (x := storey_of(e)) is not None and x.id() == s.id()]
            h = max(tops, default=0)
        if not 1.8 < h < 15:
            raise ModelError(f"Altura do pavimento {s.Name or i + 1} fora do esperado ({h:.2f} m). Verifique os níveis e a unidade do IFC.")
        b.levels.append(Level(id=f"L{i}", name=s.Name or f"Pavimento {i + 1}", elevation=round(elev[i], 4), height=round(h, 4)))
    lid = {s.id(): f"L{i}" for i, s in enumerate(st)}

    def level_for(e, z):
        s = storey_of(e)
        if s is not None and s.id() in lid:
            return lid[s.id()]
        below = [l for l in b.levels if l.elevation <= z + 0.3]
        return (below or b.levels)[-1 if below else 0].id

    done = set()
    wall_meshes: dict[str, list] = {}
    for cls, cat in CATEGORY:
        for e in f.by_type(cls):
            if e.id() in done or e.id() not in meshes:
                continue
            done.add(e.id())
            m, c = meshes[e.id()], cat
            lv = level_for(e, m.bounds[0][2])
            if c == "slab":
                kind = ue.get_predefined_type(e)
                c = "roof" if kind == "ROOF" else "slab"
                if c == "slab":
                    top = m.bounds[1][2]
                    lv = min(b.levels, key=lambda l: abs(l.elevation - top)).id
                    if top > b.levels[-1].elevation + 1.5:
                        c = "roof"
                    else:
                        hit = _section(m, top - min(0.02, (top - m.bounds[0][2]) / 2))
                        b.floors.setdefault(lv, []).extend(hit)
            if c == "wall":
                ext = ue.get_pset(e, "Pset_WallCommon", "IsExternal")
                wall_meshes.setdefault(lv, []).append(m)
                b.walls.setdefault(lv, []).extend(_section(m, min(b.level(lv).elevation + 1.0, (m.bounds[0][2] + m.bounds[1][2]) / 2)))
                b.wall_quantities.append({"id": e.GlobalId, "level": lv, "external": bool(ext), "volume": float(abs(m.volume)) if m.is_watertight else None})
                c = "wall_ext" if ext else "wall_int"
            if c in ("structure", "element") and m.bounds[0][2] < b.level(lv).elevation + 1.0 and m.bounds[1][2] > b.level(lv).elevation + 0.3:
                b.obstacles.setdefault(lv, []).append(MultiPoint(m.vertices[:, :2]).convex_hull)
            b.parts.append(Part(c, "roof" if c == "roof" else lv, m, e.GlobalId, e.Name or ""))

    for e in f.by_type("IfcSpace"):
        if e.id() not in meshes:
            continue
        m = meshes[e.id()]
        lv = level_for(e, m.bounds[0][2])
        ps = _section(m, (m.bounds[0][2] + m.bounds[1][2]) / 2)
        if ps:
            p, name = max(ps, key=lambda q: q.area), e.LongName or e.Name or "Ambiente"
            b.rooms.append(RoomInfo(e.GlobalId, name, lv, room_type(name), p))
            decl = next((v for ps_ in ue.get_psets(e, qtos_only=True).values() for k, v in ps_.items() if k == "NetFloorArea"), None)
            b.source_areas[e.GlobalId] = float(decl) * uu.calculate_unit_scale(f, "AREAUNIT") if decl else p.area

    def opening(e):
        m, M = meshes[e.id()], up.get_local_placement(e.ObjectPlacement)
        x = M[:2, 0] / (np.linalg.norm(M[:2, 0]) or 1)
        uv = np.c_[m.vertices[:, :2] @ x, m.vertices[:, :2] @ np.array([-x[1], x[0]])]
        lo, hi = uv.min(0), uv.max(0)
        c = (lo + hi) / 2
        center = tuple(float(q) for q in c[0] * x + c[1] * np.array([-x[1], x[0]]))
        return m, center, math.atan2(x[1], x[0]), float((e.OverallWidth or 0) * scale) or float(hi[0] - lo[0])
    for e in f.by_type("IfcDoor"):
        if e.id() in meshes:
            m, c, a, w = opening(e)
            lv = level_for(e, m.bounds[0][2])
            b.doors.append(DoorInfo(e.GlobalId, e.Name or "Porta", lv, c, a, w, float(m.bounds[1][2] - m.bounds[0][2]), 0.25))
    for e in f.by_type("IfcWindow"):
        if e.id() in meshes:
            m, c, a, w = opening(e)
            lv = level_for(e, m.bounds[0][2])
            win = WindowInfo(e.GlobalId, e.Name or "Janela", lv, c, a, w, float(m.bounds[1][2] - m.bounds[0][2]),
                             float(m.bounds[0][2] - b.level(lv).elevation), 0.2)
            b.windows.append(win)
            _window_parts(b, win)
            b.walls.setdefault(lv, []).append(_oriented_window(win))
    seen = set()
    for e in [*f.by_type("IfcStairFlight"), *f.by_type("IfcStair")]:
        parent = ue.get_aggregate(e)
        if e.id() not in meshes or (parent is not None and parent.id() in seen):
            continue
        seen.add(e.id())
        s = _stair(b, e.GlobalId, meshes[e.id()])
        if s:
            b.stairs.append(s)
            b.voids.setdefault(s.to_level, [])
        else:
            b.missing.append({"item": f"Escada {e.Name or e.GlobalId}", "essential": False,
                              "why": "O lance não liga dois pavimentos em linha reta; o acesso será pela lista de destinos."})
    for e in f.by_type("IfcLightFixture"):
        if e.id() in meshes:
            c = meshes[e.id()].bounds.mean(0)
            lv = level_for(e, c[2])
            b.devices.append({"id": e.GlobalId, "level": lv, "kind": "light", "name": e.Name or "Luminária",
                              "position": [float(c[0]), float(c[1]), float(c[2] - b.level(lv).elevation)]})
    ctx = next((c for c in f.by_type("IfcGeometricRepresentationContext", include_subtypes=False) if getattr(c, "TrueNorth", None)), None)
    if ctx:
        x, y = ctx.TrueNorth.DirectionRatios[:2]
        b.north_deg = math.degrees(math.atan2(x, y))
    site = next(iter(f.by_type("IfcSite")), None)
    if site and site.RefLatitude and site.RefLongitude:
        dms = lambda t: sum(v / k for v, k in zip(t, (1, 60, 3600, 3.6e9)))
        b.latitude, b.longitude = dms(site.RefLatitude), dms(site.RefLongitude)
    b.source_counts = {"levels": len(st), "rooms": len(f.by_type("IfcSpace")), "doors": len(f.by_type("IfcDoor")),
                       "windows": len(f.by_type("IfcWindow")), "stairs": len(f.by_type("IfcStair")) or len(f.by_type("IfcStairFlight"))}
    if b.doors:
        b.notes.append("O sentido de abertura das portas não é lido do IFC: a animação é ilustrativa.")
    if b.windows:
        b.notes.append("Esquadrias são representadas pelas dimensões do vão, sem o perfil do fabricante.")
    return b


def _oriented_window(w: WindowInfo):
    from .model import oriented
    return oriented(w.center, w.angle, w.width, w.thickness)


def _stair(b: Building, sid: str, m: trimesh.Trimesh) -> StairInfo | None:
    z0, z1 = m.bounds[:, 2]
    lo = min(b.levels, key=lambda l: abs(l.elevation - z0))
    hi = min(b.levels, key=lambda l: abs(l.elevation - z1))
    if lo.elevation >= hi.elevation:
        return None
    # Sentido da subida: reta pelos centros de cada degrau (média ponderada pela área de cada nível)
    up_faces = m.face_normals[:, 2] > 0.7
    c, w = m.triangles_center[up_faces], m.area_faces[up_faces]
    levels = np.round(c[:, 2], 2)
    treads = np.array([np.average(c[levels == z], axis=0, weights=w[levels == z]) for z in np.unique(levels)])
    if len(treads) < 3:
        return None
    A = np.c_[treads[:, :2] - treads[:, :2].mean(0)]
    _, _, vt = np.linalg.svd(A)
    d = vt[0] * (1 if (treads[-1, :2] - treads[0, :2]) @ vt[0] > 0 else -1)
    along, off = A @ d, np.abs(A @ np.array([-d[1], d[0]]))
    k = np.polyfit(along, treads[:, 2], 1)
    if off.max() > 0.15 or k[0] < 0.2 or np.abs(np.polyval(k, along) - treads[:, 2]).max() > 0.45:
        return None  # lance em L, U ou curvo
    p = np.array([-d[1], d[0]])
    a, t = m.vertices[:, :2] @ d, m.vertices[:, :2] @ p
    mid = (t.min() + t.max()) / 2
    return StairInfo(sid, lo.id, hi.id, tuple(map(float, a.min() * d + mid * p)), tuple(map(float, a.max() * d + mid * p)),
                     float(t.max() - t.min()), lo.elevation, hi.elevation)
