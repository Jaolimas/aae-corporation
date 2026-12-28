import json
import time
from datetime import date, datetime, timedelta, timezone

import ifc_factory
import pytest
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from aae import demo
from aae.vis import build, isolated, solar, styles
from aae.vis.model import oriented

JSON = json.dumps(demo.residence()).encode()


@pytest.fixture(scope="module")
def house():
    b = build.load(JSON, "casa.json")
    return b, build.build(b, {}, approved=True)


@pytest.fixture(scope="module")
def ifc():
    b = build.load(ifc_factory.make(), "casa.ifc")
    return b, build.build(b)


@pytest.mark.parametrize("which", ["house", "ifc"])
def test_all_automatic_checks_pass(which, request):
    _, out = request.getfixturevalue(which)
    assert out["report"]["passed"] and not [c for c in out["report"]["checks"] if not c["ok"]], out["report"]["checks"]


def test_ifc_is_read_as_built(ifc):
    b, out = ifc
    areas = {(r.name, r.level): r.polygon.area for r in b.rooms}
    assert areas["Sala de estar", "L0"] == pytest.approx(3.8 * 4.3, abs=1e-3) and areas["Hall", "L0"] == pytest.approx(7.6 * 1.3, abs=1e-3)
    s = b.stairs[0]
    assert s.start == pytest.approx((6.0, 5.25)) and s.end == pytest.approx((0.9, 5.25)) and s.width == pytest.approx(1.0)
    assert out["report"]["fidelity"] == "approximate" and out["scene"]["notice"].startswith("Prévia aproximada")
    assert (b.latitude, round(b.longitude, 3)) == (-23.55, -46.633)


def test_missing_essentials_are_declared_and_not_invented():
    r = demo.residence()
    r["slabs"], r["rooms"] = [], []
    r["devices"] = []
    b = build.load(json.dumps(r).encode(), "x.json")
    out = build.build(b, {}, approved=True)
    assert out["report"]["fidelity"] == "approximate" and out["scene"]["rooms"] == [] and {"Ambientes"} <= {m["item"] for m in out["report"]["missing"]}


def test_furniture_never_blocks(house):
    b, out = house
    solid = [i for i in out["scene"]["staging"] if i["kind"] != "rug"]
    assert len(solid) >= 15
    walls = {l.id: b.wall_union(l.id) for l in b.levels}
    for i in solid:
        p = oriented((i["x"], i["y"]), i["angle"], i["w"], i["d"])
        assert p.intersection(walls[i["level"]]).area < 1e-3, i
        for d in b.doors:
            if d.level == i["level"] and d.leaf:
                assert p.distance(Point(d.center)) > 0.4, (i, d.id)


def test_every_room_is_reachable_with_a_human_body(house):
    b, out = house
    for l in out["scene"]["levels"]:
        w = unary_union([Polygon(p["outer"], p["holes"]) for p in l["walkable"]])
        assert w.intersection(b.wall_union(l["id"])).area < 0.05
        for r in out["scene"]["rooms"]:
            if r["level"] == l["id"]:
                assert w.buffer(0.02).contains(Point(r["spawn"])), r["name"]


def test_controls_match_source(house):
    s = house[1]["scene"]
    src = demo.residence()
    assert {d["id"] for d in s["devices"]} == {d["id"] for d in src["devices"]}
    assert len(s["coverings"]) == sum(len(o.get("coverings", [])) for o in src["openings"])


def test_plans_have_rooms_areas_and_notice(house):
    svg = house[1]["plans"]["T"]
    assert "Sala de estar" in svg and "39,76 m²" in svg and "Não substitui documento executivo" in svg and "<script" not in svg


def test_five_styles_and_signature_needs_client_choices():
    s = styles.for_project({})
    assert len(s) == 5 and s["signature-residence"]["status"] == "pending" and all(s[k]["status"] == "ready" for k in s if k != "signature-residence")
    sig = {k: "#aabbcc" for k in styles.SIGNATURE_KEYS}
    assert styles.for_project({"signature": sig})["signature-residence"]["materials"]["floor"]["color"] == "#aabbcc"


