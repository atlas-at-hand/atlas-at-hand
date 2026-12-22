"""Today's buildings between the two gulfs, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures, with
the pieces of one house joined (baghdad/modern.py). Hardly any has a year. Hand-drawn outlines give it where New Corinth and
Loutraki were built anew after the earthquake of 1928, and elsewhere satellites (city/built.py). Few have a number of floors,
so most heights are estimates: tall in the middle of the two towns, low in the villages.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-corinth-2026"
# Village houses of rubble and mud brick until about this year, then of brick and concrete.
EARTH = 1955
# The first year of a house in the two towns that the earthquake of April 1928 levelled.
ANEW = 1929
PITCH = 0.4
# Most houses are small and stand alone, so little is left out, near the middle and far from it.
SMALLEST = (25, 30)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the walls of excavations that the programs took for houses."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID, SMALLEST)
    shapely.prepare(ruins)
    return [r for r in rows if not (ruins.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1928) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=6)
    first = place.year(geography["later"][0]["year"])
    middles = [place.area(points) for points in geography["later"][0]["areas"]]
    core, town = shapely.union_all(middles), shapely.union_all([place.area(points) for entry in geography["later"] for points in entry["areas"]])
    for shape in (core, town):
        shapely.prepare(shape)
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        year = started(row.tags, own)
        if year is None:
            grown = later.year(row.middle)
            # Blocks of flats have taken the place of most of the low houses built after 1928.
            year = drawn if grown is None or (own.random() < 0.72 and drawn > first) else max(grown, ANEW)
        out.append(looks(row, year, own, 2 if core.contains(row.middle) else 1 if town.contains(row.middle) else 0))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator, crowded: int) -> Building:
    """`crowded` is 2 in the middle of a town, 1 in the rest of it and 0 outside."""
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    floors = number(row.tags.get("building:levels"))
    floors = floors if floors and floors < 12 else None
    if use in CHURCHES:
        return Building(row.shape, "church", min(6 + area**0.5 * 0.3, 13), year, place.NOW, seed=seed)
    if use in HALLS or area > (900 if crowded else 520):
        return roofed(Building(row.shape, "hall", floors * 3.6 if floors else rng.uniform(5, 8), year, place.NOW, seed=seed, paved=crowded > 0), 0.2)
    if area < 35:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=crowded > 0)
    if year < EARTH and not floors:
        return roofed(Building(row.shape, "whitewashed", rng.uniform(3.4, 6.4), year, place.NOW, seed=seed), PITCH)
    if crowded:
        chance = (0.12, 0.18, 0.2, 0.22, 0.18, 0.1) if crowded == 2 else (0.2, 0.36, 0.26, 0.13, 0.05, 0)
        floors = floors or int(rng.choice(6, p=chance)) + 1
        return Building(row.shape, "polykatoikia" if floors > 2 else "plastered", floors * 3.1 + 0.6, year, place.NOW, seed=seed)
    floors = floors or (1 if rng.random() < 0.45 else 2)
    return roofed(Building(row.shape, "plastered", floors * 3.0 + 0.6, year, place.NOW, seed=seed), PITCH)
