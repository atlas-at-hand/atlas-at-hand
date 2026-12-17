"""Today's buildings of Lisbon with the years they were built, and the houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. In the old quarters most houses that stand are old: the
Baixa is Pombal's, rebuilt from 1758 after the earthquake, and the Alfama, the Mouraria and the Bairro Alto keep houses of
the 17th to the 19th century. Elsewhere inside the edge of the town drawn by hand, some houses of the 19th and early 20th
century are left and most are flats from after 1940. Outside it satellites tell when the ground was built on (built.py).
The houses before today's stand on today's lots from the year the town reached a place, which is an assumption. In the
Baixa, whose streets the new plan moved, the houses before 1755 are laid out by rule instead (fabric.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.shores import Shores
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started

# The earthquake and the fire, and the fire of the Chiado.
QUAKE, CHIADO = 1755, 1988
# Today's lots that are larger had several houses before.
LOT = 260
# The share of lots that were yards and gardens.
OPEN = 0.15
# A house before today's lasted about so many years, if no earthquake or fire took it first.
LASTS = (90, 260)
# How far a house can lie from where its place among the outlines is looked up, in metres.
RAGGED = 70
# Outside this many metres from the middle, outlines lose the corners that do not show, and sheds are left out:
# metres away, tolerance, and the smallest area in square metres.
DETAIL = ((4_000, 0.45, 16), (8_000, 1.4, 40), (99_000, 2.2, 60))


def outlines(features, taken: set[str], closed: BaseGeometry) -> list[Outline]:
    """Today's buildings of OpenStreetMap, without those on `closed` land such as the castle's ruins."""
    out = []
    shut = prep(closed)
    for row in today.outlines(features, taken):
        if row.tags["building"] not in CHURCHES and shut.contains(row.middle):
            continue
        far = max(abs(row.middle.x), abs(row.middle.y))
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        shape = row.shape if tolerance < 0.5 else clean(row.shape, tolerance)
        if shape is not None and shape.area >= smallest:
            out.append(Outline(row.name, row.tags, shape, row.middle))
    return out


def kind_of(year: int, *, baixa: bool) -> str:
    """The house style of an ordinary house of a year."""
    if year < 1147:
        return "adobe"
    if year < 1500:
        return "medieval"
    if year < QUAKE + 1:
        return "plastered"
    if year < 1860 or baixa:
        return "neoclassical"
    if year < 1935:
        return "umbertine"
    return "flats" if year < 1970 else "polykatoikia"


def looks(tags: dict[str, str], area: float, year: int, *, mean: float, baixa: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual.

    `mean` is the mean height of the houses of its hectare that satellites saw in 2018, or 0.
    """
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(7 + area**0.5 * 0.35, 20)
    elif use in SMALL or area < 30:
        kind, height = "hall", 3.0
    elif use in HALLS or (area > 2400 and use not in ("apartments", "residential", "yes")):
        kind, height = "hall", rng.uniform(6, 12)
    elif use in HOUSES or (area < 90 and year > 1935 and mean < 7):
        kind, height = "villa", rng.uniform(3.4, 7.5)
    else:
        kind = kind_of(year, baixa=baixa)
        floors = {"adobe": (1, 2), "medieval": (2, 3), "plastered": (2, 4), "neoclassical": (4, 5), "umbertine": (3, 6), "flats": (4, 8), "polykatoikia": (5, 10)}[kind]
        height = 3.4 * rng.integers(floors[0], floors[1] + 1) + 1.0
        if mean > 0 and year > 1935:
            height = float(np.clip(mean * rng.uniform(0.75, 1.35), 6, 60))
    if levels and levels < 60:
        height = levels * 3.2 + 1.0
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 200 and not number(tags.get("min_height")):
        height = tagged
    if height > 45 and year > 1970:
        kind = "glass"
    return kind, float(height)


