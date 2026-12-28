"""Cinco estilos: materiais por função, com nome e acabamento. Nenhum altera geometria.

`texture` aponta para um material fotografado em frontend/public/materials. Com `tint`, a foto dá o desenho e
`color` dá a cor; sem `tint`, vale a cor natural da foto e `color` serve de amostra na interface.
"""
import re


def _m(label, finish, color, texture=None, rough=0.7, metal=0.0, tint=False, tile=None):
    kind = {"wood": "wood", "marble": "marble", "stone": "stone", "fabric": "fabric"}.get(_KIND.get(texture, ""), "plain")
    return {"label": label, "finish": finish, "color": color, "texture": texture, "kind": kind, "roughness": rough, "metalness": metal, "tint": tint, "tile": tile}


_KIND = {**dict.fromkeys(("herringbone", "oak_planks", "dark_planks", "walnut", "smoked_oak", "oak", "ash"), "wood"),
         **dict.fromkeys(("carrara", "marquina", "botticino", "statuario"), "marble"), **dict.fromkeys(("travertine", "travertine_vein", "plaster"), "stone"),
         **dict.fromkeys(("linen", "boucle", "wool", "leather", "weave"), "fabric")}
TEXTURES = frozenset(_KIND)
# Função de cada material, na ordem em que a ficha é apresentada
ROLES = {"floor": "Piso", "floor_wet": "Piso de áreas molhadas", "floor_ext": "Piso externo", "wall": "Paredes", "wall_ext": "Fachada", "ceiling": "Teto", "stone": "Bancadas e ilha",
         "accent": "Painéis e lareira", "wood": "Marcenaria", "door": "Portas", "frame": "Esquadrias", "metal": "Metais", "fabric": "Estofados", "fabric2": "Tecidos de destaque", "rug": "Tapetes",
         "curtain": "Cortinas", "roof": "Cobertura"}


def _style(name, desc, **m):
    base = {"ceiling": _m("Gesso liso", "Pintura fosca branca", "#f4f2ee", "plaster", 0.95, tint=True), "curtain": _m("Voil de linho", "Leve transparência", "#f1ece2", "linen", 1, tint=True),
            "roof": _m("Laje impermeabilizada", "Cinza mineral", "#77787a", "plaster", 0.95, tint=True, tile=(3.0, 1.0))}
    return {"name": name, "description": desc, "status": "ready", "materials": {k: {**base, **m}[k] for k in ROLES}}


