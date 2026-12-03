"""Calibration d'une photo de table physique vers le repère de jeu (pouces), par homographie
4 points. Ne dépend d'aucune bibliothèque externe (système linéaire 8x8 résolu à la main) et ne
fait aucune hypothèse sur l'origine de l'image (photo, frame vidéo, frame de stream)."""
from __future__ import annotations


def _solve_linear(a: list[list[float]], b: list[float]) -> list[float]:
    """Résout A·x = b par élimination de Gauss avec pivot partiel. `a` : liste de lignes (carrée)."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-9:
            raise ValueError("points de calibration dégénérés (alignés ou dupliqués)")
        m[col], m[piv] = m[piv], m[col]
        pv = m[col][col]
        m[col] = [v / pv for v in m[col]]
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col]
                m[r] = [v - f * mv for v, mv in zip(m[r], m[col])]
    return [row[-1] for row in m]


def compute_homography(corners_px: list[tuple[float, float]],
                        corners_in: list[tuple[float, float]]) -> list[list[float]]:
    """Homographie photo (pixels) -> table (pouces) à partir de 4 couples de points, dans le même
    ordre (ex : coins de la table, haut-gauche/haut-droit/bas-droit/bas-gauche)."""
    if len(corners_px) != 4 or len(corners_in) != 4:
        raise ValueError("il faut exactement 4 points de calibration")
    a, b = [], []
    for (px, py), (x, z) in zip(corners_px, corners_in):
        a.append([px, py, 1, 0, 0, 0, -px * x, -py * x])
        b.append(x)
        a.append([0, 0, 0, px, py, 1, -px * z, -py * z])
        b.append(z)
    h = _solve_linear(a, b)
    return [[h[0], h[1], h[2]], [h[3], h[4], h[5]], [h[6], h[7], 1.0]]


def apply_homography(h: list[list[float]], px: float, py: float) -> tuple[float, float]:
    """Projette un point pixel vers une position (x, z) en pouces."""
    d = h[2][0] * px + h[2][1] * py + h[2][2]
    x = (h[0][0] * px + h[0][1] * py + h[0][2]) / d
    z = (h[1][0] * px + h[1][1] * py + h[1][2]) / d
    return round(x, 2), round(z, 2)