def test_solar_against_known_facts():
    noon = lambda lat, d: solar.position(lat, 0, solar._solar_noon(lat, 0, d))
    assert noon(0, date(2026, 3, 20))[0] == pytest.approx(90, abs=0.6)
    assert noon(-23.4367, date(2026, 12, 21))[0] == pytest.approx(90, abs=0.1)  # Trópico de Capricórnio
    assert noon(51.4779, date(2026, 6, 21))[0] == pytest.approx(90 - 51.4779 + 23.436, abs=0.05)
    assert solar.day_study(0, 0, date(2026, 3, 20))["daylight_hours"] == pytest.approx(12.1, abs=0.1)
    a, z = solar.position(-23.55, -46.63, datetime(2026, 6, 21, 12, tzinfo=timezone(timedelta(hours=-3))))
    assert 40 < a < 44 and (z < 15 or z > 345)  # ao norte, no inverno do hemisfério sul


def test_clash_volume_is_exact():
    r = build.clashes(ifc_factory.make(clash=True), "a.ifc")
    assert r["count"] == 1 and r["clashes"][0]["volume_m3"] == pytest.approx(0.1 * 0.2 * 0.1, abs=1e-5)
    assert build.clashes(ifc_factory.make(clash=False), "a.ifc")["count"] == 0
    d = demo.residence()
    d["elements"].append({"id": "x", "level": "T", "kind": "counter", "name": "Armário na porta", "footprint": [[1, 5.8], [2, 5.8], [2, 6.4], [1, 6.4]], "height": 2})
    assert any("Porta do escritório" == c["b"] for c in build.clashes(json.dumps(d).encode(), "a.json")["clashes"])


def test_quantities_match_hand_calculation():
    r = {"format": "aae.residence/1", "name": "Q", "levels": [{"id": "T", "name": "T", "elevation": 0, "height": 3}],
         "walls": [{"id": "w", "level": "T", "start": [0, 0], "end": [5, 0], "thickness": 0.2}],
         "openings": [{"id": "o", "wall": "w", "kind": "window", "offset": 1, "width": 2, "height": 1, "sill": 1}]}
    q = build.quantities(build.load(json.dumps(r).encode(), "q.json"))
    assert q["wall_net_area_m2"]["T"] == 13 and q["wall_volume_m3"]["T"] == pytest.approx(2.6)


@pytest.mark.parametrize("change,msg", [
    (lambda r: r["openings"][0].update(width=50), "ultrapassa"), (lambda r: r["walls"][0].update(level="Z"), "inexistente"),
    (lambda r: r["rooms"][0].update(polygon=[[0, 0], [1, 1], [1, 0], [0, 1]]), "contorno inválido"), (lambda r: r.update(format="outro"), "formato")])
def test_bad_models_give_clear_errors(change, msg):
    r = demo.residence()
    change(r)
    with pytest.raises(build.ModelError, match=msg):
        build.load(json.dumps(r).encode(), "x.json")


def test_unreadable_files():
    for name, data in (("a.ifc", b"ISO-10303-21;lixo"), ("a.glb", b"glTF"), ("a.json", b"{")):
        with pytest.raises(build.ModelError):
            build.load(data, name)


