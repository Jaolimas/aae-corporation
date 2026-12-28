"""Formato aae.residence/1 e a estrutura comum (Building) que alimenta plantas, 3D e passeio.

Coordenadas: metros, x para leste do desenho, y para o topo do desenho, z para cima.
"""
import math
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import trimesh
from pydantic import BaseModel, ConfigDict, Field, model_validator
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union

P2 = tuple[float, float]
P3 = tuple[float, float, float]


class ModelError(ValueError):
    """O arquivo não pode ser interpretado. A mensagem é mostrada ao usuário."""


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Level(_M):
    id: str
    name: str
    elevation: float
    height: float = Field(gt=1.8, lt=15)


class Wall(_M):
    id: str
    level: str
    start: P2
    end: P2
    thickness: float = Field(gt=0.02, lt=1.5)
    height: float | None = None
    external: bool = False


class Opening(_M):
    id: str
    wall: str
    kind: Literal["door", "window", "passage"]
    offset: float = Field(ge=0, description="distância do início da parede ao início do vão")
    width: float = Field(gt=0.2)
    height: float = Field(gt=0.2)
    sill: float = Field(0, ge=0)
    name: str | None = None
    hinge: Literal["start", "end"] = "start"
    swing: Literal[1, -1] = 1
    type: Literal["hinged", "sliding"] = "hinged"
    coverings: list[Literal["curtain", "blind"]] = []


class Slab(_M):
    id: str
    level: str
    polygon: list[P2]
    thickness: float = Field(0.2, gt=0)
    holes: list[list[P2]] = []
    kind: Literal["floor", "terrace"] = "floor"


class Room(_M):
    id: str
    level: str
    name: str
    type: str | None = None
    polygon: list[P2]


class Stair(_M):
    id: str
    from_level: str
    to_level: str
    start: P2
    end: P2
    width: float = Field(gt=0.5)


class Roof(_M):
    id: str
    polygon: list[P2]
    elevation: float
    thickness: float = Field(0.25, gt=0)


class Device(_M):
    id: str
    level: str
    kind: str
    name: str
    position: P3


class Element(_M):
    id: str
    level: str
    kind: str
    name: str
    footprint: list[P2]
    base: float = 0
    height: float = Field(gt=0)
    color: str | None = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")


class Residence(_M):
    format: Literal["aae.residence/1"]
    name: str
    demo: bool = False
    north_deg: float | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    levels: list[Level] = Field(min_length=1)
    walls: list[Wall] = []
    openings: list[Opening] = []
    slabs: list[Slab] = []
    rooms: list[Room] = []
    stairs: list[Stair] = []
    roofs: list[Roof] = []
    devices: list[Device] = []
    elements: list[Element] = []

    @model_validator(mode="after")
    def check(self):
        ids: set[str] = set()
        for group in (self.levels, self.walls, self.openings, self.slabs, self.rooms, self.stairs, self.roofs, self.devices, self.elements):
            for x in group:
                if x.id in ids:
                    raise ValueError(f"identificador repetido: {x.id}")
                ids.add(x.id)
        lv = {l.id for l in self.levels}
        for x in [*self.walls, *self.slabs, *self.rooms, *self.devices, *self.elements]:
            if x.level not in lv:
                raise ValueError(f"{x.id}: pavimento inexistente {x.level}")
        walls = {w.id: w for w in self.walls}
        for o in self.openings:
            w = walls.get(o.wall)
            if not w:
                raise ValueError(f"{o.id}: parede inexistente {o.wall}")
            if o.offset + o.width > math.dist(w.start, w.end) + 1e-6:
                raise ValueError(f"{o.id}: o vão ultrapassa a parede {w.id}")
        for s in self.stairs:
            if s.from_level not in lv or s.to_level not in lv:
                raise ValueError(f"{s.id}: pavimento inexistente")
        return self


# --- Estrutura comum -------------------------------------------------------
@dataclass
class Part:
    category: str  # wall_ext | wall_int | slab | terrace | stairs | roof | glass | frame | structure | element | water | railing | mep
    level: str
    mesh: trimesh.Trimesh
    id: str
    name: str = ""
    color: str | None = None
    kind: str = ""


