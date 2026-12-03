"""Vérifie l'homographie photo -> coordonnées table (pouces) sur des cas connus.
Usage : python tests/verif_photo_calib.py   (code retour 1 si un cas échoue)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from photo_calib import compute_homography, apply_homography

bad = 0


def check(name, corners_px, corners_in, probe_px, expected_in, tol=0.05):
    global bad
    h = compute_homography(corners_px, corners_in)
    x, z = apply_homography(h, *probe_px)
    ex, ez = expected_in
    ok = abs(x - ex) <= tol and abs(z - ez) <= tol
    print(("OK    " if ok else "ÉCART ") + f"{name}: attendu {expected_in}, obtenu ({x}, {z})")
    bad += not ok


# Table 60x44 po (standard 40k), coins dans l'ordre haut-gauche, haut-droit, bas-droit, bas-gauche.
board_in = [(-30, -22), (30, -22), (30, 22), (-30, 22)]

# Vue bien droite au-dessus (rectangle 1000x733 px) : le centre de l'image = centre de la table.
check("vue droite, centre", [(0, 0), (1000, 0), (1000, 733), (0, 733)], board_in, (500, 366.5), (0, 0))
check("vue droite, coin haut-gauche", [(0, 0), (1000, 0), (1000, 733), (0, 733)], board_in, (0, 0), (-30, -22))

# Vue en biais (trapèze : le bord proche de l'appareil photo parait plus large). Par symétrie
# gauche/droite de la configuration, le milieu du bord bas doit retomber exactement sur (0, 22)
# même avec la distorsion de perspective.
corners_px_biais = [(150, 0), (850, 0), (1000, 700), (0, 700)]
check("vue en biais, milieu bord proche", corners_px_biais, board_in, (500, 700), (0, 22))

try:
    compute_homography([(5, 5), (5, 5), (5, 5), (5, 5)], board_in)
    print("ÉCART 4 points identiques : aurait dû lever ValueError")
    bad += 1
except ValueError:
    print("OK    4 points identiques détectés comme dégénérés")

sys.exit(1 if bad else 0)