def test_publication_flow(admin, login, project):
    pid, cl = project["id"], login("client")
    admin.post(f"/api/projects/{pid}/members", json={"user_id": cl.uid})
    assert admin.post(f"/api/projects/{pid}/experiences", json={}).status_code == 422
    admin.post(f"/api/projects/{pid}/assets", files={"file": ("casa.json", JSON)}, data={"folder": "bim"})
    e = admin.post(f"/api/projects/{pid}/experiences", json={}).json()
    assert e["status"] == "ready" and e["fidelity"] == "approximate"
    assert cl.get(f"/api/experiences/{e['id']}/scene").status_code == 404 and cl.get("/api/experiences").json() == []
    aid = admin.post(f"/api/experiences/{e['id']}/publication").json()["id"]
    assert admin.post(f"/api/experiences/{e['id']}/publication").status_code == 409
    assert cl.post(f"/api/approvals/{aid}/decision", json={"approve": True}).status_code == 404
    assert admin.post(f"/api/approvals/{aid}/decision", json={"approve": True}).status_code == 200
    s = cl.get(f"/api/experiences/{e['id']}/scene")
    assert s.status_code == 200 and "Prévia aproximada" in s.json()["notice"] and "report" not in cl.get(f"/api/experiences/{e['id']}").json()
    assert cl.get(f"/api/experiences/{e['id']}/model.glb").content[:4] == b"glTF"
    assert "sandbox" in cl.get(f"/api/experiences/{e['id']}/plans/T.svg").headers["content-security-policy"]




def test_every_photo_used_by_a_style_exists():
    """Cada textura citada nos estilos tem as três imagens publicadas pelo site."""
    from pathlib import Path

    from aae.vis import styles
    base = Path(__file__).parents[1] / "frontend" / "public" / "materials"
    used = {m["texture"] for s in styles.STYLES.values() for m in s["materials"].values() if m["texture"]}
    assert used and all((base / t / f"{f}.webp").is_file() for t in used for f in ("color", "normal", "rough"))
    assert all(set(s["materials"]) == set(styles.ROLES) and all(m["label"] and m["finish"] for m in s["materials"].values()) for s in styles.STYLES.values())


def test_scene_tells_floor_material_and_openings(house):
    s = house[1]["scene"]
    assert s["material_roles"]["stone"] and any(n.get("island") for n in s["nodes"]) and all("angle" in p for p in s["passages"]) and all("sill" in w for w in s["windows"])
    walk = {r["level"] for r in s["rooms"] if r["spawn"]}
    assert walk == {lv["id"] for lv in s["levels"]}, "todo andar pode ser o ponto de partida do passeio"


def test_area_deviation_is_seen_even_with_repeated_names():
    r = demo.residence()
    for x in r["rooms"][:2]:
        x["name"] = "Quarto"
    b = build.load(json.dumps(r).encode(), "x.json")
    first = next(x.id for x in b.rooms if x.name == "Quarto")
    b.source_areas[first] *= 1.3
    out = build.build(b, {}, approved=True)
    assert not out["report"]["passed"] and any("Quarto" in c["detail"] and not c["ok"] for c in out["report"]["checks"])


def test_publication_request_is_for_one_version(admin, project):
    a = _request_without_version(project)
    r = admin.post(f"/api/approvals/{a}/decision", json={"approve": True, "justification": "Conferido e adequado."})
    assert r.status_code == 409 and "não indica uma experiência" in r.json()["detail"]


def _request_without_version(project):
    import uuid
    from aae.db.session import session_scope
    from aae.nexus import approvals
    with session_scope() as db:
        return approvals.request(db, project_id=uuid.UUID(project["id"]), kind="publication", title="Publicar passeio").id


def test_degenerate_models_are_explained():
    from aae.vis.model import ModelError
    levels = {"format": "aae.residence/1", "name": "Vazia", "levels": [{"id": "L0", "name": "Térreo", "elevation": 0, "height": 3}]}
    with pytest.raises(ModelError, match="não tem paredes"):
        build.load(json.dumps(levels).encode(), "x.json")
    r = demo.residence()
    r["stairs"][0]["end"] = r["stairs"][0]["start"]
    with pytest.raises(ModelError, match="mesmo ponto"):
        build.load(json.dumps(r).encode(), "x.json")


# --- Leitura em processo separado ---------------------------------------------
@pytest.fixture
def limits(monkeypatch, tmp_path):
    """Limites curtos e pasta temporária própria, para conferir que nada fica para trás."""
    import tempfile

    from aae.config import get_settings
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    yield lambda **k: [monkeypatch.setattr(get_settings(), n, v) for n, v in k.items()]
    assert not list(tmp_path.iterdir()), "a cópia do modelo do cliente foi apagada"


