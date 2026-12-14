"""Vérifie les données des 45 layouts et l'identification d'une table par rapport à ce qu'annonce le jeu.
Usage: python tests/verif_layout_identite.py   (code retour 1 en cas d'échec)
Tables fabriquées à partir des empreintes officielles : aucune partie enregistrée n'est nécessaire."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import recap

L = {l["page"]: l for l in recap._layouts()}
fails = []


def check(name, cond):
    print(("OK    " if cond else "ÉCHEC ") + name)
    if not cond:
        fails.append(name)


def table(page):
    """Socles TTS posés exactement là où le layout de cette page les met."""
    out = []
    for f in L[page]["footprints"]:
        x, y, w, h = f["bbox"]
        wx, wz = recap._pdf_world(x + w / 2, y + h / 2, (1, 1))
        out.append([wx, wz, 0, h, w, 1, 1, 0])
    return out


def identify(real, said_pair, said_letter):
    cache = {"_hint": {"pair": recap._head_pair(L[said_pair]["head"]), "letter": said_letter}}
    terrain = table(real)
    recap._official(terrain, cache)
    return cache["_fit"], terrain


# --- données
check("45 layouts", len(L) == 45)
check("16 empreintes par layout", all(len(l["footprints"]) == 16 for l in L.values()))
check("empreintes dans le plateau 44x60",
      all(-0.2 <= x <= 44.2 and -0.2 <= y <= 60.2 for l in L.values() for f in l["footprints"] for x, y in f["poly"]))
check("zones présentes", all(l["zones"]["atk"] and l["zones"]["def"] for l in L.values()))
check("2 trapèzes par pièce 8x11.5 quand il y en a",
      all(len([f for f in l["footprints"] if f.get("trap")]) % 2 == 0 for l in L.values()))

# --- identification : chaque table annoncée correctement est reconnue
wrong = []
for page, l in L.items():
    fit, _ = identify(page, page, l["layout"])
    if not fit or fit.get("rejected") or fit["page"] != page:
        wrong.append(page)
check(f"45 tables annoncées juste reconnues (ratées : {wrong})", not wrong)

# --- le jeu annonce la mauvaise lettre : on retrouve le bon layout de la paire
fit, _ = identify(10, 9, "A")
check("lettre annoncée fausse (A au lieu de B) : layout réel retrouvé", not fit.get("rejected") and fit["page"] == 10)

# --- table qui ne ressemble à aucun layout de la paire annoncée : rejet, formes TTS conservées
fit, terrain = identify(40, 9, "A")
check("table étrangère à la paire annoncée : rejetée", bool(fit) and fit.get("rejected") is True)
check("table rejetée : les socles TTS restent affichés", terrain == table(40))

sys.exit(1 if fails else 0)
