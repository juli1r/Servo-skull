"""Vérifie que les données construites depuis des photos ont exactement la forme attendue par
recap_template.html et gif_render.render() (même format que recap.collect()).
Usage : python tests/verif_photo_capture.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from photo_capture import make_unit, make_capture, assemble_data, new_guid

bad = 0


def check(name, cond):
    global bad
    print(("OK    " if cond else "ÉCART ") + name)
    bad += not cond


g1, g2 = new_guid(), new_guid()
u1 = make_unit(g1, "Terminators", 6, 6, 10.0, -5.0)
u2 = make_unit(g2, "Grey Hunters", 4, 5, -8.0, 3.0)
check("unité a 11 champs (même forme que reduce_snapshot)", len(u1) == 11)
check("guid en position 0", u1[0] == g1)
check("nom en position 1", u1[1] == "Terminators")
check("pv actuel/max en position 2/3", u1[2] == 6 and u1[3] == 6)
check("x/z en position 4/5", u1[4] == 10.0 and u1[5] == -5.0)
check("squad key par défaut = guid", u1[9] == g1)

cap = make_capture("0001", round_=1, turn="Red", phase_name="Movement", units=[u1, u2])
check("capture a bien une liste 'units'", cap["units"] == [u1, u2])
check("capture a 'terrain' et 'objectives' vides (pas de décor en v0)",
      cap["terrain"] == [] and cap["objectives"] == [])

data = assemble_data({"w": 60, "d": 44}, "Red", {}, {g1: "Red", g2: "Blue"}, [cap])
for champ in ("board", "captures", "myColor", "players", "sides", "squadNames",
              "mission", "primaries", "layoutFit", "sidesDoubt", "redPositiveZ"):
    check(f"'{champ}' présent dans les données assemblées", champ in data)
check("squadNames déduit du nom d'unité", data["squadNames"][g1] == "Terminators")
check("sides reporte bien le camp de chaque guid", data["sides"][g1] == "Red" and data["sides"][g2] == "Blue")

sys.exit(1 if bad else 0)