@dataclass
class DoorInfo:
    id: str
    name: str
    level: str
    center: P2
    angle: float  # direção da parede, radianos
    width: float
    height: float
    thickness: float
    hinge: str = "start"
    swing: int = 1
    type: str = "hinged"
    leaf: bool = True  # passagem livre não tem folha
    coverings: list[str] = field(default_factory=list)
    sill: float = 0.0

    def rect(self, depth=None) -> Polygon:
        return oriented(self.center, self.angle, self.width, depth or self.thickness)


@dataclass
class WindowInfo:
    id: str
    name: str
    level: str
    center: P2
    angle: float
    width: float
    height: float
    sill: float
    thickness: float
    coverings: list[str] = field(default_factory=list)


@dataclass
class StairInfo:
    id: str
    from_level: str
    to_level: str
    start: P2
    end: P2
    width: float
    z0: float
    z1: float

    def polygon(self) -> Polygon:
        return LineString([self.start, self.end]).buffer(self.width / 2, cap_style="flat")


@dataclass
class RoomInfo:
    id: str
    name: str
    level: str
    type: str
    polygon: Polygon


@dataclass
class Building:
    name: str
    source_format: str
    levels: list[Level]
    demo: bool = False
    north_deg: float | None = None
    latitude: float | None = None
    longitude: float | None = None
    parts: list[Part] = field(default_factory=list)
    rooms: list[RoomInfo] = field(default_factory=list)
    doors: list[DoorInfo] = field(default_factory=list)
    windows: list[WindowInfo] = field(default_factory=list)
    stairs: list[StairInfo] = field(default_factory=list)
    devices: list[dict] = field(default_factory=list)
    floors: dict[str, list] = field(default_factory=dict)  # pavimento -> polígonos de piso
    voids: dict[str, list] = field(default_factory=dict)
    walls: dict[str, list] = field(default_factory=dict)  # pavimento -> polígonos em corte, já com vãos de porta
    obstacles: dict[str, list] = field(default_factory=dict)
    wall_quantities: list[dict] = field(default_factory=list)
    source_counts: dict = field(default_factory=dict)
    source_areas: dict = field(default_factory=dict)
    missing: list[dict] = field(default_factory=list)  # {item, why, essential}
    notes: list[str] = field(default_factory=list)

    def level(self, lid: str) -> Level:
        return next(l for l in self.levels if l.id == lid)

    def wall_union(self, lid: str):
        return unary_union(self.walls.get(lid, []))


def oriented(center: P2, angle: float, width: float, depth: float) -> Polygon:
    r = affinity.rotate(box(-width / 2, -depth / 2, width / 2, depth / 2), angle, origin=(0, 0), use_radians=True)
    return affinity.translate(r, *center)


def polygons(g) -> list[Polygon]:
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for p in getattr(g, "geoms", []) if isinstance(p, (Polygon, MultiPolygon)) for p in polygons(p)]


def extrude(poly: Polygon, z: float, h: float) -> trimesh.Trimesh:
    m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(p, h) for p in polygons(poly)])
    m.apply_translation([0, 0, z])
    return m


ROOM_WORDS = [
    ("bathroom", ("banheiro", "banho", "lavabo", "wc", "sanit", "bath", "toilet")), ("closet", ("closet", "vestir", "rouparia")),
    ("kitchen", ("cozinha", "copa", "despensa", "kitchen", "pantry")), ("gourmet", ("gourmet", "churras", "bar")),
    ("dining", ("jantar", "dining")), ("suite", ("suite", "master")), ("bedroom", ("quarto", "dormit", "bedroom", "hospede")),
    ("office", ("escritorio", "office", "estudo", "biblioteca", "gabinete")), ("theater", ("cinema", "home", "theater", "tv")),
    ("gym", ("academia", "gym", "fitness")), ("living", ("estar", "sala", "living", "lounge", "family")),
    ("garage", ("garagem", "garage")), ("laundry", ("lavanderia", "servico", "laundry", "tecnic", "maquinas")),
    ("terrace", ("varanda", "terraco", "deck", "patio", "terrace", "balcony", "sacada", "piscina", "solarium")),
    ("hall", ("hall", "circula", "corredor", "entrada", "foyer", "escada", "corridor")),
]
ROOM_TYPES = {t for t, _ in ROOM_WORDS} | {"other"}


