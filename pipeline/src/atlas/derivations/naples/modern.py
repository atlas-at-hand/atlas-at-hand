"""Today's buildings of Naples with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. The rest take one from Istat's census of 2011, which counts
the homes of each census section by the period they were built in. The census puts everything before 1919 in one period,
so those take a year between the time the city reached their place (drawn by hand) and 1918, and in the old quarters most
are of the 16th to the 19th century. The Risanamento rebuilt the low quarters by the port from 1889, so today's houses
there are of its years and those before them are laid out by rule (fabric.py). Elsewhere the houses before today's stand
on today's lots from the year the city reached a place, which in the old centre keeps the Greek grid of plateiai and
stenopoi. Their share of the lots that were built on follows the city's fortunes (`occupied` in geography.yaml).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.rome.modern import Census
from atlas.importers import istat_2011

# Rome's alliance, the Byzantine conquest, the Normans, the Spanish viceroys, the Risanamento and the bombing of 1943.
ROMAN, BYZANTINE, NORMAN, SPANISH, RISANAMENTO, BOMBS = -326, 536, 1140, 1503, 1889, 1943
# The census counts all homes built before this year together.
CENSUS = 1919
# Today's lots that are larger had several houses before.
LOT = 240
# A house before today's lasted about so many years, if no war took it first.
LASTS = (80, 240)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 60
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((4_000, 0.45, 16), (8_000, 1.4, 40), (99_000, 2.2, 60))
# Floors of each kind of ordinary house: the fewest and the most.
FLOORS = {"house": (1, 2), "domus": (1, 2), "insula": (3, 4), "byzantine": (2, 3), "medieval": (2, 4), "palazzo": (4, 6), "neoclassical": (4, 5),
          "umbertine": (4, 6), "flats": (5, 9), "polykatoikia": (6, 11)}
# How often each kind has a sloping roof: most of Naples has flat terraces.
SLOPED = {"church": 1, "villa": 0.6, "house": 0.95, "domus": 0.95, "insula": 0.9, "byzantine": 0.85, "medieval": 0.6, "palazzo": 0.25,
          "neoclassical": 0.3, "umbertine": 0.25, "flats": 0.1}


def outlines(features, taken: set[str]) -> list[Outline]:
    """Today's buildings of OpenStreetMap, simpler the farther they are from the middle."""
    out = []
    for row in today.outlines(features, taken):
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def kind_of(year: int, rng: np.random.Generator) -> str:
    """The house style of an ordinary house of a year."""
    if year < ROMAN:
        return "house"
    if year < 500:
        throw = rng.random()
        return "domus" if throw < 0.25 else "insula" if throw < 0.45 else "house"
    if year < NORMAN:
        return "byzantine"
    if year < SPANISH:
        return "medieval"
    if year < 1800:
        return "palazzo"
    if year < 1880:
        return "neoclassical"
    if year < 1935:
        return "umbertine"
    return "flats" if year < 1968 else "polykatoikia"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(9 + area**0.5 * 0.4, 26)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif use in HALLS or (area > 2400 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(6, 12)
    elif use in HOUSES or (area < 90 and year > 1935 and mean < 7):
        kind, height = "villa", rng.uniform(3.4, 7.5)
    else:
        kind = kind_of(year, rng)
        low, high = FLOORS[kind]
        height = (4.2 if kind in ("palazzo", "neoclassical", "umbertine") else 3.2) * rng.integers(low, high + 1) + 1.0
        if area < 120 and kind in ("palazzo", "neoclassical", "umbertine"):
            height *= 0.75
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.35), 6, 60))
    if levels and levels < 60:
        height = levels * (4.0 if year < 1935 else 3.1) + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    if height > 45 and year > 1970:
        kind = "glass"
    return kind, float(height)


def share(geography: dict) -> tuple[np.ndarray, np.ndarray]:
    """The years and shares of `occupied`: how much of the lots of the city that stood was built on."""
    entries = geography["occupied"]
    return np.array([place.year(y) for y, _ in entries]), np.array([s for _, s in entries], float)


def before(shape: shapely.Polygon, start: int, end: int, fires: list[int], occupied: tuple[np.ndarray, np.ndarray], rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the city reached it until today's building. A war ends them, and in the lean
    centuries some lots stand empty."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    years, shares = occupied
    for piece in pieces:
        rank = rng.random()
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for fire in fires:
                if first < fire < until:
                    until = fire
            if np.interp((first + until) / 2, years, shares) > rank:
                kind = kind_of(first, rng)
                low, high = FLOORS.get(kind, (2, 3))
                height = (3.6 if first < SPANISH else 4.2) * rng.uniform(low, high + 0.6)
                pitch = SLOPED.get(kind, 0.3) > rng.random()
                house = Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000)))
                yield roofed(house, 0.4) if pitch else house
            # After a war a lot stays empty for a few years.
            first = until + (int(rng.integers(2, 12)) if until in fires else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, census: Census, seed: int = 1919) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    lon, lat = place.to_globe(x, y)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    counted = census.years(census.find(np.array(east), np.array(north)), [r.name for r in rows])
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=40)
    risanamento, bombed, old = (prep(place.area(geography[name])) for name in ("risanamento", "bombed", "old"))
    occupied = share(geography)
    out: list[Building] = []
    for row, drawn, mean in zip(rows, counted.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if won := shores.land_since(middle):
            reached = max(reached, won) if reached is not None else None
            drawn = max(drawn, won + int(own.integers(1, 10)))
        in_risanamento, in_old = risanamento.contains(middle), old.contains(middle)
        if in_risanamento and reached is not None:
            # The houses before the Risanamento stood on other lots and streets.
            reached = max(reached, RISANAMENTO)
        if known:
            year = known
        elif drawn >= CENSUS:
            year = drawn
        elif in_risanamento:
            year = int(own.integers(RISANAMENTO, 1916))
        elif reached is None:
            year = int(own.integers(1820, CENSUS))
        elif in_old and shape.area < 1500 and own.random() < 0.85:
            # The old quarters keep most of their houses, of the 16th to the 19th century.
            first = max(reached, 1540)
            year = int(own.triangular(first, max(first + 1, 1700), max(first + 2, CENSUS)))
        else:
            first = max(reached, 1700)
            year = int(own.integers(first, max(first + 1, CENSUS)))
        if won and year <= won:
            # A start_date of a century can fall before the ground was won from the sea.
            year = won + int(own.integers(1, 10))
        if reached is not None:
            reached = min(reached, year)
        fires = [BOMBS] if bombed.contains(middle) and BOMBS < year < 1965 else []
        kind, height = looks(tags, shape.area, year, mean=mean, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.4 if kind == "church" else 0.36) if own.random() < SLOPED.get(kind, 0) else building)
        if kind == "hall" or shape.area < 40 or reached is None or reached >= year - 8:
            continue
        out += before(shape, reached, year, fires, occupied, own)
    return out
