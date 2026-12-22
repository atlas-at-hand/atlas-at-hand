"""The lesser temples of Varanasi: those of OpenStreetMap at their places, and the many more of the old city by rule.

A survey of the 1830s counted about 1,000 temples in the city. The map has the outline of some, whose years it does not
give, and nothing says where the others stood, so they are estimates and stand between the houses near the river.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import Outline, dice, started

# Within this many metres of the middle, and not smaller or larger than this many square metres.
NEAR, SMALLEST, LARGEST = 9_000, 30, 1600
COLOURS = ("stone", "stone", "red", "white", "ochre")


def is_temple(row: Outline) -> bool:
    return row.tags.get("religion") in ("hindu", "jain") or (row.tags.get("building") == "temple" and row.tags.get("religion") in (None, "hindu", "jain"))


def recipe(width: float, depth: float, rng: np.random.Generator) -> dict:
    height = float(np.clip(5 + 0.62 * min(width, depth) * rng.uniform(0.85, 1.3), 7, 24))
    shape = {"kind": "nagara", "width": round(width, 1), "depth": round(depth, 1), "height": round(height, 1), "colour": str(rng.choice(COLOURS))}
    return shape if depth > width * 1.15 else {**shape, "hall": False}


def minor(rows: list[Outline], heights: Ground, old: BaseGeometry, taken: BaseGeometry) -> tuple[list[dict], set[str], list[tuple]]:
    """The temples of today's map for the index, the names of their outlines, and their land with its years."""
    out, names, land = [], set(), []
    shapely.prepare([old, taken])
    for row in rows:
        if not is_temple(row) or np.hypot(row.middle.x, row.middle.y) > NEAR or not SMALLEST < row.shape.area < LARGEST or taken.contains(row.middle):
            continue
        rng = dice(row.name)
        corners = box_around(row.shape)
        long, wide = corners[1] - corners[0], corners[2] - corners[1]
        if np.hypot(*long) < np.hypot(*wide):
            long, wide = wide, long
        depth, width = float(np.hypot(*long)), float(np.hypot(*wide))
        if width < 4.5 or depth > 3 * width or row.shape.area < 0.55 * width * depth:
            continue
        # The front is the end nearer to the east.
        turn = float(np.degrees(np.arctan2(*long)) % 360)
        turn = min((turn, (turn + 180) % 360), key=lambda a: abs((a - 80 + 180) % 360 - 180))
        start = started(row.tags, rng) or (int(rng.integers(1735, 1900)) if old.contains(row.middle) else int(rng.integers(1880, 2005)))
        x, y = corners.mean(axis=0)
        out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": recipe(width * 0.96, depth * 0.96, rng),
                    "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        names.add(row.name)
        land.append((shapely.union_all([row.shape, place.rectangle(x, y, width, depth, turn)]), start, place.NOW))
    return out, names, land


def by_rule(geography: dict, river: BaseGeometry, heights: Ground, closed: BaseGeometry, seed: int = 1834) -> tuple[list[dict], list[tuple]]:
    """Small temples between the houses of the old city, denser near the river, each with the years it is thought to have
    stood. Those before 1194, before 1669 and from the Marathas on are three sets."""
    rng = np.random.default_rng(seed)
    out, land = [], []
    spots: list[shapely.Point] = []
    shapely.prepare(closed)
    for entry in geography["shrines"]:
        area, first, last = place.area(entry["area"]), place.year(entry["from"]), place.year(entry["to"])
        x0, y0, x1, y1 = area.bounds
        made = 0
        for x, y in rng.uniform((x0, y0), (x1, y1), (entry["count"] * 40, 2)):
            if made == entry["count"]:
                break
            at = shapely.Point(x, y)
            if not area.contains(at) or closed.contains(at) or rng.random() > np.exp(-river.distance(at) / 500):
                continue
            if spots and shapely.distance(np.array(spots, dtype=object), at).min() < 24:
                continue
            wide = float(rng.uniform(5, 8.5))
            deep = wide * float(rng.choice([1.0, 1.0, 1.5]))
            turn = float(rng.choice([0, 90, 180, 270]) + rng.uniform(-12, 12)) % 360
            start = int(rng.integers(first, max(first + 1, min(first + (last - first) // 2, 1870))))
            end = last if last >= place.NOW else last - int(rng.integers(0, 12))
            out.append({"at": [round(float(x), 1), round(float(y), 1), round(float(heights.at(x, y)[0]), 1)], "turn": round(turn, 1), "shape": recipe(wide, deep, rng),
                        "phases": [{"from": start, "to": end, "look": "whole"}]})
            land.append((place.rectangle(x, y, wide + 3, deep + 3, turn), start, end))
            spots.append(at)
            made += 1
    return out, land