SLAB, LARGE = [1.2, 1.2], [0.9, 1.8]
STYLES = {
    "modern-luxury": _style("Modern Luxury", "Mármore claro, nogueira e latão discreto.",
        floor=_m("Mármore Botticino", "Polido, placas de 120 × 120 cm", "#b8a897", "botticino", 0.14, tile=SLAB), floor_wet=_m("Mármore Statuario", "Levigado, placas de 120 × 120 cm", "#eeece8", "statuario", 0.32, tile=SLAB),
        floor_ext=_m("Travertino navona", "Escovado, placas de 90 × 180 cm", "#d8c8ae", "travertine", 0.7, tile=LARGE), wall=_m("Pintura mineral", "Fosco aveludado, branco quente", "#ece6dc", "plaster", 0.92, tint=True),
        wall_ext=_m("Travertino navona", "Levigado, placas de 90 × 180 cm", "#ddcfb6", "travertine", 0.65, tile=LARGE), accent=_m("Nogueira americana", "Lâmina natural, verniz acetinado", "#7a5a43", "walnut", 0.45),
        wood=_m("Nogueira americana", "Lâmina natural, verniz acetinado", "#7a5a43", "walnut", 0.45), stone=_m("Mármore Carrara", "Polido, chapa inteira", "#dadbdd", "carrara", 0.1, tint=True),
        metal=_m("Latão escovado", "Acetinado", "#b8935a", rough=0.28, metal=1), fabric=_m("Bouclê", "Marfim", "#ddd5c8", "boucle", 1, tint=True), fabric2=_m("Couro natural", "Conhaque", "#86624a", "leather", 0.5, tint=True),
        rug=_m("Lã tramada à mão", "Areia", "#c9bfb0", "weave", 1, tint=True), door=_m("Nogueira americana", "Lâmina natural, veio vertical", "#7a5a43", "walnut", 0.5), frame=_m("Alumínio anodizado", "Bronze escuro", "#40362e", rough=0.4, metal=0.8)),
    "contemporary-black": _style("Contemporary Black", "Mármore negro, carvalho defumado e aço preto.",
        floor=_m("Carvalho defumado", "Tábuas largas, óleo fosco", "#6d5240", "dark_planks", 0.5, tint=True), floor_wet=_m("Mármore Nero Marquina", "Levigado, placas de 120 × 120 cm", "#3a3b3b", "marquina", 0.3, tile=SLAB),
        floor_ext=_m("Travertino grigio", "Escovado, placas de 90 × 180 cm", "#8b857c", "travertine_vein", 0.75, tint=True, tile=LARGE), wall=_m("Pintura mineral", "Fosco, cinza claro", "#d2cec8", "plaster", 0.92, tint=True),
        wall_ext=_m("Reboco mineral", "Desempenado, grafite", "#55565a", "plaster", 0.92, tint=True), accent=_m("Mármore Nero Marquina", "Polido, chapa inteira", "#3a3b3b", "marquina", 0.12),
        wood=_m("Carvalho defumado", "Lâmina escurecida, fosco", "#4a3a2f", "smoked_oak", 0.55, tint=True), stone=_m("Mármore Nero Marquina", "Polido, chapa inteira", "#3a3b3b", "marquina", 0.1),
        metal=_m("Aço preto", "Acetinado", "#26262a", rough=0.38, metal=0.9), fabric=_m("Lã espinha de peixe", "Grafite claro", "#7c7a78", "wool", 1, tint=True), fabric2=_m("Couro natural", "Tabaco", "#6b4a37", "leather", 0.5, tint=True),
        rug=_m("Lã tramada à mão", "Cinza", "#8a8580", "weave", 1, tint=True), door=_m("Carvalho defumado", "Lâmina escurecida, fosco", "#3f3129", "smoked_oak", 0.55, tint=True), frame=_m("Alumínio", "Pintura preta fosca", "#18181a", rough=0.45, metal=0.6)),
    "organic-luxury": _style("Organic Luxury", "Carvalho natural, travertino e linho.",
        floor=_m("Carvalho natural", "Tábuas largas, óleo fosco", "#a78866", "oak_planks", 0.55), floor_wet=_m("Travertino navona", "Levigado, placas de 90 × 180 cm", "#dfcfb2", "travertine", 0.4, tile=LARGE),
        floor_ext=_m("Travertino navona", "Escovado, placas de 90 × 180 cm", "#dfcfb2", "travertine", 0.75, tile=LARGE), wall=_m("Reboco de argila", "Desempenado, areia clara", "#e9dfcf", "plaster", 0.95, tint=True),
        wall_ext=_m("Reboco de argila", "Desempenado, areia", "#ded0ba", "plaster", 0.95, tint=True), accent=_m("Travertino romano", "Veio aparente, chapa inteira", "#a5988a", "travertine_vein", 0.45),
        wood=_m("Carvalho natural", "Lâmina, óleo fosco", "#a07c56", "oak", 0.55), stone=_m("Travertino romano", "Levigado, veio aparente", "#a5988a", "travertine_vein", 0.3),
        metal=_m("Bronze", "Patinado", "#7d6748", rough=0.45, metal=0.9), fabric=_m("Linho lavado", "Cru", "#e3d9c8", "linen", 1, tint=True), fabric2=_m("Linho lavado", "Verde sálvia", "#88907a", "linen", 1, tint=True),
        rug=_m("Juta tramada", "Natural", "#cdbb9c", "weave", 1, tint=True), door=_m("Carvalho natural", "Lâmina, veio vertical", "#a07c56", "oak", 0.55), frame=_m("Madeira carvalho", "Óleo externo", "#8a6a49", "oak", 0.6)),
    "minimalist-premium": _style("Minimalist Premium", "Microcimento, branco quente e freixo.",
        floor=_m("Microcimento", "Contínuo, cinza claro", "#c3bfb8", "plaster", 0.5, tint=True), floor_wet=_m("Microcimento", "Contínuo, selado", "#b5b1aa", "plaster", 0.42, tint=True),
        floor_ext=_m("Microcimento", "Antiderrapante", "#bcb8b1", "plaster", 0.85, tint=True), wall=_m("Pintura mineral", "Fosco, branco", "#f4f2ed", "plaster", 0.94, tint=True), wall_ext=_m("Reboco mineral", "Desempenado, branco", "#efece6", "plaster", 0.94, tint=True),
        accent=_m("Freixo", "Lâmina clara, fosco", "#c3a78a", "ash", 0.6), wood=_m("Freixo", "Lâmina clara, fosco", "#c3a78a", "ash", 0.6), stone=_m("Mármore Statuario", "Levigado, chapa inteira", "#eeece8", "statuario", 0.22),
        metal=_m("Aço inox", "Escovado", "#a5a6a8", rough=0.32, metal=1), fabric=_m("Bouclê", "Branco", "#ebe7e0", "boucle", 1, tint=True), fabric2=_m("Linho lavado", "Cinza pérola", "#b9b5ad", "linen", 1, tint=True),
        rug=_m("Lã tramada à mão", "Branco", "#e4e0d8", "weave", 1, tint=True), door=_m("Laca", "Branco fosco", "#f0eee9", rough=0.6), frame=_m("Alumínio anodizado", "Natural", "#b9babb", rough=0.4, metal=0.8)),
}
SIGNATURE_KEYS = ("floor", "wall", "wood", "stone", "metal", "fabric")
SIGNATURE_FLOOR = {"wood": ("Madeira", "Espinha de peixe, óleo fosco", "herringbone", 0.5, None), "marble": ("Mármore", "Polido, placas de 120 × 120 cm", "botticino", 0.14, SLAB),
                   "stone": ("Pedra natural", "Levigada, placas de 90 × 180 cm", "travertine", 0.45, LARGE)}


