"""Today's buildings of Istanbul with the years they were built, and the wooden houses that stood on their lots before.

Outlines come from OpenStreetMap, and only a few carry a year. In the old towns most houses of today are blocks of flats
from between 1950 and 1990 that took the place of wooden houses. These are drawn on today's lots, which is an assumption,
from the year the hand-drawn outlines reach them, with gaps after the great fires. Elsewhere satellites tell when the
ground was built on (built.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth, halves, lots
from atlas.derivations.city.today import (
    CHURCHES,
    HALLS,
    HOUSES,
    SMALL,
    Outline,
    dice,
    number,
    started,
)
from atlas.derivations.constantinople import built
from atlas.derivations.constantinople.shores import Shores

# Wooden houses stood on lots no larger than this, so today's larger ones are cut.
LOT = 420
# The share of lots that were gardens and yards.
OPEN = 0.16
# Houses were rebuilt after so many years, if no fire took them before.
WOOD_LASTS = (120, 300)
# Heights that stand in for OpenStreetMap's: the house beside Maiden's Tower, which has the tower's height there and would hide it.
HEIGHTS = {"w103821245": 8.0}


def looks(tags: dict[str, str], area: float, year: int, *, inner: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building of today. Tagged heights and floors win over what is usual."""
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use == "mosque" or tags.get("religion") == "muslim":
        kind, height = "mosque", min(5 + area**0.5 * 0.28, 14)
    elif use in CHURCHES:
        kind, height = "church", min(7 + area**0.5 * 0.35, 22)
    elif use in SMALL or area < 40:
        kind, height = "block", 3.2
    elif use in HALLS or (area > 2600 and use not in ("apartments", "residential")):
        kind, height = "hall", rng.uniform(6, 12)
    elif use in HOUSES or (area < 105 and not inner):
        kind, height = "villa", rng.uniform(3.4, 9.5)
    elif year < 1925:
        kind, height = "umbertine", rng.uniform(12, 20)
    else:
        kind, height = "block", rng.uniform(12, 19) if inner else rng.uniform(9, 18)
    if levels and levels < 80:
        height = levels * 3.1 + 0.8
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 290 and not number(tags.get("min_height")):
        height = tagged
    if height > 55 and year > 1975:
        kind = "glass"
    return kind, height


class Fires:
    """The great fires, which end what stands inside them. Some lots stay empty until the next building."""

    def __init__(self, entries: list[dict]):
        self.fires = [(e["year"], e["until"], e["rebuilt"], prep(place.area(e["area"]))) for e in entries]

    def spans(self, at: shapely.Point, start: int, end: int, rng: np.random.Generator) -> Iterator[tuple[int, int]]:
        for year, until, rebuilt, area in self.fires:
            if start < year < end and area.contains(at) and rng.random() < 0.85:
                yield start, year
                if rng.random() > rebuilt:
                    return
                start = year + int(rng.integers(1, until - year))
        yield start, end


def wooden(shape: shapely.Polygon, at: shapely.Point, start: int, end: int, fires: Fires, rng: np.random.Generator, stone: bool) -> Iterator[Building]:
    """The houses on a lot from when the town reached it until today's building."""
    pieces = [p for p in halves(shapely.Polygon(shape.exterior), LOT * 0.7, 1.5, rng) if p.geom_type == "Polygon" and p.area > 30] if shape.area > LOT else [shapely.Polygon(shape.exterior)]
    for piece in pieces:
        if rng.random() < OPEN:
            continue
        for first, last in fires.spans(at, start, end, rng):
            while last - first >= 6:
                until = last if last - first < WOOD_LASTS[1] else first + int(rng.integers(*WOOD_LASTS))
                kind = "byzantine" if stone and rng.random() < 0.6 else "wooden"
                height = rng.uniform(3.6, 7) if first < 1680 else rng.uniform(5.5, 10.5)
                yield roofed(Building(shapely.geometry.polygon.orient(piece), kind, height, first, until, seed=int(rng.integers(1, 32000))), 0.36)
                first = until


