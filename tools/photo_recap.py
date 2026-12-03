"""Outil interactif : à partir des photos d'une partie physique (une par tour/phase, triées par
nom de fichier), calibre chaque photo sur le repère officiel (pouces) en cliquant les 4 coins de
la table, pointe les figurines à la main, puis produit recap.html et evolution-du-plan.gif en
réutilisant tel quel le moteur de app/recap.py et app/gif_render.py.

Usage : python tools/photo_recap.py <dossier_de_partie>
Le dossier doit contenir les photos (.jpg/.jpeg/.png), nommées pour trier dans l'ordre
chronologique (ex : 01_tour1.jpg, 02_tour2.jpg, ...).
"""
from __future__ import annotations

import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import simpledialog

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from PIL import Image, ImageTk  # noqa: E402

import gif_render  # noqa: E402
import photo_calib  # noqa: E402
import photo_capture  # noqa: E402
import recap  # noqa: E402

CORNER_LABELS = ["coin haut-gauche", "coin haut-droit", "coin bas-droit", "coin bas-gauche"]


def board_corners(board: dict) -> list[tuple[float, float]]:
    hw, hd = board["w"] / 2, board["d"] / 2
    return [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]


class PhotoPointer:
    """Une fenêtre par photo : clique les 4 coins de la table puis chaque figurine."""

    def __init__(self, image_path: Path, board: dict):
        self.board = board
        self.img = Image.open(image_path)
        self.img.thumbnail((1400, 1000))
        self.root = tk.Tk()
        self.root.title(image_path.name)
        self.photo = ImageTk.PhotoImage(self.img)
        self.canvas = tk.Canvas(self.root, width=self.img.width, height=self.img.height)
        self.canvas.pack()
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)
        self.status = tk.Label(self.root, text="")
        self.status.pack()
        self.corners_px: list[tuple[float, float]] = []
        self.units: list[list] = []
        self.sides: dict[str, str] = {}
        self.h = None
        self.canvas.bind("<Button-1>", self._on_click)
        self._update_status()
        self.root.mainloop()

    def _update_status(self):
        if len(self.corners_px) < 4:
            txt = f"Clique le {CORNER_LABELS[len(self.corners_px)]} de la table"
        else:
            txt = f"Calibré. Clique une figurine ({len(self.units)} posées). Ferme la fenêtre quand c'est fini."
        self.status.config(text=txt)

    def _on_click(self, event):
        if len(self.corners_px) < 4:
            self.corners_px.append((event.x, event.y))
            self.canvas.create_oval(event.x - 4, event.y - 4, event.x + 4, event.y + 4,
                                     outline="yellow", width=2)
            if len(self.corners_px) == 4:
                self.h = photo_calib.compute_homography(self.corners_px, board_corners(self.board))
            self._update_status()
            return
        x, z = photo_calib.apply_homography(self.h, event.x, event.y)
        info = simpledialog.askstring(
            "Figurine",
            f"Position ({x:.1f}, {z:.1f}) po. Entre : nom;camp(R/B);pv_actuel/pv_max\nex: Terminators;R;6/6")
        if not info:
            return
        try:
            name, side_code, hp = [p.strip() for p in info.split(";")]
            cur, mx = (int(v) for v in hp.split("/"))
        except ValueError:
            self.status.config(text="Format invalide, figurine ignorée. Format : nom;camp;pv/pvmax")
            return
        side = "Red" if side_code.upper().startswith("R") else "Blue"
        guid = photo_capture.new_guid()
        self.units.append(photo_capture.make_unit(guid, name, cur, mx, x, z))
        self.sides[guid] = side
        self.canvas.create_oval(event.x - 6, event.y - 6, event.x + 6, event.y + 6,
                                 outline="red" if side == "Red" else "blue", width=2)
        self.canvas.create_text(event.x, event.y - 10, text=name, fill="white")
        self._update_status()


def main():
    if len(sys.argv) != 2:
        print("Usage : python tools/photo_recap.py <dossier_de_partie>")
        sys.exit(1)
    folder = Path(sys.argv[1])
    photos = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not photos:
        print(f"Aucune photo (.jpg/.png) trouvée dans {folder}")
        sys.exit(1)
    board = {"w": 60, "d": 44}
    sides: dict[str, str] = {}
    captures = []
    for i, photo in enumerate(photos, start=1):
        print(f"--- {photo.name} ({i}/{len(photos)}) ---")
        pointer = PhotoPointer(photo, board)
        sides.update(pointer.sides)
        captures.append(photo_capture.make_capture(f"{i:04d}", round_=i, turn="",
                                                     phase_name=photo.stem, units=pointer.units))
        (folder / "photo_session.json").write_text(
            json.dumps({"board": board, "sides": sides, "captures": captures},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")
    data = photo_capture.assemble_data(board, "Red", {}, sides, captures)
    html = recap.TEMPLATE.replace("/*__DATA__*/null",
                                   json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (folder / "recap.html").write_text(html, encoding="utf-8")
    gif_render.render(data, folder / "evolution-du-plan.gif")
    print(f"Terminé : {folder / 'recap.html'} et {folder / 'evolution-du-plan.gif'}")


if __name__ == "__main__":
    main()