def for_project(briefing: dict) -> dict:
    sig = (briefing or {}).get("signature") or {}
    bad = [k for k in SIGNATURE_KEYS if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(sig.get(k, "")))]
    if bad:
        s = {"name": "Signature Residence", "status": "pending", "materials": None,
             "description": "Aguarda as preferências do cliente: defina as cores de assinatura no briefing do projeto."}
    else:
        f, w, wd, st, mt, fb = (sig[k] for k in SIGNATURE_KEYS)
        label, finish, tex, rough, tile = SIGNATURE_FLOOR.get(sig.get("floor_kind"), SIGNATURE_FLOOR["wood"])
        t = lambda *a, **k: _m(*a, **k, tint=True)
        tone = "Tom escolhido pelo cliente"
        s = _style("Signature Residence", sig.get("description") or "Desenvolvido a partir das preferências do cliente.",
                   floor=t(label, finish, f, tex, rough, tile=tile), floor_wet=t("Pedra natural", "Levigada, placas de 90 × 180 cm", st, "travertine", 0.4, tile=LARGE),
                   floor_ext=t("Pedra natural", "Escovada, placas de 90 × 180 cm", st, "travertine", 0.75, tile=LARGE), wall=t("Pintura mineral", tone, w, "plaster", 0.92), wall_ext=t("Reboco mineral", tone, w, "plaster", 0.94),
                   accent=t("Pedra com veio aparente", tone, st, "travertine_vein", 0.4), wood=t("Madeira em lâmina", tone, wd, "walnut", 0.45), stone=t("Pedra com veio aparente", "Polida, chapa inteira", st, "travertine_vein", 0.12),
                   metal=_m("Metal acetinado", tone, mt, rough=0.32, metal=0.95), fabric=t("Linho", tone, fb, "linen", 1), fabric2=t("Couro natural", "No tom da marcenaria", wd, "leather", 0.5), rug=t("Lã tramada à mão", "No tom dos tecidos", fb, "weave", 1),
                   door=t("Madeira em lâmina", "Veio vertical", wd, "walnut", 0.5), frame=_m("Metal acetinado", tone, mt, rough=0.4, metal=0.8))
    return {**STYLES, "signature-residence": s}
