"""Construit les données d'une partie physique (photos) dans le format exact attendu par
app/recap_template.html et app/gif_render.py (même format que recap.collect()), pour réutiliser
ce moteur sans aucune modification."""
from __future__ import annotations

import itertools

_guid_counter = itertools.count(1)


def new_guid() -> str:
    return f"photo{next(_guid_counter):04d}"


def make_unit(guid: str, name: str, cur: int, mx: int, x: float, z: float,
              sq: str | None = None, ry: float = 0.0, sx: float = 1.0, sz: float = 1.0,
              lead: bool = False) -> list:
    """Même forme que recap.reduce_snapshot() : [guid, name, cur, mx, x, z, ry, sx, sz, sq, lead]."""
    return [guid, name, cur, mx, round(x, 2), round(z, 2), ry, sx, sz, sq or guid, 1 if lead else 0]


def make_capture(cap_id: str, round_: int, turn: str, phase_name: str, units: list[list]) -> dict:
    return {"id": cap_id, "kind": "photo", "round": round_, "turn": turn, "phaseName": phase_name,
            "vp": {"Red": 0, "Blue": 0}, "cp": {"Red": 0, "Blue": 0}, "score": {}, "cards": {},
            "units": units, "terrain": [], "objectives": []}


def assemble_data(board: dict, my_color: str, players: dict, sides: dict[str, str],
                   captures: list[dict]) -> dict:
    squad_names: dict[str, str] = {}
    for c in captures:
        for u in c["units"]:
            squad_names.setdefault(u[9], u[1])
    return {"ttsSaves": [], "squadNames": squad_names, "myColor": my_color, "players": players,
            "board": board, "sides": sides, "created": None, "mode": "photo",
            "sidesDoubt": [], "redPositiveZ": True, "captures": captures,
            "mission": {}, "primaries": {}, "layoutFit": None, "folder": "photo"}