def buildings(rows: list[Outline], data_dir: Path, geography: dict, shores: Shores, seed: int = 1453) -> list[Building]:
    """Everything that stands today, and what stood on the lots of the old towns before."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    fires = Fires(geography["fires"])
    bazaar, pera, walled = (prep(place.area(points)) for points in (geography["bazaar"], geography["pera"], geography["later"][3]["areas"][0]))
    out: list[Building] = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        tags, shape, middle, own = row.tags, row.shape, row.middle, dice(row.name)
        known = started(tags, own)
        reached = later.year(middle)
        inner = walled.contains(middle) or pera.contains(middle)
        in_pera, in_bazaar = pera.contains(middle), bazaar.contains(middle)
        if known:
            year = known
        elif reached is None:
            year = drawn
        else:
            throw = own.random()
            stone_town = 0.62 if in_pera else 0.4 if in_bazaar else 0.05
            if throw < stone_town:
                year = int(own.integers(1872, 1928))
            elif throw < stone_town + 0.07:
                year = int(own.integers(1926, 1952))
            else:
                # Most blocks of flats came between 1955 and 1985.
                year = int(own.triangular(1950, 1968, 1996))
            # Outside the old towns, what satellites first saw later is newer.
            if not inner and drawn > 1990:
                year = max(year, drawn)
        won = shores.land_since(middle)
        if won:
            year = max(year, won + int(own.integers(1, 12))) if not known else max(known, won)
            reached = max(reached, won) if reached is not None else None
        # One wooden house in thirty is still there.
        kept = known is None and reached is not None and shape.area < 190 and "levels" not in tags and own.random() < 0.035
        if kept:
            year = int(own.integers(1845, 1912))
            out.append(roofed(Building(shape, "wooden", own.uniform(6.5, 10.5), year, place.NOW, seed=int(own.integers(1, 32000))), 0.36))
        else:
            kind, height = looks(tags, shape.area, year, inner=reached is not None, rng=own)
            height = HEIGHTS.get(row.name.split(".")[0], height)
            building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
            sloped = {"church": 1, "mosque": 1, "umbertine": 0.8, "villa": 0.7, "block": 0.45}.get(kind, 0)
            out.append(roofed(building, 0.4 if kind in ("church", "mosque") else 0.3) if own.random() < sloped else building)
        if reached is None or reached > year - 8 or shape.area < 45:
            continue
        out += wooden(shape, middle, reached, year, fires, own, stone=in_bazaar or (in_pera and own.random() < 0.6))
    return out


def lost(rows: list[Outline], geography: dict, closed: shapely.Geometry, seed: int = 1957) -> list[Building]:
    """Quarters that stood where the old town has boulevards and parks today, with small lots and narrow streets.

    `closed` is land that had no houses: landmarks, squares, walls and the water of the time.
    """
    rng = np.random.default_rng(seed)
    town = shapely.union_all([place.area(points) for entry in geography["later"][:4] for points in entry["areas"][:1]])
    later, fires = Growth(geography["later"], rng, before=25), Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"] if place.year(s["to"]) > 1600])
    inside = [r.shape for r in rows if town.intersects(r.middle)]
    # Today's streets stay open, as only what is wider than about 25 metres had houses.
    free = town.difference(shapely.union_all([shapely.union_all([s.buffer(5, 2) for s in inside]), closed, streets])).buffer(-10).buffer(8)
    out = []
    for shape in lots(free, block=1700, lot=210, gap=4.5, rng=rng):
        at = shape.representative_point()
        start, end = later.year(at), int(rng.integers(1936, 1958))
        for opened, gone, garden in gardens:
            if garden.contains(at) and start is not None and opened < end and gone > start:
                start = gone if gone < end else None
        if start is not None:
            out += wooden(shape, at, start, end, fires, rng, stone=False)
    return out


def outlines(features, taken: set[str]) -> list[Outline]:
    return today.outlines(features, taken)
