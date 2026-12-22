"""Today's buildings of Cologne, with the years they were built.

Outlines, floors and heights come from OpenStreetMap, which gives few years in Cologne. A building takes one by rule from
its part of the city. The bombs of 1942 to 1945 left little of the Old Town, so few of its houses are older than the
war; in the New Town around it and in the suburbs a larger share still stands. Further out the growth of the built-up
ground that satellites saw since 1975 dates a house where that is later, and else its floors and use do. In the quarter
around Great Saint Martin the houses were built again after the war with narrow fronts and gables, so each stands twice,
before and after it, with its ruin between (geography.yaml, `rebuilt`). The rules are estimates and can be wrong by decades
for a single house.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.cologne.fabric import Reached
from atlas.derivations.warsaw.war import Event, War
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres inside the inner city and beyond it. Far out the smallest
# houses are left out too, which keeps the city's files small.
SMALLEST = (30, 100)
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 50
# The platforms of the main station over the street, which the map has as a house of four floors.
PLATFORMS = "w191250682"
# Square metres of the largest house around Great Saint Martin that is thought to stand on an old plot.
LARGEST = 400
# The year the bombs ended the houses of the rebuilt part.
RAZED = 1942


@dataclass
class Rebuilt:
    name: str
    since: tuple[int, int]
    rebuilt: tuple[int, int]
    area: object


@dataclass
class Zone:
    """A part of the city with the share of its houses of today that are older than the war."""

    name: str
    survived: float
    since: tuple[int, int]
    area: object


def rebuilt_parts(geography: dict) -> list[Rebuilt]:
    return [Rebuilt(e["name"], tuple(e["since"]), tuple(e["rebuilt"]), prep(place.area(e["area"]))) for e in geography["rebuilt"]]


def zones(geography: dict) -> list[Zone]:
    return [Zone(e["name"], e["survived"], tuple(e["since"]), prep(place.area(e["area"]))) for e in geography["zones"]]


def outlines(features: list[Feature], taken: set[str], inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'."""
    near = prep(inner)
    out = []
    for o in today.outlines(features, {*taken, PLATFORMS}):
        if o.tags["building"] in SMALL or o.tags["building"] in ("garages", "garage", "construction", "wall", "ruins", "carport"):
            continue
        if o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1]:
            out.append(o)
    return out


def _postwar(levels: float | None, rng: np.random.Generator) -> int:
    """A year after 1945 for a house of the inner city, by its floors."""
    if levels is not None and levels >= 9:
        return int(rng.integers(1962, 1985)) if rng.random() < 0.65 else int(rng.integers(1990, 2024))
    throw = rng.random()
    return int(rng.integers(1948, 1962)) if throw < 0.6 else int(rng.integers(1962, 1990)) if throw < 0.85 else int(rng.integers(1990, 2024))


def _by_floors(levels: float | None, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of so many floors, outside the old city."""
    if use in HOUSES or (levels is not None and levels <= 2 and use in ("yes", "residential")):
        throw = rng.random()
        return int(rng.integers(1900, 1940)) if throw < 0.3 else int(rng.integers(1949, 1990)) if throw < 0.8 else int(rng.integers(1990, 2022))
    if levels is None:
        levels = 4 if use in ("apartments", "residential") else 3
    if levels <= 5:
        return int(rng.triangular(1905, 1960, 2015))
    if levels <= 8:
        return int(rng.triangular(1950, 1970, 2018))
    return int(rng.triangular(1963, 1973, 1992)) if rng.random() < 0.85 else int(rng.integers(1995, 2024))


def buildings(rows: list[Outline], data_dir: Path, parts_of_city: list[Zone], parts: list[Rebuilt], reached: Reached,
              war: War) -> tuple[list[Building], list[tuple[Building, Event]]]:
    """Today's buildings, those of the rebuilt part twice, and the ones that the war ended."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    out: list[Building] = []
    ended: list[tuple[Building, Event]] = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        levels = number(row.tags.get("building:levels"))
        part = next((p for p in parts if p.area.contains(row.middle)), None)
        if part is not None:
            out += _twice(row, part, levels, usual, war, own, ended)
            continue
        zone = next((z for z in parts_of_city if z.area.contains(row.middle)), None)
        year = started(row.tags, own)
        if year is None:
            year = _year(row, zone, drawn, levels, reached, own)
        kind, height, roof = looks(row, year, usual, levels, zone, own)
        out.append(_roof(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))), roof, row))
    return out, ended


