"""Today's buildings of Warsaw, with the years they were built.

Outlines, floors and heights come from OpenStreetMap, which gives almost no years in Warsaw. A building takes one by rule
from its part of the city. The war of 1944 left the inner city north of Aleje Jerozolimskie mostly in ruins, so few of
its houses are older; south of the avenue about half of the tenements stood, and in Praga most did. Further out the
growth of the built-up ground that satellites saw since 1975 dates a house where that is later, and else its floors and
use do: blocks of ten storeys and more are the estates of 1965 to 1990. In the Old Town, the New Town and along the Royal
Route the houses were built again after 1944 in their old forms, so each stands twice, before and after the war, with
its ruin between (geography.yaml, `rebuilt`). The rules are estimates and can be wrong by decades for a single house.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.warsaw.war import Event, War
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres inside the inner city and beyond it. Far out the smallest
# houses are left out too, which keeps the city's files small.
SMALLEST = (30, 100)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 55
# The year the war ended the houses of the rebuilt parts.
RAZED = 1944
# The share of today's houses without a year that are older than the war, in each zone.
SURVIVED = {"north": 0.1, "south": 0.45, "praga": 0.6}


@dataclass
class Rebuilt:
    name: str
    since: tuple[int, int]
    rebuilt: tuple[int, int]
    area: object


def rebuilt_parts(geography: dict) -> list[Rebuilt]:
    return [Rebuilt(e["name"], tuple(e["since"]), tuple(e["rebuilt"]), prep(place.area(e["area"]))) for e in geography["rebuilt"]]


def outlines(features: list[Feature], taken: set[str], inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    near = prep(inner)
    out = []
    for o in today.outlines(features, taken):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "construction", "wall", "ruins"):
            continue
        if o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1]:
            out.append(o)
    return out


def _in_zone(zones: dict, at: shapely.Point) -> str | None:
    for name in ("north", "south", "praga"):
        if zones[name].contains(at):
            return name
    return None


def _postwar(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year after 1945 for a house of the inner city, by its floors."""
    if levels is None:
        levels = 5
    if levels >= 9:
        return int(rng.integers(1960, 1990)) if rng.random() < 0.65 else int(rng.integers(1995, 2024))
    throw = rng.random()
    return int(rng.integers(1948, 1960)) if throw < 0.45 else int(rng.integers(1960, 1990)) if throw < 0.75 else int(rng.integers(1990, 2024))


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors, outside the old city."""
    if use in HOUSES or (levels is not None and levels <= 2 and use in ("yes", "residential")):
        throw = rng.random()
        # The villas of Żoliborz, Saska Kępa and Mokotów between the wars, and the family houses since.
        return int(rng.integers(1922, 1939)) if throw < 0.3 else int(rng.integers(1950, 1990)) if throw < 0.6 else int(rng.integers(1990, 2022))
    if levels is None:
        levels = 4 if use in ("apartments", "residential") else 3
    if levels <= 3:
        return int(rng.triangular(1925, 1965, 2015))
    if levels <= 5:
        return int(rng.triangular(1925, 1960, 2015))
    if levels <= 8:
        return int(rng.triangular(1950, 1970, 2018))
    if levels <= 16:
        # The estates of concrete panels.
        return int(rng.triangular(1965, 1977, 1992))
    return int(rng.integers(1995, 2024))


def buildings(rows: list[Outline], data_dir: Path, zones: dict, parts: list[Rebuilt], growth: Growth,
              war: War) -> tuple[list[Building], list[tuple[Building, Event]]]:
    """Today's buildings, those of the rebuilt parts twice, and the ones that the war ended."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    out: list[Building] = []
    ended: list[tuple[Building, Event]] = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        tags, use = row.tags, row.tags["building"]
        levels = number(tags.get("building:levels"))
        part = next((p for p in parts if p.area.contains(row.middle)), None)
        if part is not None:
            out += _twice(row, part, levels, usual, war, own, ended)
            continue
        zone = _in_zone(zones, row.middle)
        year = started(tags, own)
        if year is None:
            razed = any(e.rubble for e in war.at(row.middle))
            if zone is not None and not razed and own.random() < SURVIVED[zone] and (levels is None or 3 <= levels <= 7):
                year = int(own.integers(1880, 1939))
            elif zone is not None:
                year = max(_postwar(levels, use, own), drawn if drawn > SEEN else 0)
            elif drawn > SEEN:
                year = drawn
            else:
                year = _by_floors(levels, use, own)
            reached = growth.year(row.middle)
            if reached is not None and reached > year:
                year = reached + int(own.integers(0, 20))
        kind, height, roof = looks(row, year, usual, levels, zone, own)
        out.append(_roof(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))), roof, row))
    return out, ended


def _twice(row: Outline, part: Rebuilt, levels: float | None, usual: float, war: War, rng: np.random.Generator,
           ended: list[tuple[Building, Event]]) -> list[Building]:
    """A house of the Old Town, the New Town or the Royal Route before the war and after it."""
    first = int(rng.integers(*part.since))
    again = int(rng.integers(*part.rebuilt))
    kind, height, roof = looks(row, first, usual, levels, "old", rng)
    seed = int(rng.integers(1, 32000))
    before = _roof(Building(row.shape, kind, height, first, RAZED, seed=seed), roof, row)
    after = _roof(Building(row.shape, kind, height, again, place.NOW, seed=seed), roof, row)
    event = next(e for e in war.at(row.middle) if e.year == RAZED)
    ended.append((before, event))
    return [before, after]


def _roof(building: Building, pitch: float, row: Outline) -> Building:
    if pitch and row.shape.area < 4000:
        building = roofed(building, pitch)
        building.height = max(building.height - building.rise * 0.8, 2.6)
    return building


def looks(row: Outline, year: int, usual: float, levels: float | None, zone: str | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    tags, use, area = row.tags, row.tags["building"], row.shape.area
    tagged = number(tags.get("height"))
    home = use in HOUSES or (area < 160 and zone is None)
    guess = (usual or 8) * rng.uniform(0.8, 1.25)
    if zone in ("north", "south") and not home:
        guess = rng.uniform(17, 23) if year < 1945 else rng.uniform(14, 26)
    height = levels * 3.3 + 1.5 if levels and levels < 90 else float(np.clip(guess, 3.5, 60))
    if tagged and 2 < tagged < 300 and not number(tags.get("min_height")):
        height = tagged
    if zone == "old":
        # The burgher houses and palaces rebuilt in their old forms, under steep roofs of tiles.
        return ("medieval" if year < 1607 else "biedermeier"), max(height, 9.0), 0.85
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35), 1.0
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office")):
        return "hall", min(height, rng.uniform(7, 14)) if not levels else height, 0.0
    if home:
        if year < 1945:
            return "villa", min(height, 10), 0.7
        return ("semi" if rng.random() < 0.5 else "villa"), min(height, 9), 0.6 if rng.random() < 0.7 else 0.0
    if height > TOWER and year > 1990:
        return "glass", height, 0.0
    if year < 1865:
        return "biedermeier", height, 0.5
    if year < 1918:
        return "gruenderzeit", height, 0.35 if rng.random() < 0.7 else 0.0
    if year < 1945:
        return "gemeindebau", height, 0.0 if rng.random() < 0.7 else 0.3
    if year < 1960:
        return ("stalinka" if height > 12 else "flats"), height, 0.3 if rng.random() < 0.3 else 0.0
    if year < 1992:
        return ("panel" if height > 18 else "flats"), height, 0.0
    return ("glass" if height > 30 and rng.random() < 0.5 else "flats"), height, 0.0
