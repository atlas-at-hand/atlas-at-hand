"""Today's buildings around Hampi, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures, with the pieces of one house joined (baghdad/modern.py). None has a year, and the satellite record of built-up ground
that dates the houses of other cities was not to be had when this one was made. So the hand-drawn outlines of the towns
give the year, and every house outside them has one drawn by chance: later the further it stands from its neighbours,
since the oldest houses of a village stand close together. All of these years are estimates.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-vijayanagara-2026"
# Most old houses of a village made way for new ones of concrete between these years.
REBUILT = (1965, 2022)
# Houses before about this year had walls of earth or stone and flat roofs of earth.
CONCRETE = 1970
# A village's houses stand this close, in metres, and this many of them within it make its core.
NEAR, CROWD = 90.0, 28


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the ruins that the programs or the mappers drew as houses."""
    old = {f.id for f in features if "historic" in f.tags or "ruins" in f.tags or f.tags.get("building") == "ruins"}
    rows = baghdad.outlines(data_dir, features, taken | old, SOURCE_ID)
    shapely.prepare(ruins)
    return [r for r in rows if not (ruins.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], geography: dict, seed: int = 1953) -> list[Building]:
    places = np.array([[r.middle.x, r.middle.y] for r in rows])
    crowd = np.array([len(near) - 1 for near in cKDTree(places).query_ball_point(places, NEAR)])
    later = Growth(geography["later"], np.random.default_rng(seed), before=60)
    out = []
    for row, close in zip(rows, crowd.tolist(), strict=True):
        own = dice(row.name)
        year = started(row.tags, own) or later.year(row.middle, own)
        if year is None:
            # Alone in the fields the houses are new. In the core of a village some are older.
            first = 1945 if close >= CROWD else 1970 if close >= CROWD / 3 else 1988
            year = int(own.triangular(first, 2008, 2024))
        if year < CONCRETE and own.random() < 0.7:
            year = int(own.integers(*REBUILT))
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    levels = number(row.tags.get("building:levels"))
    seed = int(rng.integers(1, 32000))
    if use in CHURCHES:
        return Building(row.shape, "whitewashed", min(5 + area**0.5 * 0.2, 10), year, place.NOW, seed=seed)
    if use in HALLS or area > 900:
        return roofed(Building(row.shape, "hall", rng.uniform(5, 8), max(year, 1955), place.NOW, seed=seed), 0.2)
    if area < 45:
        return Building(row.shape, "mudbrick" if rng.random() < 0.5 else "dusty", rng.uniform(2.6, 3.2), year, place.NOW, seed=seed, paved=False)
    if year < CONCRETE:
        return Building(row.shape, "mudbrick", rng.uniform(3.2, 4.6), year, place.NOW, seed=seed)
    storeys = levels if levels and levels < 9 else rng.choice([1, 2, 3], p=[0.6, 0.31, 0.09] if area < 260 else [0.35, 0.4, 0.25])
    return Building(row.shape, "painted" if rng.random() < 0.55 else "dusty", storeys * 3.1 + 0.7, year, place.NOW, seed=seed)