def room_type(name: str, given: str | None = None) -> str:
    if given in ROOM_TYPES:
        return given
    n = unicodedata.normalize("NFKD", f"{given or ''} {name}").encode("ascii", "ignore").decode().lower()
    return next((t for t, words in ROOM_WORDS if any(w in n for w in words)), "other")


def _window_parts(b: Building, w: WindowInfo):
    """Vidro e caixilho pelas dimensões do vão. O perfil real não consta na origem."""
    z = b.level(w.level).elevation + w.sill
    f, d = 0.05, 0.06
    def bx(u0, u1, v0, v1, depth):
        m = trimesh.creation.box((u1 - u0, depth, v1 - v0))
        m.apply_translation([(u0 + u1) / 2 - w.width / 2, 0, (v0 + v1) / 2])
        m.apply_transform(trimesh.transformations.rotation_matrix(w.angle, [0, 0, 1]))
        m.apply_translation([*w.center, z])
        return m
    frames = [bx(0, w.width, 0, f, d), bx(0, w.width, w.height - f, w.height, d), bx(0, f, f, w.height - f, d), bx(w.width - f, w.width, f, w.height - f, d)]
    b.parts.append(Part("frame", w.level, trimesh.util.concatenate(frames), w.id, w.name))
    b.parts.append(Part("glass", w.level, bx(f, w.width - f, f, w.height - f, 0.012), w.id, w.name))


def _polygon(points, what: str) -> Polygon:
    p = Polygon(points) if len(points) > 2 else Polygon()
    if not p.is_valid or p.area < 0.05:
        raise ModelError(f"{what}: contorno inválido (cruzado, aberto ou sem área).")
    return p


