"""Today's buildings of Archaia Olympia and the villages of its valley, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures, with the pieces of
one house joined (baghdad/modern.py). None has a year. In the middle of the village a share of them is from before 1940, hand-drawn outlines say how
far it had grown by some years, and satellites give the rest (city/built.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.derivations.mycenae.modern import sites
from atlas.importers.osm import Feature

SOURCE_ID = "overture-olympia-2026"
PITCH = 0.38
# Outside the village outlines lose the corners that do not show, and sheds are left out: tolerance and smallest area.
PLAIN, SHED = 1.2, 45


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    shut, village = sites(geography), prep(place.area(geography["later"][-1]["areas"][0]))
    out = []
    for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID):
        if shut.contains(r.middle):
            continue
        if village.contains(r.middle) or r.tags["building"] in CHURCHES:
            out.append(r)
        elif (shape := clean(r.shape, PLAIN)) is not None and shape.area >= SHED:
            out.append(today.Outline(r.name, r.tags, shape, r.middle))
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1875) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=15)
    core, = geography["cores"]
    old, village = prep(place.area(core["area"])), prep(place.area(geography["later"][-1]["areas"][0]))
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own, reached = dice(row.name), later.year(row.middle)
        if old.contains(row.middle) and own.random() < core["share"]:
            year = int(own.integers(core["from"], core["to"]))
        elif reached is not None:
            year = max(int(own.triangular(1950, 1975, 2005)), reached)
        else:
            year = drawn
        out.append(looks(row, started(row.tags, own) or year, village.contains(row.middle), own))
    return out


def looks(row: today.Outline, year: int, inside: bool, rng: np.random.Generator) -> Building:
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    levels = number(row.tags.get("building:levels")) or 0
    if use in CHURCHES:
        return roofed(Building(row.shape, "church", min(4 + area**0.5 * 0.3, 12), year, place.NOW, seed=seed), PITCH)
    if use in SMALL or area < 34:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=False)
    if use in HALLS or (area > 700 and not inside):
        # Greenhouses, stores and farm halls.
        return roofed(Building(row.shape, "farm", rng.uniform(4.2, 6.5), year, place.NOW, seed=seed, paved=False), 0.2)
    if year < 1940:
        return roofed(Building(row.shape, "neoclassical" if inside else "medieval", float(rng.choice([4.2, 7.4])), year, place.NOW, seed=seed), PITCH)
    storeys = levels if 0 < levels <= 8 else int(rng.integers(2, 4)) if inside else int(rng.integers(1, 3))
    own = Building(row.shape, "plastered" if rng.random() < 0.6 else "villa", storeys * 3.1 + 0.6, year, place.NOW, seed=seed, paved=inside)
    return roofed(own, PITCH) if storeys < 4 and rng.random() < 0.85 else own
