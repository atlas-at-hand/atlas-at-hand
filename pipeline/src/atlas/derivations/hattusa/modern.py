"""Today's buildings of Boğazkale and the villages around it, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined (baghdad/modern.py). None has a year. In the old village of
Boğazköy hand-drawn outlines give the year, and elsewhere satellites (city/built.py). The village houses of before the
1960s were of mud brick on stone footings under flat roofs of earth; those since are of brick and concrete under hipped
roofs of red tiles, one or two storeys high.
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
from atlas.importers.osm import Feature

SOURCE_ID = "overture-hattusa-2026"
# Village houses of earth until about this year, then of brick and concrete under tiles.
EARTH = 1965
# The pitch of a tiled roof.
PITCH = 0.42


def outlines(data_dir: Path, features: list[Feature], taken: set[str], site: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the walls of the excavations that the programs took for houses."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    return [r for r in rows if not (site.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1906) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=60)
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        year = started(row.tags, own) or later.year(row.middle) or drawn
        # Most old houses of the village made way for new ones of brick.
        if year < EARTH and own.random() < 0.55:
            year = max(drawn, int(own.integers(EARTH, 2015)))
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    levels = number(row.tags.get("building:levels"))
    seed = int(rng.integers(1, 32000))
    if use in CHURCHES:
        return Building(row.shape, "mosque", min(6 + area**0.5 * 0.3, 12), year, place.NOW, seed=seed)
    if use in HALLS or area > 600:
        # Barns, stables and the halls of the school and the museum.
        return roofed(Building(row.shape, "farm", rng.uniform(4.5, 7), year, place.NOW, seed=seed, paved=False), 0.3)
    if area < 35:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=False)
    if year < EARTH:
        return Building(row.shape, "mudbrick", rng.uniform(3.2, 4.6), year, place.NOW, seed=seed)
    storeys = levels if levels and levels < 6 else (1 if rng.random() < 0.45 else 2)
    return roofed(Building(row.shape, "plastered", storeys * 3.0 + 0.6, year, place.NOW, seed=seed), PITCH)
