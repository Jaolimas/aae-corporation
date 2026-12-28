"""Mobiliário ilustrativo. Não é projeto: só ocupa espaço livre, longe das portas e sem fechar passagens."""
import math

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .model import Building, RoomInfo, oriented, polygons


def _connected(area: Polygon, points: list) -> bool:
    """As portas do ambiente continuam ligadas entre si?"""
    if len(points) < 2:
        return True
    parts = polygons(area.buffer(0.02))
    home = {min(range(len(parts)), key=lambda i: parts[i].distance(p)) for p in points} if parts else set()
    return len(home) == 1


def _art(b: Building, r: RoomInfo, items: list, keep) -> None:
    """Um quadro na maior parede livre de portas e janelas."""
    pts = list(r.polygon.exterior.coords) if r.polygon.exterior.is_ccw else list(r.polygon.exterior.coords)[::-1]
    glazed = unary_union([oriented(w.center, w.angle, w.width, 1.2) for w in b.windows if w.level == r.level] or [Polygon()])
    for a, c in sorted(zip(pts, pts[1:]), key=lambda e: -math.dist(*e)):
        L = math.dist(a, c)
        if L < 2.4:
            break
        t = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
        for f in (0.5, 0.3, 0.7):
            pos = (a[0] + t[0] * L * f - t[1] * 0.03, a[1] + t[1] * L * f + t[0] * 0.03)
            p = oriented(pos, math.atan2(t[1], t[0]), 1.5, 0.04)
            if not p.intersects(keep) and not p.intersects(glazed):
                items.append({"kind": "art", "level": r.level, "room": r.id, "x": round(pos[0], 3), "y": round(pos[1], 3), "angle": round(math.atan2(t[1], t[0]), 4), "w": 1.5, "d": 0.04})
                return


def stage(b: Building, r: RoomInfo, walk) -> list[dict]:
    room = r.polygon.buffer(-0.05)
    doors = [d for d in b.doors if d.level == r.level and r.polygon.distance(Point(d.center)) < 0.6]
    stairs = [s.polygon().buffer(0.7) for s in b.stairs if r.level in (s.from_level, s.to_level)]
    keep = unary_union([d.rect(2 * (d.width if d.leaf and d.type == 'hinged' else 0.85)) for d in doors] + stairs + b.obstacles.get(r.level, []) + b.voids.get(r.level, []))
    windows = [w for w in b.windows if w.level == r.level and r.polygon.distance(Point(w.center)) < 0.6 and w.sill < 0.6]
    items: list[dict] = []
    solid: list[Polygon] = []

    def put(kind, c, ang, w, d, flat=False, against=()) -> bool:
        p = oriented(c, ang, w, d)
        if not room.buffer(0.03).contains(p) or p.intersects(keep) or (not flat and any(p.intersection(s).area > 1e-3 for s in solid)):
            return False
        if not flat:
            free = walk.intersection(r.polygon.buffer(0.3)).difference(unary_union([*solid, p]).buffer(0.2))
            if not _connected(free, [Point(x.center) for x in doors]):
                return False
            solid.append(p)
        items.append({"kind": kind, "level": r.level, "room": r.id, "x": round(float(c[0]), 3), "y": round(float(c[1]), 3),
                      "angle": round(ang, 4), "w": round(w, 3), "d": round(d, 3)})
        return True

    def along_walls(kind, w, d, avoid_windows=True):
        """Encosta a peça na parede mais longa que a comporta. Devolve (centro, normal, tangente, ângulo)."""
        pts = np.array(r.polygon.exterior.coords)
        if not r.polygon.exterior.is_ccw:
            pts = pts[::-1]
        edges = sorted(((pts[i], pts[i + 1]) for i in range(len(pts) - 1)), key=lambda e: -np.linalg.norm(e[1] - e[0]))
        for a, c in edges:
            L = np.linalg.norm(c - a)
            if L < w + 0.1:
                continue
            t = (c - a) / L
            n = np.array([-t[1], t[0]])
            for f in (0.5, 0.35, 0.65, 0.2, 0.8):
                if not w / 2 + 0.06 <= f * L <= L - w / 2 - 0.06:
                    continue
                pos = a + t * L * f + n * (d / 2 + 0.07)
                if avoid_windows and any(math.dist(pos, x.center) < (w + x.width) / 2 and abs(np.dot(np.array(x.center) - a, n)) < 0.4 for x in windows):
                    continue
                ang = math.atan2(t[1], t[0])
                if put(kind, tuple(pos), ang, w, d):
                    return pos, n, t, ang
        return None

    area = r.polygon.area
    c = r.polygon.representative_point() if not r.polygon.contains(r.polygon.centroid) else r.polygon.centroid
    c = np.array([c.x, c.y])
    mrr = r.polygon.minimum_rotated_rectangle
    e = np.array(mrr.exterior.coords)
    sides = [(e[1] - e[0]), (e[2] - e[1])]
    long = max(sides, key=np.linalg.norm)
    ang = math.atan2(long[1], long[0])

    def seating(sofa_w):
        got = along_walls("sofa", sofa_w, 0.95) or along_walls("sofa", sofa_w, 0.95, False)
        if got:
            p, n, t, a = got
            put("rug", tuple(p + n * 1.35), a, sofa_w + 0.6, 2.3, flat=True)
            put("coffee_table", tuple(p + n * 1.35), a, min(1.4, sofa_w * .5), 0.7)
            for s in (-1, 1):
                put("armchair", tuple(p + n * 2.55 + t * s * 0.75), a + math.pi, 0.8, 0.8)

    match r.type:
        case "living" | "theater":
            seating(3.0 if area > 28 else 2.3)
        case "dining" | "gourmet":
            for w in (3.0, 2.2, 1.5):
                if put("dining_table", tuple(c), ang, w, 2.2):
                    items[-1]["seats"] = 2 * round(w / 0.72)
                    break
        case "suite" | "bedroom":
            w = 1.95 if area > 13 else 1.4
            got = along_walls("bed", w, 2.15) or along_walls("bed", w, 2.15, False)
            if got:
                p, n, t, a = got
                put("rug", tuple(p + n * 0.5), a, w + 1.2, 1.9, flat=True)
                for s in (-1, 1):
                    put("nightstand", tuple(p - n * 0.85 + t * s * (w / 2 + 0.32)), a, 0.5, 0.42)
                if area > 22:
                    put("bench", tuple(p + n * 1.4), a, w - 0.4, 0.42)
        case "office":
            put("desk", tuple(c), ang, 1.8, 1.6)
        case "terrace":
            if area > 9:
                for k in (-0.9, 0.9):
                    d = np.array([math.cos(ang), math.sin(ang)])
                    put("lounger", tuple(c + d * k), ang, 0.7, 1.9)
        case "bathroom" | "bath":
            if area > 12:
                along_walls("bathtub", 1.8, 0.85)
            along_walls("toilet", 0.4, 0.68)
        case _:
            pass
    if r.type in ("living", "suite", "bedroom", "office", "dining", "hall") and area > 9:
        _art(b, r, items, keep)
    if r.type in ("living", "suite", "hall", "office", "theater", "dining") and area > 9:
        for x, y in list(r.polygon.exterior.coords)[:-1]:
            v = c - np.array([x, y])
            if put("plant", tuple(np.array([x, y]) + np.sign(v) * 0.45), 0, 0.5, 0.5):
                break
    return items
