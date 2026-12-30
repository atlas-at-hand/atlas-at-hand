"""Today's buildings of Shanghai, with the years they were built.

Their outlines come from Overture Maps by Beijing's rules (beijing/modern.py): 80,606 from OpenStreetMap, some hundreds of
them with a year, and 290,089 that Shi and others drew from satellite pictures. The others take their year from
their height and their quarter. A low house where the city stood before the war mostly dates from then, since the lanes were
built by 1937, and a tower from after 1985. Elsewhere hand-drawn outlines of the growing city give the year before 1980,
and satellites after it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.prepared import prep

from atlas.derivations.beijing import modern as beijing
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around, outlines as grown
from atlas.derivations.city.today import dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-shanghai-2026"
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Farther out they are mostly sheds and the low houses of villages, seen only from high up.
FAR = ((3500, 60), (5000, 100), (7000, 180), (9500, 300))
# The last outline before the war with Japan. What is low and lies inside it is mostly older than the war.
WAR = 1938
# The share of the low houses inside that outline that is older than the war.
OLD = 0.72
# Low, middling and high, in metres.
LOW, MIDDLE, TOWER = 12.0, 19.5, 45.0
PATCHED = (1950, 1984, 2008)
BLOCKS = (1952, 1984, 2006)
# Six floors were the most without a lift, so few houses were higher before the late 1970s.
HIGHER = (1976, 1993, 2014)
TOWERS = (1984, 1999, 2019)


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return beijing.outlines(data_dir, features, taken, SOURCE_ID, FAR)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    zones = [(year, prep(shape)) for year, shape in grown(geography["later"])]
    halls = [(prep(place.area(h["area"])), place.year(h["year"]), h["style"]) for h in geography["halls"]]
    town = prep(place.area(geography["later"][0]["areas"][0]))
    pudong = [(place.year(t["from"]), prep(place.area(t["area"]))) for t in geography["towers"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        seed = int(own.integers(1, 32000))
        if hall := next(((year, style) for area, year, style in halls if area.contains(row.middle)), None):
            if row.shape.area < 45:
                continue
            year, style = hall
            floors = number(row.tags.get("building:levels")) or 1
            high = floors * 3.5 + own.uniform(2.5, 4.5) if style == "siheyuan" else own.uniform(7, 10)
            out.append(roofed(Building(row.shape, style, float(np.clip(high, 4, 19)), started(row.tags, own) or year, place.NOW, seed=seed), 0.5))
            continue
        kind, height = beijing.looks(row, usual, own)
        before = next(((zones[i - 1][0] if i else year - 60, year) for i, (year, shape) in enumerate(zones) if shape.contains(row.middle)), None)
        known = started(row.tags, own)
        year = known or _year(row, before, height, drawn, own)
        if not known and (height > MIDDLE or row.shape.area > 2500) and (first := next((year for year, area in pudong if area.contains(row.middle)), None)):
            year = max(year, first + int(own.integers(0, 14)))
        out.append(_dressed(row, year, kind, height, town.contains(row.middle), before is not None and before[1] <= WAR, seed, own))
    return out


def _year(row: today.Outline, zone: tuple[int, int] | None, height: float, drawn: int, rng: np.random.Generator) -> int:
    """The year of a building without one. `zone` holds the years between which the city reached its ground."""
    if height > MIDDLE and (zone is None or zone[1] > WAR):
        return max(drawn, int(rng.triangular(*(TOWERS if height > TOWER else HIGHER))))
    if zone is None:
        return drawn
    if height > TOWER:
        return int(rng.triangular(*TOWERS))
    if zone[1] <= WAR:
        if height <= LOW and row.shape.area < 1500:
            return int(rng.integers(max(zone[0], 1868), WAR)) if rng.random() < OLD else int(rng.triangular(*PATCHED))
        if height <= 30 and rng.random() < 0.1:
            return int(rng.integers(1912, WAR))
        return int(rng.triangular(*(BLOCKS if height <= MIDDLE else HIGHER)))
    if height <= MIDDLE and rng.random() < 0.55:
        return int(rng.integers(*zone))
    return max(drawn, zone[0])


def _dressed(row: today.Outline, year: int, kind: str, height: float, in_town: bool, central: bool, seed: int, rng: np.random.Generator) -> Building:
    """The building in the look of its age."""
    if year < 1950 and kind != "church":
        box = box_around(row.shape)
        long, wide = sorted((np.hypot(*(box[1] - box[0])), np.hypot(*(box[2] - box[1]))), reverse=True)
        if height > MIDDLE or (height > LOW and row.shape.area > 500):
            kind = "portland" if rng.random() < 0.6 else "council"
        elif row.shape.area > 1500:
            kind = "redbrick"
        elif in_town:
            kind = "siheyuan" if rng.random() < 0.55 else "shikumen"
        elif central and row.middle.x < -2300 and long < wide * 1.6 and row.shape.area < 420:
            kind = "villa"
        else:
            kind = "shikumen"
        if kind in ("siheyuan", "shikumen"):
            height = float(np.clip(height, 6.2 if kind == "shikumen" else 3.8, 12))
        return roofed(Building(row.shape, kind, height, year, place.NOW, seed=seed), 0.5) if kind != "portland" else Building(row.shape, kind, height, year, place.NOW, seed=seed)
    if year < 1978 and kind in ("slab", "glass", "flats", "dusty"):
        # Blocks of these years were of red brick, or plastered in grey and yellow.
        throw = rng.random()
        kind = "council" if throw < 0.35 else "dusty" if throw < 0.75 else "flats"
    elif kind == "council" and year > 1988:
        kind = "flats"
    elif kind == "dusty" and year > 1990:
        kind = "flats"
    building = Building(row.shape, kind, height, year, place.NOW, seed=seed)
    return roofed(building, 0.45) if kind in ("siheyuan", "villa") or (kind == "council" and height <= MIDDLE and row.shape.area < 900 and rng.random() < 0.5) else building