def before(shape: shapely.Polygon, start: int, end: int, fires: list[int], rng: np.random.Generator) -> Iterator[Building]:
    """The houses on a lot from when the town reached it until today's building. An earthquake or a fire ends them."""
    lot = clean(shapely.Polygon(shape.exterior), 1.0) or shapely.Polygon(shape.exterior)
    pieces = [p for p in halves(lot, LOT * 0.75, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT * 1.4 else [lot]
    for piece in pieces:
        if rng.random() < OPEN:
            continue
        first = start + int(rng.integers(0, 8))
        while end - first >= 8:
            until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
            for fire in fires:
                if first < fire < until:
                    until = fire
            kind = kind_of(first, baixa=False)
            height = {"adobe": (3, 5.5), "medieval": (5, 9), "plastered": (7, 13), "neoclassical": (11, 17), "umbertine": (12, 18)}.get(kind, (10, 16))
            yield roofed(Building(shapely.geometry.polygon.orient(piece), kind, rng.uniform(*height), first, until, seed=int(rng.integers(1, 32000))), 0.38)
            # After an earthquake or a fire, a lot stays empty for a few years.
            first = until + (int(rng.integers(2, 12)) if until in fires else 0)


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, seed: int = 1755) -> list[Building]:
    """Everything that stands today, and what stood on its lots before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    means = built.heights(data_dir, x, y)
    growth = Growth(geography["growth"], np.random.default_rng(seed), before=40)
    baixa, burned, chiado, old = (prep(place.area(geography[name]["area"])) for name in ("baixa", "burned", "chiado", "old"))
    out: list[Building] = []
    for row, drawn, mean in zip(rows, seen.tolist(), means.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = growth.year(shapely.Point(own.normal(middle.x, RAGGED), own.normal(middle.y, RAGGED)))
        if won := shores.land_since(middle):
            reached = max(reached, won) if reached is not None else None
            drawn = max(drawn, won + int(own.integers(1, 10)))
        in_baixa, in_burned, in_old = baixa.contains(middle), burned.contains(middle), old.contains(middle)
        fires = [QUAKE] if in_burned else []
        if known and known <= QUAKE and in_burned and tags["building"] not in CHURCHES:
            known = None
        if known:
            year = known
        elif in_baixa:
            # Most of Pombal's houses went up between 1758 and 1800, and some were rebuilt later.
            throw = own.random()
            year = int(own.integers(1758, 1805)) if throw < 0.8 else int(own.integers(1805, 1910)) if throw < 0.94 else int(own.integers(1930, 1995))
        elif reached is None:
            year = drawn
        elif in_old and shape.area < 900 and own.random() < 0.82:
            # The old quarters keep most of their houses, of the 17th to the 19th century.
            first = max(reached, QUAKE + 2 if in_burned else 1600)
            year = int(own.integers(first, max(first + 1, 1905)))
        elif reached < 1930 and shape.area < 1500 and own.random() < 0.4:
            year = int(own.integers(max(reached, 1760), max(reached + 1, 1935)))
        else:
            low = max(reached, 1935)
            year = max(int(own.triangular(low, max(low, 1965), max(low + 1, 2000))), drawn if drawn > 1990 else 0)
        # The fire of 1988 in the Chiado: today's houses behind the old fronts are from after it.
        lost_in_fire = chiado.contains(middle) and year < CHIADO
        if lost_in_fire:
            fires, old_year, year = [*fires, CHIADO], year, int(own.integers(1991, 1999))
        kind, height = looks(tags, shape.area, year, mean=mean, baixa=in_baixa, rng=own)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        sloped = {"church": 1, "villa": 0.7, "adobe": 0.5, "medieval": 0.95, "plastered": 0.95, "neoclassical": 0.95, "umbertine": 0.85, "flats": 0.3}.get(kind, 0)
        out.append(roofed(building, 0.4 if kind == "church" else 0.36) if own.random() < sloped else building)
        if lost_in_fire:
            out.append(roofed(Building(shape, "neoclassical", height, old_year, CHIADO, seed=int(own.integers(1, 32000))), 0.36))
            year = old_year
        if kind == "hall" or shape.area < 40:
            continue
        # In the Baixa the new plan moved the streets, so only Pombal's houses stand on today's lots.
        first = max(reached, QUAKE + 3) if in_baixa and reached is not None else reached
        if first is not None and first < year - 8:
            out += before(shape, first, year, fires, own)
    return out
