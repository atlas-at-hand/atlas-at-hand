"""Today's buildings around Mohenjo-daro, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs drew
from satellite pictures, with the pieces of one house joined (baghdad/modern.py). None has a year. Satellites saw the
ground being built on since 1975 (city/built.py), and what they saw then may be older. Villages of Sindh were built of mud
brick until our time. Baked brick and concrete came to the towns first, and after the floods of 2010 and 2022 to many
villages.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-mohenjo-daro-2026"
# The years of the floods after which many houses of mud were built again.
FLOODS = (2010, 2022)
# The share of today's houses of mud, in the towns and in the villages.
MUD = {"town": 0.12, "village": 0.5}


def outlines(data_dir: Path, features: list[Feature], taken: set[str], site: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the walls of the excavations that the programs took for houses."""
    shapely.prepare(site)
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    return [r for r in rows if not (site.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1922) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=40)
    towns = prep(shapely.union_all([place.area(points) for entry in geography["later"] for points in entry["areas"]]))
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own, town = dice(row.name), towns.contains(row.middle)
        year = started(row.tags, own) or later.year(row.middle) or drawn
        # Few houses of today are older than 1960: mud does not last, and brick took its place.
        if year < 1960 and own.random() < 0.85:
            year = max(drawn, int(own.integers(1960, 2016)))
        out.append(looks(row, year, town=town, rng=own))
    return out


def looks(row: today.Outline, year: int, *, town: bool, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    seed = int(rng.integers(1, 32000))
    if use in CHURCHES:
        return Building(row.shape, "whitewashed", min(5 + area**0.5 * 0.2, 11), year, place.NOW, seed=seed)
    if use in HALLS or area > 900:
        # Rice mills, stores, schools and the hangar.
        return Building(row.shape, "farm", rng.uniform(5, 8), year, place.NOW, seed=seed)
    if rng.random() < MUD["town" if town else "village"]:
        if rng.random() < 0.35:
            # Built again after the floods.
            year = max(year, int(rng.choice(FLOODS)) + int(rng.integers(0, 3)))
        return Building(row.shape, "mudbrick", rng.uniform(2.6, 3.8), min(year, 2025), place.NOW, seed=seed, paved=town)
    storeys = levels if levels and levels < 9 else 2 if rng.random() < (0.35 if town else 0.06) else 1
    height = tagged if tagged and 2 < tagged < 40 else storeys * 3.2 + 0.6
    return Building(row.shape, "redbrick" if rng.random() < 0.7 else "dusty", height, year, place.NOW, seed=seed, paved=town)
