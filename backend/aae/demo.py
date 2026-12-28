"""Residência de demonstração. Só entra no sistema por `aae seed-demo` e vem sempre identificada como demonstração."""

SIZE = (18.0, 12.0)
EXT, INT = 0.2, 0.15


def residence() -> dict:
    walls, openings, rooms, devices, elements = [], [], [], [], []

    def wall(i, lv, a, b, ext=False):
        walls.append({"id": i, "level": lv, "start": a, "end": b, "thickness": EXT if ext else INT, "external": ext})

    def op(i, w, kind, at, width, height, sill=0.0, **kw):
        """`at` é o centro do vão, medido do início da parede."""
        openings.append({"id": i, "wall": w, "kind": kind, "offset": round(at - width / 2, 3), "width": width, "height": height, "sill": sill, **kw})

    def room(i, lv, name, kind, x0, y0, x1, y1):
        """Contorno pela face interna das paredes."""
        g = lambda v, lim: EXT / 2 if v in (0, lim) else INT / 2
        a, b, c, d = x0 + g(x0, SIZE[0]), y0 + g(y0, SIZE[1]), x1 - g(x1, SIZE[0]), y1 - g(y1, SIZE[1])
        rooms.append({"id": i, "level": lv, "name": name, "type": kind, "polygon": [[a, b], [c, b], [c, d], [a, d]]})
        devices.append({"id": f"luz-{i}", "level": lv, "kind": "light", "name": f"Luz {name}", "position": [(a + c) / 2, (b + d) / 2, 2.7]})

    for lv in ("T", "S"):
        wall(f"{lv}-frente", lv, [0, 0], [18, 0], True)
        wall(f"{lv}-direita", lv, [18, 0], [18, 12], True)
        wall(f"{lv}-fundos", lv, [18, 12], [0, 12], True)
        wall(f"{lv}-esquerda", lv, [0, 12], [0, 0], True)
        wall(f"{lv}-v7", lv, [7, 0], [7, 12])
        wall(f"{lv}-v11", lv, [11.5, 0], [11.5, 12])
        wall(f"{lv}-h6o", lv, [0, 6], [7, 6])
        wall(f"{lv}-h6l", lv, [11.5, 6], [18, 6])
    wall("T-h6c", "T", [7, 6], [11.5, 6])
    wall("T-v4", "T", [4.5, 6], [4.5, 12])
    wall("S-v3", "S", [3.5, 6], [3.5, 12])
    wall("S-h8", "S", [11.5, 8.4], [18, 8.4])

    # Térreo
    room("estar", "T", "Sala de estar", "living", 0, 0, 7, 6)
    room("jantar", "T", "Sala de jantar", "dining", 7, 0, 11.5, 6)
    room("cozinha", "T", "Cozinha", "kitchen", 11.5, 0, 18, 6)
    room("escritorio", "T", "Escritório", "office", 0, 6, 4.5, 12)
    room("lavabo", "T", "Lavabo", "bathroom", 4.5, 6, 7, 12)
    room("hall", "T", "Hall de entrada", "hall", 7, 6, 11.5, 12)
    room("gourmet", "T", "Espaço gourmet", "gourmet", 11.5, 6, 18, 12)
    rooms.append({"id": "varanda", "level": "T", "name": "Varanda", "type": "terrace", "polygon": [[-0.1, -5], [18.1, -5], [18.1, -0.1], [-0.1, -0.1]]})
    op("p-varanda-estar", "T-frente", "door", 3.5, 3.6, 2.6, type="sliding", name="Porta da varanda", coverings=["curtain"])
    op("p-varanda-jantar", "T-frente", "door", 9.25, 2.8, 2.6, type="sliding", name="Porta do jantar")
    op("j-cozinha", "T-frente", "window", 14.75, 3.0, 1.2, 1.1, name="Janela da cozinha", coverings=["blind"])
    op("j-estar", "T-esquerda", "window", 9.0, 3.0, 2.0, 0.5, name="Janela da sala", coverings=["curtain"])
    op("j-escritorio", "T-esquerda", "window", 3.0, 2.4, 1.6, 0.9, name="Janela do escritório", coverings=["blind"])
    op("p-entrada", "T-fundos", "door", 9.7, 1.2, 2.6, name="Porta de entrada", swing=1)
    op("j-gourmet", "T-direita", "window", 9.0, 3.0, 1.8, 0.8, name="Janela do gourmet", coverings=["blind"])
    op("j-lavabo", "T-fundos", "window", 12.25, 0.8, 0.6, 1.8, name="Janela do lavabo")
    op("v-estar-jantar", "T-v7", "passage", 3.0, 3.0, 2.6)
    op("v-jantar-cozinha", "T-v11", "passage", 3.0, 1.6, 2.4)
    op("v-jantar-hall", "T-h6c", "passage", 1.5, 1.6, 2.4)
    op("p-lavabo", "T-v7", "door", 7.6, 0.8, 2.1, name="Porta do lavabo")
    op("p-escritorio", "T-h6o", "door", 1.2, 0.9, 2.1, name="Porta do escritório")
    op("p-gourmet", "T-h6l", "door", 5.4, 0.9, 2.1, name="Porta do gourmet")

    # Superior
    room("suite-master", "S", "Suíte principal", "suite", 0, 0, 7, 6)
    room("closet", "S", "Closet", "closet", 0, 6, 3.5, 12)
    room("banho-master", "S", "Banho principal", "bathroom", 3.5, 6, 7, 12)
    room("galeria", "S", "Galeria", "hall", 7, 0, 11.5, 12)
    room("suite-2", "S", "Suíte 2", "suite", 11.5, 0, 18, 6)
    room("banho-2", "S", "Banho 2", "bathroom", 11.5, 6, 18, 8.4)
    room("quarto-3", "S", "Quarto 3", "bedroom", 11.5, 8.4, 18, 12)
    op("j-master", "S-frente", "window", 3.5, 4.0, 2.2, 0.3, name="Janela da suíte principal", coverings=["curtain", "blind"])
    op("j-galeria", "S-frente", "window", 9.25, 2.4, 2.2, 0.3, name="Janela da galeria")
    op("j-suite-2", "S-frente", "window", 14.75, 3.2, 2.2, 0.3, name="Janela da suíte 2", coverings=["curtain"])
    op("j-closet", "S-esquerda", "window", 3.0, 1.2, 0.8, 1.6, name="Janela do closet")
    op("j-banho-master", "S-fundos", "window", 12.75, 1.6, 0.8, 1.6, name="Janela do banho principal")
    op("j-banho-2", "S-direita", "window", 7.2, 1.0, 0.8, 1.6, name="Janela do banho 2")
    op("j-quarto-3", "S-direita", "window", 10.2, 2.0, 1.6, 0.9, name="Janela do quarto 3", coverings=["blind"])
    op("p-master", "S-v7", "door", 5.2, 0.9, 2.1, name="Porta da suíte principal")
    op("p-closet", "S-h6o", "door", 2.6, 0.9, 2.1, name="Porta do closet")
    op("p-banho-master", "S-v3", "door", 1.4, 0.8, 2.1, name="Porta do banho principal")
    op("p-suite-2", "S-v11", "door", 5.2, 0.9, 2.1, name="Porta da suíte 2", swing=-1)
    op("p-banho-2", "S-h6l", "door", 5.6, 0.8, 2.1, name="Porta do banho 2")
    op("p-quarto-3", "S-v11", "door", 11.4, 0.9, 2.1, name="Porta do quarto 3", swing=-1)

    def item(i, lv, kind, name, x0, y0, x1, y1, h, base=0.0, color=None):
        elements.append({"id": i, "level": lv, "kind": kind, "name": name, "footprint": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "height": h, "base": base, "color": color})
    item("bancada", "T", "counter", "Bancada da cozinha", 13.0, 0.1, 17.9, 0.72, 0.92)
    item("ilha", "T", "counter", "Ilha da cozinha", 13.6, 2.3, 16.4, 3.3, 0.92)
    item("lareira", "T", "fireplace", "Volume da lareira", 1.9, 5.525, 4.1, 5.925, 1.1)
    item("churrasqueira", "T", "counter", "Bancada gourmet", 12.6, 11.25, 16.8, 11.9, 0.92)
    item("lavatorio", "T", "counter", "Bancada do lavabo", 4.575, 9.0, 5.1, 10.6, 0.85)
    item("piscina", "T", "pool", "Piscina", 10.5, -4.5, 17.5, -1.9, 0.02, 0.005)
    item("armario-closet", "S", "cabinet", "Armário do closet", 0.1, 8.6, 0.7, 11.9, 2.4)
    item("bancada-master", "S", "counter", "Bancada do banho principal", 6.325, 7.2, 6.925, 10.0, 0.85)
    item("bancada-2", "S", "counter", "Bancada do banho 2", 12.6, 7.8, 14.6, 8.325, 0.85)
    item("guarda-corpo-l", "S", "railing", "Guarda-corpo lateral", 9.98, 6.5, 10.03, 11.0, 1.05)
    item("guarda-corpo-f", "S", "railing", "Guarda-corpo frontal", 9.98, 6.5, 11.42, 6.55, 1.05)
    devices.append({"id": "fogo", "level": "T", "kind": "fireplace", "name": "Lareira", "position": [3.0, 5.5, 0.45]})

    hole = [[10.05, 6.6], [11.25, 6.6], [11.25, 11.0], [10.05, 11.0]]
    base = [[-0.1, -0.1], [18.1, -0.1], [18.1, 12.1], [-0.1, 12.1]]
    return {
        "format": "aae.residence/1", "name": "Residência Demonstração", "demo": True, "north_deg": 150.0, "latitude": -23.55, "longitude": -46.63,
        "levels": [{"id": "T", "name": "Térreo", "elevation": 0.0, "height": 3.2}, {"id": "S", "name": "Superior", "elevation": 3.2, "height": 3.0}],
        "walls": walls, "openings": openings, "rooms": rooms, "devices": devices, "elements": elements,
        "slabs": [{"id": "piso-t", "level": "T", "polygon": base, "thickness": 0.3},
                  {"id": "deck", "level": "T", "polygon": [[-0.1, -5], [18.1, -5], [18.1, -0.1], [-0.1, -0.1]], "thickness": 0.3, "kind": "terrace"},
                  {"id": "piso-s", "level": "S", "polygon": [[0, 0], [18, 0], [18, 12], [0, 12]], "holes": [hole], "thickness": 0.2}],
        "stairs": [{"id": "escada", "from_level": "T", "to_level": "S", "start": [10.65, 6.6], "end": [10.65, 11.0], "width": 1.2}],
        "roofs": [{"id": "cobertura", "polygon": [[-0.7, -0.7], [18.7, -0.7], [18.7, 12.7], [-0.7, 12.7]], "elevation": 6.2, "thickness": 0.28}],
    }




