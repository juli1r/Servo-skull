"""Reconstruit layouts_officiels.json quand des pages du Event Companion sont des images.

Depuis l'édition du 09-12-2026, les 26 layouts modifiés sont des images dans le PDF :
extract_layouts.py n'y lit rien. Leurs empreintes et zones viennent des données de
rapidingress.com (terrain-data-11e.js, en pouces), qui collent aux 19 layouts restés
vectoriels à 0,04" en moyenne (0,3" au pire) : le script le revérifie à chaque passage.

Usage : python app/data/rebuild_updated_layouts.py [export.json]
  export.json (facultatif) : ELEVEN_E_LAYOUTS en JSON, points en [x, y] ; réécrit alors
  rapidingress_raw.json. Sans argument, repart de rapidingress_raw.json.
Les 19 layouts inchangés sont repris tels quels de layouts_officiels.json.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# pages restées vectorielles dans l'édition du 09-12 (layouts non modifiés)
UNCHANGED = {9, 13, 18, 21, 22, 24, 25, 28, 29, 30, 34, 36, 37, 38, 46, 48, 49, 50, 52}
# layouts inchangés dont les anciennes zones coupaient droit là où le document a un arc de cercle
CURVED = {13, 24, 34}


def convert(export: list) -> list:
    """Export brut (repère 60x44 paysage, x/y inversés par rapport au PDF) -> repère PDF 44x60."""
    def tr(points):
        return [[round(p[1], 2), round(p[0], 2)] for p in points]

    out = []
    for lay in export:
        bases = [t for t in lay["terrain"] if t["base"]]
        dense = [t for t in lay["terrain"] if not t["base"]]
        index = {t["area"]: i for i, t in enumerate(bases)}
        zones = {z["type"]: tr(z["points"]) for z in lay["zones"]}
        out.append({"title": f"{lay['label']} Layout {lay['variant']}",
                    "types": [t["type"] for t in bases],
                    "grey": [tr(t["points"]) for t in bases],
                    "green": [tr(t["points"]) for t in dense],
                    "greenPiece": [index[t["area"]] for t in dense],
                    "greenCodes": [t.get("codes") or [] for t in dense],
                    "atk": zones["opponent"], "def": zones["player"]})
    return out


def _closed(poly):
    return poly if poly[0] == poly[-1] else poly + [poly[0]]


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if not (dx or dy) else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _gap(a, b):
    """Écart maximal entre deux contours (Hausdorff, sommet vers segment, dans les deux sens)."""
    def one(x, y):
        return max(min(_seg_dist(p, y[i - 1], y[i]) for i in range(len(y))) for p in x)
    return max(one(a, b), one(b, a))


def _mean(points):
    return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)


def _area_center(poly):
    """Barycentre de la surface (insensible au nombre et à la répartition des points du contour)."""
    a = cx = cy = 0.0
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        k = x0 * y1 - x1 * y0
        a, cx, cy = a + k, cx + (x0 + x1) * k, cy + (y0 + y1) * k
    return cx / (3 * a), cy / (3 * a)


def _move(points, src_center, dst_center, deg, flip, dx=0.0, dy=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    out = []
    for px, py in points:
        x, y = flip * (px - src_center[0]), py - src_center[1]
        out.append([dst_center[0] + c * x - s * y + dx, dst_center[1] + s * x + c * y + dy])
    return out


def _trap_templates(layouts):
    """Pièces 8x11.5 des layouts inchangés : (contour officiel, trapèze nominal)."""
    out = [(f["poly"], f["trap"]) for lay in layouts if lay["page"] in UNCHANGED
           for f in lay["footprints"] if f.get("trap")]
    if not out:
        raise SystemExit("aucun trapèze de référence dans les layouts inchangés")
    return out[:4]  # les deux versions en miroir du kit, à deux orientations


def _trap_for(poly, templates):
    """Retrouve la position de la pièce par superposition des contours, puis y pose son trapèze.
    Retourne (trapèze, écart maximal entre les deux contours)."""
    center = _area_center(poly)
    tries = []
    for src, trap in templates:
        sc = _area_center(src)
        for flip in (1, -1):
            for deg in range(0, 360, 2):
                gap = _gap(_move(src, sc, center, deg, flip), poly)
                tries.append((gap, deg, flip, src, sc, trap))
    tries.sort(key=lambda t: t[0])
    gap, deg, flip, src, sc, trap = tries[0]
    dx = dy = 0.0
    for step in (0.5, 0.25, 0.1, 0.05):  # affinage : angle et translation
        better = True
        while better:
            better = False
            for d in ((step, 0, 0), (-step, 0, 0), (0, step, 0), (0, -step, 0), (0, 0, step), (0, 0, -step)):
                g = _gap(_move(src, sc, center, deg + d[0], flip, dx + d[1], dy + d[2]), poly)
                if g < gap - 1e-4:
                    gap, deg, dx, dy, better = g, deg + d[0], dx + d[1], dy + d[2], True
                    break
    moved = _move(trap, sc, center, deg, flip, dx, dy)
    return [[round(x, 2), round(y, 2)] for x, y in moved], gap


def check(layouts, raw) -> float:
    """Écart maximal entre les données tierces et les contours officiels des layouts inchangés."""
    worst = 0.0
    for lay, src in zip(layouts, raw):
        if lay["page"] not in UNCHANGED:
            continue
        for poly in src["grey"]:
            f = min(lay["footprints"], key=lambda f: math.dist(_mean(poly), _mean(f["poly"])))
            worst = max(worst, _gap(poly, f["poly"]))
    return worst


def rebuild(layouts: list, raw: list) -> list:
    from extract_layouts import letters_for  # pdfplumber requis pour ce seul emprunt

    templates = _trap_templates(layouts)
    out = []
    for lay, src in zip(layouts, raw):
        zones = {k: _closed(src[k]) for k in ("atk", "def")}
        if lay["page"] in UNCHANGED:
            out.append(dict(lay, zones=zones) if lay["page"] in CURVED else lay)
            continue
        badges = [(code, *_mean(poly)) for poly, codes in zip(src["green"], src["greenCodes"]) for code in codes]
        footprints = []
        for i, (kind, poly) in enumerate(zip(src["types"], src["grey"])):
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            own = sorted({c for j, codes in zip(src["greenPiece"], src["greenCodes"]) if j == i for c in codes})
            f = {"bbox": [min(xs), min(ys), round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2)],
                 "poly": _closed(poly), "letters": own or letters_for(poly, badges)}
            if kind == "polygon_8x11.5":
                f["trap"], gap = _trap_for(poly, templates)
                if gap > 0.35:
                    raise SystemExit(f"page {lay['page']}: pièce 8x11.5 non reconnue (écart {gap:.2f}\")")
                print(f"  p.{lay['page']} trapèze posé, écart {gap:.2f}\"")
            footprints.append(f)
        out.append(dict(lay, footprints=footprints, zones=zones))
    return out


def main():
    sys.path.insert(0, str(HERE))
    raw_path = HERE / "rapidingress_raw.json"
    if len(sys.argv) > 1:
        raw = convert(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
        raw_path.write_text(json.dumps(raw, separators=(",", ":")), encoding="utf-8")
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    path = HERE / "layouts_officiels.json"
    layouts = json.loads(path.read_text(encoding="utf-8"))
    assert len(layouts) == len(raw) == 45
    worst = check(layouts, raw)
    print(f"écart maximal sur les layouts inchangés : {worst:.2f}\"")
    if worst > 0.35:
        raise SystemExit("les données tierces ne collent plus au document officiel : rien n'est écrit")
    out = rebuild(layouts, raw)
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(len(out), "layouts écrits")


if __name__ == "__main__":
    main()
