"""Today's buildings of Bergama and the villages around it, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures, with the
pieces of one house joined (baghdad/modern.py). None has a year. Hand-drawn outlines say how far the town had grown by some years, and
satellites give the rest (city/built.py).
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

SOURCE_ID = "overture-pergamon-2026"
PITCH = 0.4
# The town with blocks of flats lies inside this many metres around a place (x, y), and the old town of low houses inside the smaller ring.
TOWN, OLD = (500.0, -900.0, 2300.0), (130.0, -420.0, 620.0)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], sites: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the ruins, which are landmarks, and the walls of the digs that the programs took for houses."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    ancient = lambda tags: "historic" in tags or tags["building"] in ("temple", "mosque") or set(tags) <= {"building"}  # noqa: E731
    return [r for r in rows if not (sites.contains(r.middle) and ancient(r.tags))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1878) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        out.append(looks(row, started(row.tags, own) or later.year(row.middle) or drawn, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    levels = number(row.tags.get("building:levels"))
    seed, at = int(rng.integers(1, 32000)), row.middle
    inside = lambda ring: np.hypot(at.x - ring[0], at.y - ring[1]) < ring[2]  # noqa: E731
    if use in CHURCHES or use in HALLS or area < 35 or area > 900 and not levels or not inside(TOWN):
        return troy.looks(row, year, rng)
    if inside(OLD) and not levels:
        # Houses of the 19th century and small ones of the 20th.
        return roofed(Building(row.shape, "whitewashed" if rng.random() < 0.6 else "plastered", rng.uniform(4, 7.4), year, place.NOW, seed=seed), PITCH)
    storeys = levels if levels and levels < 25 else int(rng.integers(3, 6)) if area > 130 and year > 1975 else int(rng.integers(1, 4))
    if storeys > 3:
        return Building(row.shape, "flats", storeys * 3.0 + 0.8, year, place.NOW, seed=seed)
    return roofed(Building(row.shape, "plastered", storeys * 3.0 + 0.6, year, place.NOW, seed=seed), PITCH)