def _year(row: Outline, zone: Zone | None, drawn: int, levels: float | None, reached: Reached, own: np.random.Generator) -> int:
    """The year of a house without one in the map: by its zone, by the satellites or by its floors, and no older than the city there."""
    if zone is not None and own.random() < zone.survived and (levels is None or 3 <= levels <= 6):
        year = int(own.integers(*zone.since))
    elif zone is not None:
        year = max(_postwar(levels, own), drawn if drawn > SEEN else 0)
    elif drawn > SEEN:
        year = drawn
    else:
        year = _by_floors(levels, row.tags["building"], own)
    since = reached.year(row.middle)
    return since + int(own.integers(0, 20)) if since is not None and since > year else year


def _twice(row: Outline, part: Rebuilt, levels: float | None, usual: float, war: War, rng: np.random.Generator,
           ended: list[tuple[Building, Event]]) -> list[Building]:
    """A house around Great Saint Martin before the war and after it."""
    first, again = int(rng.integers(*part.since)), int(rng.integers(*part.rebuilt))
    height, seed = _height(row, usual, levels, "Old Town", first, rng), int(rng.integers(1, 32000))
    height = float(np.clip(height, 9, 16))
    kind = "flemish" if rng.random() < 0.6 else "plastered"
    after = _roof(Building(row.shape, "plastered", height, again, place.NOW, seed=seed), 1.0, row)
    if row.shape.area > LARGEST:
        # A block of today, where rows of narrow houses stood (fabric.py).
        return [after]
    before = _roof(Building(row.shape, kind, height, first, RAZED, seed=seed), 1.0, row)
    event = next((e for e in war.at(row.middle) if e.year == RAZED), None)
    if event is not None:
        ended.append((before, event))
    return [before, after]


def _roof(building: Building, pitch: float, row: Outline) -> Building:
    if pitch and row.shape.area < 4000:
        building = roofed(building, pitch)
        building.height = max(building.height - building.rise * 0.8, 2.6)
    return building


def _height(row: Outline, usual: float, levels: float | None, zone: str | None, year: int, rng: np.random.Generator) -> float:
    """Tagged heights and floors win over the mean of the hectare."""
    tagged = number(row.tags.get("height"))
    if tagged and 2 < tagged < 300 and not number(row.tags.get("min_height")):
        return tagged
    if levels and levels < 90:
        return levels * 3.2 + 1.5
    guess = rng.uniform(13, 20) if zone in ("Old Town", "New Town") and row.shape.area > 60 else (usual or 8) * rng.uniform(0.8, 1.25)
    return float(np.clip(guess, 3.5, 50))


def looks(row: Outline, year: int, usual: float, levels: float | None, zone: Zone | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, or 0 for a flat one."""
    use, area = row.tags["building"], row.shape.area
    height = _height(row, usual, levels, zone.name if zone else None, year, rng)
    home = use in HOUSES or (area < 160 and zone is None)
    if use in CHURCHES:
        return "church", min(height, 8 + area**0.5 * 0.35), 1.0
    if use in HALLS or (area > 3000 and use in ("yes", "industrial", "university", "school", "hospital", "office")):
        return "hall", height if levels else min(height, rng.uniform(7, 14)), 0.0
    if home:
        return ("villa" if year < 1945 or rng.random() < 0.4 else "semi"), min(height, 10), 0.75 if rng.random() < 0.85 else 0.0
    if height > TOWER and year > 1990:
        return "glass", height, 0.0
    if year < 1865:
        return "biedermeier", height, 0.5
    if year < 1919:
        return "gruenderzeit", height, 0.4
    if year < 1945:
        return "gemeindebau", height, 0.4 if rng.random() < 0.7 else 0.0
    if year < 1992:
        # Plain plastered or tiled fronts under pitched roofs in the first years, and flat ones later.
        return ("panel" if height > 26 else "flats"), height, 0.45 if height < 22 and rng.random() < (0.7 if year < 1962 else 0.3) else 0.0
    return ("glass" if height > 28 and rng.random() < 0.5 else "flats"), height, 0.0