def _readers() -> int:
    import psutil
    return sum("aae.vis.isolated" in " ".join(p.info["cmdline"] or []) for p in psutil.process_iter(["cmdline"]))


def test_isolated_reading_gives_the_same_result(house, ifc, limits):
    args = {"briefing": {}, "approved": True, "latitude": None, "longitude": None}
    same = lambda a, b: json.loads(build.to_json(a)) == b
    out = isolated.read("experience", JSON, "casa.json", **args)
    assert out["glb"][:4] == b"glTF" and len(out["glb"]) == len(house[1]["glb"]) and same(house[1]["scene"]["rooms"], out["scene"]["rooms"]) and out["plans"] == house[1]["plans"]
    data = ifc_factory.make()
    assert isolated.read("inspect", data, "casa.ifc")["counts"] == build.summary(ifc[0])["counts"]
    assert isolated.read("clashes", data, "casa.ifc", tolerance_m=0.01)["count"] == build.clashes(data, "casa.ifc")["count"]
    with pytest.raises(build.ModelError, match="Exporte novamente"):
        isolated.read("inspect", b"ISO-10303-21;lixo", "a.ifc")


def _endless() -> bytes:
    """Arquivo pequeno e válido no formato, com contas demais: milhares de vãos sobrepostos na mesma parede."""
    r = demo.residence()
    w = next(x for x in r["walls"])
    r["elements"] = [{"id": f"e{i}", "level": w["level"], "kind": "block", "name": "x", "footprint": [[i * 1e-4, 0], [5, i * 1e-4], [5, 5], [0, 5]], "height": 1} for i in range(9000)]
    return json.dumps(r).encode()


def test_reading_stops_at_the_time_limit(limits):
    limits(model_timeout_s=6)
    before, start = _readers(), time.monotonic()
    with pytest.raises(build.ModelError, match="limite de 6 segundos"):
        isolated.read("clashes", _endless(), "a.json", tolerance_m=0.01)
    assert time.monotonic() - start < 12 and _readers() == before


def test_reading_stops_at_the_memory_limit(limits):
    limits(model_memory_mb=60)
    with pytest.raises(build.ModelError, match="parou antes do fim"):
        isolated.read("inspect", JSON, "a.json")


def test_reader_gets_no_secrets_and_limits_itself():
    """O próprio processo aplica os limites, então eles valem mesmo que o servidor caia."""
    import subprocess
    import sys
    assert not {k for k in isolated.ENV if "KEY" in k or "PASS" in k or "DATABASE" in k or "SECRET" in k}
    run = lambda code: subprocess.run([sys.executable, "-I", "-c", f"from aae.vis.isolated import _limit;{code}"], capture_output=True, text=True, timeout=40)
    r = run("_limit(60,400);x=bytearray(900*2**20)")
    assert r.returncode and "MemoryError" in r.stderr
    start = time.monotonic()
    assert run("_limit(2,1000)\nwhile 1: pass").returncode and time.monotonic() - start < 20


def test_server_answers_while_a_model_hangs(admin, project, limits):
    from concurrent.futures import ThreadPoolExecutor
    limits(model_timeout_s=8)
    pid = project["id"]
    r = json.loads(_endless())
    r["rooms"] = [r["rooms"][0] | {"id": f"r{i}", "polygon": [[x + i * 1e-4, y] for x, y in r["rooms"][0]["polygon"]]} for i in range(9000)]
    admin.post(f"/api/projects/{pid}/assets", files={"file": ("trava.json", json.dumps(r).encode())}, data={"folder": "bim"})
    with ThreadPoolExecutor(1) as ex:
        f = ex.submit(admin.post, f"/api/projects/{pid}/experiences", json={})
        time.sleep(2)
        start = time.monotonic()
        assert admin.patch(f"/api/projects/{pid}", json={"name": "Renomeado durante a leitura"}).status_code == 200 and time.monotonic() - start < 2
        assert not f.done()
        x = f.result()
    assert x.status_code == 422 and "limite de 8 segundos" in x.json()["detail"]