def from_residence(r: Residence) -> Building:
    b = Building(r.name, "aae.residence/1", sorted(r.levels, key=lambda l: l.elevation), r.demo, r.north_deg, r.latitude, r.longitude)
    lv = {l.id: l for l in r.levels}
    by_wall: dict[str, list[Opening]] = {}
    for o in r.openings:
        by_wall.setdefault(o.wall, []).append(o)
    for w in r.walls:
        L, h = math.dist(w.start, w.end), w.height or lv[w.level].height
        if L < 0.05:
            raise ModelError(f"Parede {w.id} tem comprimento zero.")
        ang = math.atan2(w.end[1] - w.start[1], w.end[0] - w.start[0])
        u = np.array([math.cos(ang), math.sin(ang)])
        profile, foot = box(0, 0, L, h), LineString([w.start, w.end]).buffer(w.thickness / 2, cap_style="flat")
        for o in by_wall.get(w.id, []):
            if o.sill + o.height > h + 1e-6:
                raise ModelError(f"Vão {o.id} é mais alto que a parede {w.id}.")
            profile = profile.difference(box(o.offset, o.sill, o.offset + o.width, o.sill + o.height))
            c = tuple(np.array(w.start) + u * (o.offset + o.width / 2))
            if o.kind == "window":
                win = WindowInfo(o.id, o.name or "Janela", w.level, c, ang, o.width, o.height, o.sill, w.thickness, list(o.coverings))
                b.windows.append(win)
                _window_parts(b, win)
            else:
                d = DoorInfo(o.id, o.name or ("Passagem" if o.kind == "passage" else "Porta"), w.level, c, ang, o.width, o.height,
                             w.thickness, o.hinge, o.swing, o.type, o.kind == "door", list(o.coverings))
                b.doors.append(d)
                foot = foot.difference(d.rect(w.thickness * 1.5))
        m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(p, w.thickness) for p in polygons(profile)])
        T = np.eye(4)  # perfil (u, z, espessura) -> mundo
        T[:3, 0], T[:3, 1], T[:3, 2] = [*u, 0], [0, 0, 1], [u[1], -u[0], 0]
        T[:3, 3] = [w.start[0] - u[1] * w.thickness / 2, w.start[1] + u[0] * w.thickness / 2, lv[w.level].elevation]
        m.apply_transform(T)
        b.parts.append(Part("wall_ext" if w.external else "wall_int", w.level, m, w.id))
        b.walls.setdefault(w.level, []).append(foot)
        b.wall_quantities.append({"id": w.id, "level": w.level, "external": w.external, "gross_area": L * h,
                                  "net_area": profile.area, "volume": profile.area * w.thickness})
    for s in r.slabs:
        p = _polygon(s.polygon, f"Laje {s.id}")
        for hole in s.holes:
            hp = _polygon(hole, f"Vazio da laje {s.id}")
            p = p.difference(hp)
            b.voids.setdefault(s.level, []).append(hp)
        b.floors.setdefault(s.level, []).append(p)
        b.parts.append(Part("terrace" if s.kind == "terrace" else "slab", s.level, extrude(p, lv[s.level].elevation - s.thickness, s.thickness), s.id))
    for x in r.rooms:
        b.rooms.append(RoomInfo(x.id, x.name, x.level, room_type(x.name, x.type), _polygon(x.polygon, f"Ambiente {x.name}")))
    for s in r.stairs:
        z0, z1 = lv[s.from_level].elevation, lv[s.to_level].elevation
        if z1 <= z0:
            raise ModelError(f"Escada {s.id}: o pavimento de chegada precisa estar acima do de saída.")
        if math.dist(s.start, s.end) < 0.5:
            raise ModelError(f"Escada {s.id}: início e fim estão no mesmo ponto.")
        b.stairs.append(StairInfo(s.id, s.from_level, s.to_level, s.start, s.end, s.width, z0, z1))
        n = max(2, round((z1 - z0) / 0.175))
        run, ang = math.dist(s.start, s.end), math.atan2(s.end[1] - s.start[1], s.end[0] - s.start[0])
        steps = []
        for i in range(n):
            t = trimesh.creation.box((run / n + 0.02, s.width, 0.06))
            t.apply_translation([run * (i + 0.5) / n, 0, (z1 - z0) * (i + 1) / n - 0.03])
            steps.append(t)
        m = trimesh.util.concatenate(steps)
        m.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        m.apply_translation([*s.start, z0])
        b.parts.append(Part("stairs", s.from_level, m, s.id))
    for x in r.roofs:
        b.parts.append(Part("roof", "roof", extrude(_polygon(x.polygon, f"Cobertura {x.id}"), x.elevation, x.thickness), x.id))
    for e in r.elements:
        p = _polygon(e.footprint, f"Elemento {e.name}")
        z, water = lv[e.level].elevation + e.base, e.kind == "pool"
        b.parts.append(Part("water" if water else "element", e.level, extrude(p, z, 0.02 if water else e.height), e.id, e.name, e.color, e.kind))
        if water or e.base < 1.0:
            b.obstacles.setdefault(e.level, []).append(p)
    b.devices = [d.model_dump() for d in r.devices]
    b.source_counts = {"levels": len(r.levels), "rooms": len(r.rooms), "doors": sum(o.kind == "door" for o in r.openings),
                       "windows": sum(o.kind == "window" for o in r.openings), "stairs": len(r.stairs)}
    b.source_areas = {x.id: _shoelace(x.polygon) for x in r.rooms}
    return b


def _shoelace(pts) -> float:
    return abs(sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(pts, [*pts[1:], pts[0]]))) / 2


def find_missing(b: Building) -> None:
    def add(item, why, essential=False):
        b.missing.append({"item": item, "why": why, "essential": essential})
    if not any(b.walls.values()):
        add("Paredes", "Sem paredes não há planta nem limites para o passeio.", True)
    if not b.rooms:
        add("Ambientes", "Sem ambientes (IfcSpace) não há nomes, áreas nem destinos.", True)
    for l in b.levels:
        if not b.floors.get(l.id):
            add(f"Piso do pavimento {l.name}", "Sem laje, o piso é inferido dos ambientes.", True)
    if len(b.levels) > 1:
        linked = {s.from_level for s in b.stairs} | {s.to_level for s in b.stairs}
        for l in b.levels:
            if l.id not in linked:
                add(f"Escada ligada ao pavimento {l.name}", "O acesso ao pavimento será feito só pela lista de destinos.")
    if not any(p.category == "roof" for p in b.parts):
        add("Cobertura", "A vista externa fica sem cobertura e o controle de telhado não aparece.")
    if b.latitude is None or b.longitude is None or b.north_deg is None:
        add("Latitude, longitude e norte", "Sem eles a posição do sol é ilustrativa.")
    if not any(d["kind"] == "light" for d in b.devices):
        add("Luminárias", "Sem elas não há controle de luz por ambiente.")
