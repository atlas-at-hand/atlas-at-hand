"""Today's buildings of Sparta and the villages of its valley, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures, with the
pieces of one house joined (baghdad/modern.py). Hardly any has a year. In the first blocks of the town of 1834 a share of them is old,
hand-drawn outlines say how far the town had grown by some years, and satellites give the rest (city/built.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.derivations.mycenae.modern import sites
from atlas.importers.osm import Feature

SOURCE_ID = "overture-sparta-2026"
PITCH = 0.38
# The middle of the town, around which blocks of flats stand, and how far they reach.
MIDDLE, REACH = (-40, 800), 1050
# Outside the town outlines lose the corners that do not show, and sheds are left out: tolerance and smallest area.
PLAIN, SHED = 1.2, 45


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    shut, town = sites(geography), prep(shapely.union_all([place.area(a) for a in geography["later"][-1]["areas"]]))
    out = []
    for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID):
        if shut.contains(r.middle):
            continue
        if town.contains(r.middle) or r.tags["building"] in CHURCHES:
            out.append(r)
        elif (shape := clean(r.shape, PLAIN)) is not None and shape.area >= SHED:
            out.append(today.Outline(r.name, r.tags, shape, r.middle))
    return out


def nearness(at: shapely.Point) -> float:
    """1 in the middle of the town, 0 from REACH metres away on."""
    return max(1 - np.hypot(at.x - MIDDLE[0], at.y - MIDDLE[1]) / REACH, 0.0)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1834) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=15)
    first = prep(place.area(geography["later"][1]["areas"][0]))
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own, reached = dice(row.name), later.year(row.middle)
        if reached is None:
            year = drawn
        elif first.contains(row.middle) and own.random() < 0.13 and row.shape.area < 320:
            year = int(own.integers(1860, 1935))
        else:
            year = max(int(own.triangular(1952, 1974, 2006)), reached)
        out.append(looks(row, started(row.tags, own) or year, nearness(row.middle), own))
    return out


def looks(row: today.Outline, year: int, near: float, rng: np.random.Generator) -> Building:
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    levels = number(row.tags.get("building:levels")) or 0
    levels = levels if levels <= 9 else 0
    if use in CHURCHES:
        return roofed(Building(row.shape, "church", min(4 + area**0.5 * 0.32, 13), year, place.NOW, seed=seed), PITCH)
    if use in SMALL or area < 34:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=False)
    if use in HALLS or (area > 650 and use not in ("apartments", "residential", "hotel") and near < 0.4):
        # Packing halls for oranges and olives, presses, stores and greenhouses.
        return roofed(Building(row.shape, "farm" if near == 0 else "hall", levels * 3.2 + 0.9 if levels else rng.uniform(4.4, 7.5), year, place.NOW, seed=seed, paved=near > 0), 0.2)
    if year < 1940:
        floors = levels or rng.choice([1, 1, 2] if near == 0 else [1, 2, 2])
        return roofed(Building(row.shape, "neoclassical" if near > 0 else "medieval", floors * 3.6 + 0.8, year, place.NOW, seed=seed), PITCH)
    if near > 0 and rng.random() < 0.2 + near * 1.1:
        return Building(row.shape, "polykatoikia", 3.2 * (levels or max(2, round(1.7 + 2.6 * near + rng.normal(0, 0.8)))) + 0.9, year, place.NOW, seed=seed)
    height = 3.1 * (levels or (1 if rng.random() < 0.45 else 2)) + 0.6
    own = Building(row.shape, "plastered" if rng.random() < 0.6 else "villa", height, year, place.NOW, seed=seed, paved=near > 0)
    return roofed(own, PITCH) if rng.random() < (0.6 if near > 0 else 0.85) else own
