"""Today's buildings of Selçuk, Kuşadası and the villages, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures,
with the pieces of one house joined (baghdad/modern.py). None has a year. Hand-drawn outlines say how far the towns had grown
by some years, and satellites give the rest (city/built.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.derivations.troy import modern as troy
from atlas.importers.osm import Feature

SOURCE_ID = "overture-ephesus-2026"
PITCH = 0.42
# Şirince keeps its houses of the 19th century, inside this many metres of its middle (x, y).
SIRINCE = (8300.0, 960.0, 330.0)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], site: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the walls of the excavation that the programs took for houses."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    return [r for r in rows if not (site.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1914) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        year = started(row.tags, own) or later.year(row.middle) or drawn
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    levels = number(row.tags.get("building:levels"))
    seed = int(rng.integers(1, 32000))
    at = row.middle
    if use in CHURCHES or use in HALLS or area < 35:
        return troy.looks(row, year, rng)
    if np.hypot(at.x - SIRINCE[0], at.y - SIRINCE[1]) < SIRINCE[2]:
        return roofed(Building(row.shape, "whitewashed", rng.uniform(4.6, 6.8), year, place.NOW, seed=seed), 0.4)
    seaside = at.y < -5200 and at.x < -2500
    town = seaside or (np.hypot(at.x - 2900, at.y - 1500) < 1500)
    if not town:
        return troy.looks(row, year, rng)
    if area > 900 and not levels:
        # Hotels by the sea, halls and depots elsewhere.
        return Building(row.shape, "flats", rng.uniform(13, 24), year, place.NOW, seed=seed) if seaside and rng.random() < 0.6 else troy.looks(row, year, rng)
    storeys = levels if levels and levels < 25 else int(rng.integers(2, 6 if seaside else 5)) if area > 110 else int(rng.integers(1, 4))
    if storeys > 3:
        return Building(row.shape, "flats", storeys * 3.0 + 0.8, year, place.NOW, seed=seed)
    return roofed(Building(row.shape, "plastered", storeys * 3.0 + 0.6, year, place.NOW, seed=seed), PITCH)
