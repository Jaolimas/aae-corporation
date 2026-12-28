"""Gera um IFC4 real, com pavimentos, vãos, escada, viga e tubo, para testar a importação."""
import ifcopenshell
import ifcopenshell.api as api
import numpy as np


def _m(x, y, z, ang=0.0):
    c, s = np.cos(ang), np.sin(ang)
    return np.array([[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1]], float)


def make(clash=True, stair=True) -> bytes:
    f = api.run("project.create_file", version="IFC4")
    prj = api.run("root.create_entity", f, ifc_class="IfcProject", name="Casa IFC")
    api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "METERS"})
    model = api.run("context.add_context", f, context_type="Model")
    body = api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model)
    site = api.run("root.create_entity", f, ifc_class="IfcSite", name="Terreno")
    site.RefLatitude, site.RefLongitude = (-23, -33, 0, 0), (-46, -38, 0, 0)
    bld = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Casa")
    api.run("aggregate.assign_object", f, products=[site], relating_object=prj)
    api.run("aggregate.assign_object", f, products=[bld], relating_object=site)
    storeys = []
    for name, z in (("Térreo", 0.0), ("Superior", 3.0)):
        s = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=name)
        s.Elevation = z
        api.run("aggregate.assign_object", f, products=[s], relating_object=bld)
        api.run("geometry.edit_object_placement", f, product=s, matrix=_m(0, 0, z), is_si=True)
        storeys.append(s)

    def prism(cls, name, st, pts, h, mat, aggregate=False, **attrs):
        e = api.run("root.create_entity", f, ifc_class=cls, name=name)
        for k, v in attrs.items():
            setattr(e, k, v)
        curve = f.createIfcPolyline([f.createIfcCartesianPoint([float(a), float(b)]) for a, b in [*pts, pts[0]]])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, curve)
        solid = f.createIfcExtrudedAreaSolid(prof, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([0.0, 0.0, 0.0])),
                                             f.createIfcDirection([0.0, 0.0, 1.0]), float(h))
        rep = f.createIfcShapeRepresentation(body, "Body", "SweptSolid", [solid])
        api.run("geometry.assign_representation", f, product=e, representation=rep)
        api.run("geometry.edit_object_placement", f, product=e, matrix=mat, is_si=True)
        if cls != "IfcOpeningElement":
            op, key = ("aggregate.assign_object", "relating_object") if aggregate else ("spatial.assign_container", "relating_structure")
            api.run(op, f, products=[e], **{key: st})
        return e

    rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    W, D, T = 8.0, 6.0, 0.2
    for n, (st, z) in enumerate(zip(storeys, (0.0, 3.0))):
        floor = rect(0, 0, W, D)
        if n:  # laje superior em L, com o vazio da escada no canto
            floor = [(0, 0), (W, 0), (W, 4.7), (0.9, 4.7), (0.9, D), (0, D)] if stair else floor
        prism("IfcSlab", f"Laje {n}", st, floor, 0.2, _m(0, 0, z - 0.2), PredefinedType="FLOOR")
        walls = [prism("IfcWall", f"Sul {n}", st, rect(0, 0, W, T), 2.8, _m(0, 0, z)), prism("IfcWall", f"Norte {n}", st, rect(0, D - T, W, D), 2.8, _m(0, 0, z)),
                 prism("IfcWall", f"Oeste {n}", st, rect(0, T, T, D - T), 2.8, _m(0, 0, z)), prism("IfcWall", f"Leste {n}", st, rect(W - T, T, W, D - T), 2.8, _m(0, 0, z)),
                 prism("IfcWall", f"Meio {n}", st, rect(4, T, 4.1, 4.5), 2.8, _m(0, 0, z))]
        for w in walls[:4]:
            ps = api.run("pset.add_pset", f, product=w, name="Pset_WallCommon")
            api.run("pset.edit_pset", f, pset=ps, properties={"IsExternal": True})

        def hole(w, x, y, zz, sx, sy, h, ang=0.0):
            o = prism("IfcOpeningElement", "vão", st, rect(0, 0, sx, sy), h, _m(x, y, z + zz, ang))
            api.run("feature.add_feature", f, feature=o, element=w)
            return o
        o = hole(walls[4], 3.9, 2.0, 0, 0.4, 0.9, 2.1)
        d = prism("IfcDoor", f"Porta {n}", st, rect(0, 0, 0.9, 0.05), 2.1, _m(4.07, 2.0, z, np.pi / 2), OverallWidth=0.9, OverallHeight=2.1)
        api.run("feature.add_filling", f, opening=o, element=d)
        o = hole(walls[0], 1.0, -0.1, 0.9, 2.0, 0.4, 1.2)
        j = prism("IfcWindow", f"Janela {n}", st, rect(0, 0, 2.0, 0.06), 1.2, _m(1.0, 0.07, z + 0.9), OverallWidth=2.0, OverallHeight=1.2)
        api.run("feature.add_filling", f, opening=o, element=j)
        prism("IfcSpace", f"A{n}", st, [(T, T), (4, T), (4, 4.5), (T, 4.5)], 2.7, _m(0, 0, z), aggregate=True, LongName="Sala de estar" if not n else "Suíte")
        prism("IfcSpace", f"B{n}", st, rect(4.1, T, W - T, 4.5), 2.7, _m(0, 0, z), aggregate=True, LongName="Cozinha" if not n else "Quarto")
        prism("IfcSpace", f"C{n}", st, rect(T, 4.5, W - T, D - T), 2.7, _m(0, 0, z), aggregate=True, LongName="Hall")
    if stair:
        n, run = 17, 5.1
        pts = [(0.0, 0.0)]
        for i in range(n):  # perfil dos degraus no plano XZ, extrudado na largura
            pts += [(run * i / n, 3.0 * (i + 1) / n), (run * (i + 1) / n, 3.0 * (i + 1) / n)]
        pts += [(run, 0.0)]
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = [-1, 0, 0], [0, 0, 1], [0, 1, 0], [6.0, 4.75, 0.0]
        prism("IfcStairFlight", "Lance", storeys[0], pts, 1.0, m)
    prism("IfcBeam", "Viga V1", storeys[0], rect(0, 0, W, 0.2), 0.4, _m(0, 3.0, 2.4))
    prism("IfcPipeSegment", "Tubo AF", storeys[0], rect(0, 0, 0.1, 4), 0.1, _m(2.0, 1.0, 2.5 if clash else 0.1))
    prism("IfcLightFixture", "Luminária 1", storeys[0], rect(0, 0, 0.2, 0.2), 0.05, _m(6, 2, 2.65))
    return f.to_string().encode()
