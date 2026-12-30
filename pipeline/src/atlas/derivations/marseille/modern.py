"""Today's buildings of Marseille, with the years they were built.

Outlines, heights and floors come from IGN's BD TOPO, and so do the years of more than half of them. Those years come from the
tax office's files, where owners stated them, and most before 1914 are rounded, as to 1850, 1900 or 1930. A rounded year
is spread over the years it may stand for: in the old quarters over the span of their houses (geography.yaml, `zones`), and
elsewhere over some decades around it. Where the ground was cleared, as by the Vieux-Port in 1943, no house is older
than that. A house without a year takes one from its quarter's span, from the growth of the
built-up ground that satellites saw since 1975, or from its floors. These rules can be wrong by decades for a single house.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.city import built, place, shores
from atlas.derivations.city.buildings import Building, clean, mansard, roofed
from atlas.derivations.city.today import dice
from atlas.derivations.marseille.fabric import Reached
from atlas.derivations.marseille.waters import dry_since
from atlas.fetch import raw_path
from atlas.importers import bd_topo_marseille
from atlas.importers.bd_topo_marseille import Record

# Sheds, garages and kiosks are left out: square metres inside the old city and beyond it, which keeps the files small.
SMALLEST = (30, 105)
LOWEST = 2.6
# Glasshouses, and buildings beside a house such as garages.
LEAVE = {"Serre", "Annexe"}
HALLS = {"Industriel, agricole ou commercial", "Silo", "Tribune", "Moulin à vent"}
CHURCHES = {"Eglise", "Chapelle"}
# Owners rounded the years of old houses: the year they gave, and the years it may stand for.
ROUNDED = {1600: (1560, 1660), 1650: (1610, 1690), 1700: (1640, 1760), 1750: (1700, 1790), 1800: (1755, 1835), 1850: (1822, 1878), 1870: (1862, 1882), 1880: (1872, 1892),
           1890: (1882, 1902), 1900: (1878, 1914), 1910: (1903, 1914), 1920: (1912, 1930), 1930: (1923, 1939)}
# An old quarter's house gave such a year when nobody knew a better one.
VAGUE = 1850
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
TOWER = 50
# Metres beside a street that was cut through the old city where its new fronts stand.
FRONT = 9


@dataclass
class Zone:
    """An old part of the city and the years in which most of its houses were built."""

    name: str
    since: tuple[int, int]
    area: object
    # Everything here was pulled down in this year, so no house of today is older.
    never_before: int | None = None


@dataclass(frozen=True)
class Outline:
    record: Record
    shape: shapely.Polygon
    middle: shapely.Point


def zones(geography: dict) -> list[Zone]:
    return [Zone(e["name"], tuple(e["since"]), prep(place.area(e["area"])), e.get("never_before")) for e in geography["zones"]]


def records(data_dir: Path) -> list[Record]:
    """Every building once. IGN's service may repeat one on the next page."""
    lock, found = city.lock(bd_topo_marseille.SOURCE_ID), {}
    for page in range(bd_topo_marseille.PAGES):
        for record in bd_topo_marseille.read(raw_path(data_dir, lock.get(f"batiment-{page:02}.json").sha256)):
            found.setdefault(record.id, record)
    return list(found.values())


