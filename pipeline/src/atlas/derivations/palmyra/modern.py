"""Today's houses of Tadmur, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py), because OpenStreetMap has fewer than 500 of
them. The first new town and its size in 1939 are drawn by hand after a French map of that year
(`later` in content/palmyra/geography.yaml). Beyond it a house takes its year from the growth of the built-up ground, which
satellites have seen since 1975, and its height from the mean of its hectare.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-palmyra-2026"

# This share of the houses of the first new town still stands. The others were built anew, most often about the middle year.
KEPT, REBUILT = 0.3, (1950, 1985, 2012)
ANCIENT = ("yes", "ruins", "temple", "tomb")


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines. Inside the ruins only houses that somebody has given a use stay, because the maps there have
    ancient walls as buildings too."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site: BaseGeometry = shapely.union_all([place.area(points) for points in geography["site"]])
    shapely.prepare(site)
    return [r for r in rows if not (site.contains(r.middle) and (r.tags["building"] in ANCIENT or "historic" in r.tags))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1932) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = Growth(geography["later"], np.random.default_rng(seed), before=3)
    out = []
    for row, year, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        early = first.year(row.middle)
        if known := started(row.tags, own):
            year = known
        elif early:
            year = early if own.random() < KEPT else int(own.triangular(*REBUILT))
        else:
            # Outside the town of 1939 there was next to nothing before the 1950s.
            year = max(year, 1946 + int(own.integers(0, 20)))
        kind, height = looks(row, year, usual, own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    # Roofs lie on whole floors, and hardly any house of the town has more than four.
    height = float(np.clip(round((usual or 4.0) * rng.uniform(0.8, 1.4) / 3.2), 1, 4)) * 3.2 + 0.6
    if area < 90:
        height = min(height, 7.0)
    if (levels := number(row.tags.get("building:levels"))) and levels < 20:
        height = levels * 3.2 + 0.6
    if use in HALLS or (area > 900 and height < 8):
        return "hall", float(np.clip(height, 4.5, 9))
    if year < 1950:
        return "mudbrick", min(height, 3.8)
    if year < 1970 and rng.random() < 0.4:
        return "mudbrick", min(height, 4.0)
    # Concrete frames filled with blocks, with plaster or bare, or faced with stone.
    return ("dusty" if rng.random() < 0.7 else "flats"), height
