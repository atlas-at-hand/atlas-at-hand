"""Today's buildings of Timbuktu, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined (baghdad/modern.py). Hardly any has a year or a height. In the
old town, of the houses that stand, a few are older than the French conquest of 1894 and the rest were built again in
banco since then, as houses of mud are. Elsewhere hand-drawn outlines of the growing town give the year before 1975, and
satellites after it (city/built.py). Heights come from tagged floors, or the mean of the houses in each hectare, seen from
space. Most houses are still of banco; schools, offices and the houses of the 2000s are of cement blocks.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.derivations.mexico_city.modern import front
from atlas.importers.osm import Feature

SOURCE_ID = "overture-timbuktu-2026"
# Of today's houses in the old town, this share is older than 1894; the rest were built again after the given years.
OLDER, LATER = 0.12, (1894, 1975, 2020)
# Smaller outlines are sheds, kitchens and latrines in the yards.
SMALLEST = 16
# Until this year houses were of banco; after it more and more of cement blocks.
CEMENT = 1975


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return [row for row in baghdad.outlines(data_dir, features, taken, SOURCE_ID)
            if row.shape.area >= SMALLEST and not (row.tags.get("building") in SMALL and row.shape.area < 40)]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1960) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = front(geography["later"], x, y, np.random.default_rng(seed))
    out = []
    for row, drawn, usual, reached in zip(rows, seen.tolist(), mean.tolist(), grown.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.integers(1800, 1893)) if own.random() < OLDER else int(own.triangular(*LATER))
        else:
            year = drawn if np.isnan(reached) else int(reached)
        year = min(year, place.NOW)
        kind, height = looks(row, year, usual, rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # Nearly all houses have one storey or two; the mean of the hectare counts walls of yards and huts as well.
    storeys = 2 if rng.random() < float(np.clip(((usual or 3.5) - 3.0) / 4.0, 0.05, 0.6)) else 1
    height = storeys * 3.1 + rng.uniform(0.3, 0.9)
    if levels and levels < 10:
        height = levels * 3.1 + 0.6
    if tagged and 2 < tagged < 60:
        height = tagged
    if use in CHURCHES or year < LATER[0]:
        # Mosques, and every house from before the French, are of banco.
        return "mudbrick", height
    if use in HALLS or (area > 1500 and use in ("yes", "school", "hospital", "college", "public", "government")):
        return "hall", min(height, rng.uniform(5, 9))
    if area < 30 and use not in ("house", "residential"):
        # Kitchens, stores and latrines in the yards, of banco under a flat roof.
        return "mudbrick", min(height, 2.8)
    if year < CEMENT or rng.random() < 0.55:
        # Banco under mud plaster.
        return "mudbrick", height
    # Cement blocks under render, bare or painted.
    return ("dusty" if rng.random() < 0.75 else "painted"), height
