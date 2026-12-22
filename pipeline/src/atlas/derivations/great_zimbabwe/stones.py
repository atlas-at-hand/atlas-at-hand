"""The dry-stone walls of Great Zimbabwe, with the years they were built and how high they stood and stand.

content/great_zimbabwe/walls.yaml has the lines and their thickness in groups, traced from a published survey, and `stones` in
geography.yaml gives each group its name, its years, the height it had and what is left of it. A wall that lost its upper part is
two lines: the whole one until its people left, and the ruin since, whose top goes up and down as the stones fell.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place

# Every wall goes this far into the ground, so that none floats on a slope, and its line has a corner at least this often.
FOOT, STEP = 1.2, 5.0


def lines(geography: dict, traced: dict, heights: ground.Ground, seed: int = 1905) -> list[dict]:
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["stones"]:
        start, left = place.year(entry["from"]), place.year(entry.get("left", "now"))
        for row in traced[entry["group"]]:
            if isinstance(row, list):
                out += _measured(entry, row, heights, start)
                continue
            points = _corners(row["points"])
            tall = row.get("height", entry["height"])
            out.append(_line(entry, points, row["width"], heights, tall * rng.uniform(0.94, 1.06, len(points)), start, left))
            if left < place.NOW:
                rest = min(entry["ruin"] / entry["height"], 1.0) * tall
                out.append(_line(entry, points, row["width"], heights, rest * rng.uniform(0.55, 1.25, len(points)), left, place.NOW))
    return out


def _measured(entry: dict, row: list[list[float]], heights: ground.Ground, start: int) -> list[dict]:
    """A wall whose points have a thickness and a height each, as one line for every stretch between two of them."""
    out = []
    for a, b in zip(row, row[1:], strict=False):
        points = _corners([a[:2], b[:2]])
        ahead = (points[-1] - points[0]) / np.hypot(*(points[-1] - points[0]))
        # Thick stretches reach a little into one another, so that no gap opens where the wall bends.
        points[0] -= ahead * a[2] * 0.12
        points[-1] += ahead * b[2] * 0.12
        out.append(_line(entry, points, round((a[2] + b[2]) / 2, 1), heights, np.linspace(a[3], b[3], len(points)), start, place.NOW))
    return out


def _corners(points: list[list[float]]) -> np.ndarray:
    return np.array(place.line(points).segmentize(STEP).coords)


def _line(entry: dict, points: np.ndarray, width: float, heights: ground.Ground, tall: np.ndarray, start: int, end: int) -> dict:
    base = heights.at(points[:, 0], points[:, 1])
    return {"kind": "wall", "name": entry["name"], "from": start, "to": end, "width": width, "height": round(float(tall.max()), 1), "surface": "quartzite",
            "points": np.round(np.column_stack([points, base - FOOT, base + tall]), 1).tolist()}


def strips(walls: list[dict], room: float = 0.4) -> list[tuple[shapely.Geometry, int, int]]:
    """The land of the walls with their years, which houses keep clear of."""
    return [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + room), w["from"], w["to"]) for w in walls]