def seed() -> str:
    """Cliente e projeto de demonstração, com modelo e experiência gerados pelo mesmo caminho dos projetos reais."""
    import json
    from datetime import date

    from sqlalchemy import select

    from .db.models import BudgetItem, Client, Project, ProjectMember, ProjectVersion, ScheduleItem, User
    from .db.session import session_scope
    from .nexus.tools import build_experience
    from .storage import save_asset
    with session_scope() as db:
        if db.scalar(select(Project.id).where(Project.code == "DEMO-001")):
            return "O projeto de demonstração já existe."
        c = Client(name="Cliente fictício (demonstração)", notes="Criado por seed-demo. Não é um cliente real.")
        db.add(c)
        db.flush()
        p = Project(code="DEMO-001", name="Residência Demonstração", client_id=c.id, latitude=-23.55, longitude=-46.63, start_date=date.today(),
                    briefing={"program": "Dados fictícios para demonstração: casa de dois pavimentos com três quartos, escritório, gourmet e piscina.", "style": "Fictício: materiais naturais e luz difusa.",
                              "signature": {"floor": "#8c6f52", "wall": "#ebe4d8", "wood": "#5d4330", "stone": "#a39a8c", "metal": "#6f5a3e", "fabric": "#c9bca6", "floor_kind": "wood", "description": "Paleta fictícia de demonstração."}})
        db.add(p)
        db.flush()
        db.add(ProjectVersion(project_id=p.id, version=1, change="Projeto de demonstração criado", snapshot={"name": p.name}))
        for u in db.scalars(select(User).where(User.role_id != "client")):
            db.add(ProjectMember(project_id=p.id, user_id=u.id))
        for n, (k, name, d, dep) in enumerate([("A", "Estudo preliminar", 30, []), ("B", "Anteprojeto", 45, ["A"]), ("C", "Projeto executivo", 60, ["B"]), ("D", "Complementares", 50, ["B"]), ("E", "Orçamento de obra", 20, ["C", "D"])]):
            db.add(ScheduleItem(project_id=p.id, key=k, name=name, duration_days=d, depends_on=dep, position=n))
        for n, (cat, desc, q, unit, cost) in enumerate([("Estrutura", "Concreto (valor fictício)", 120, "m³", 900), ("Esquadrias", "Portas de correr (valor fictício)", 3, "un", 18000), ("Paisagismo", "Jardim frontal", 1, "vb", None)]):
            db.add(BudgetItem(project_id=p.id, category=cat, description=desc, quantity=q, unit=unit, unit_cost=cost, source="Fictício, para demonstração" if cost else "", position=n))
        a = save_asset(db, p.id, "bim", "residencia-demonstracao.json", json.dumps(residence(), ensure_ascii=False).encode())
        e = build_experience(db, p, a)
        return f"Projeto DEMO-001 criado. Experiência v{e.version}: {e.status}."