def outlines(found: list[Record], inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings on the city's plane but sheds, garages and what is too small to see."""
    near, out = prep(inner), []
    for record in found:
        if record.nature in LEAVE or record.use in LEAVE or (record.height is not None and record.height < LOWEST):
            continue
        for shape in place.polygons(place.plane(record.shape)):
            middle = shape.centroid
            if max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985 or shape.area < SMALLEST[0 if near.contains(middle) else 1]:
                continue
            outline = clean(shape, 0.5)
            if outline is not None:
                out.append(Outline(record, outline, middle))
    return out


def buildings(rows: list[Outline], data_dir: Path, parts: list[Zone], reached: Reached,
              cut: list[tuple[int, float, shapely.Geometry]], ages: shores.Waters) -> list[Building]:
    """Today's buildings with their years and looks. `cut` are the streets that were opened through old houses, and `ages`
    says from when on the ground was land."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.record.id).random() for r in rows]))
    fronts = [(year, prep(line.buffer(width / 2 + FRONT))) for year, width, line in cut]
    out: list[Building] = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.record.id)
        zone = next((z for z in parts if z.area.contains(row.middle)), None)
        start = year(row, zone, drawn, reached, own)
        for opened, strip in fronts:
            # A house on a street that was cut later is as young as the street.
            if start < opened and strip.intersects(row.shape):
                start = opened + int(own.integers(0, 6))
        if zone is not None and zone.never_before and start < zone.never_before:
            start = int(own.integers(zone.since[0], zone.since[1] + 1))
        if (won := dry_since(ages, row.middle)) is not None and start <= won:
            start = won + int(own.integers(2, 20))
        out.append(looks(row, start, zone, own))
    return out


def year(row: Outline, zone: Zone | None, drawn: int, reached: Reached, rng: np.random.Generator) -> int:
    """The year of a building: the stated one, or one by its quarter, by the satellites or by its floors."""
    given, floors = row.record.year, row.record.floors
    if given is not None:
        if zone is not None and given <= VAGUE and given % 50 == 0:
            return int(rng.integers(zone.since[0], max(zone.since[1], min(given, 1870))))
        first, last = ROUNDED.get(given, (given, given))
        return int(rng.integers(first, last + 1))
    height = row.record.height or 7
    if zone is not None and rng.random() < 0.88 and 6 < height < 30:
        return int(rng.integers(*zone.since))
    guess = drawn if drawn > SEEN else _by_height(height, floors, rng)
    since = reached.year(row.middle)
    return since + int(rng.integers(0, 20)) if since is not None and since > guess else guess


def _by_height(height: float, floors: int | None, rng: np.random.Generator) -> int:
    if height < 9 and (floors or 2) <= 2:
        throw = rng.random()
        return int(rng.integers(1880, 1940)) if throw < 0.25 else int(rng.integers(1948, 1990)) if throw < 0.8 else int(rng.integers(1990, 2022))
    if height < 20:
        return int(rng.triangular(1890, 1965, 2018))
    return int(rng.triangular(1955, 1970, 2020))


def looks(row: Outline, year: int, zone: Zone | None, rng: np.random.Generator) -> Building:
    """The building with its kind, its height and its roof."""
    record, shape = row.record, row.shape
    height = float(np.clip(record.height or rng.uniform(5, 9), 3, 200))
    seed = int(rng.integers(1, 32000))

    def made(kind: str, pitch: float) -> Building:
        building = Building(shape, kind, height, year, place.NOW, seed=seed)
        if pitch and shape.area < 4000:
            # IGN gives the height of the gutter.
            building = roofed(building, pitch)
        return building

    if record.nature in CHURCHES or record.use == "Religieux":
        return made("church", 0.8)
    if record.nature in HALLS or record.use in ("Industriel", "Agricole", "Sportif") or (shape.area > 2500 and height < 14 and year > 1900):
        return made("hall", 0.0)
    if height < 9.5 and shape.area < 260 and zone is None:
        if year < 1870:
            return made("tuscan", 0.45)
        return made("villa" if year < 1945 or rng.random() < 0.35 else "semi", 0.5 if rng.random() < 0.9 else 0.0)
    if height > TOWER and year > 1985:
        return made("glass", 0.0)
    if year < 1660:
        return made("tuscan", 0.45)
    if year < 1855:
        return made("milanese", 0.42)
    if year < 1915:
        if height > 14 and record.nature == "Indifférenciée" and rng.random() < 0.6:
            return mansard(Building(shape, "haussmann", max(height - 2.6, 6), year, place.NOW, seed=seed))
        return made("milanese", 0.42)
    if year < 1946:
        return made("gemeindebau", 0.4 if rng.random() < 0.55 else 0.0)
    if year < 1992:
        return made("panel" if height > 26 else "flats", 0.42 if height < 13 and rng.random() < 0.45 else 0.0)
    return made("glass" if height > 28 and rng.random() < 0.5 else "flats", 0.42 if height < 9 and rng.random() < 0.5 else 0.0)
