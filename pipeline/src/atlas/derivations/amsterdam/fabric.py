"""The houses of Amsterdam before today's.

Most plots of the old city and of the canal ring are those of the 14th to 17th centuries, so the houses before today's
stand on today's outlines, cut into lots where a later building took several. Each starts in the year the town reached its
place (content/amsterdam/geography.yaml, `growth`). Until the fires of 1421 and 1452 and for some time after them they are
of wood, later of brick, and a house of brick was rebuilt once in about two hundred and fifty years. That is a rule, not a
record of any one house. Quarters that were cleared without a later building on the same ground (`lost`) get lots by
rule, and the farms along the dikes and the villages around the city are laid out by rule too.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.amsterdam.modern import House
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters

# Outlines larger than this, in square metres, stood on several old lots of about LOT square metres.
SPLIT, LOT = 280.0, 120.0
# Wooden houses were replaced by brick ones between these years. After 1669 no wooden front was allowed.
BRICK = (1452, 1669)
# A brick house stood about this long before it was rebuilt.
LASTS = (180, 330)
# A house is drawn only if it stood this many years.
SHORTEST = 12


@dataclass
class Fires:
    """The areas that burned, each with its year."""

    areas: list[tuple[int, BaseGeometry]]

    @classmethod
    def read(cls, entries: list[dict]) -> Fires:
        return cls([(place.year(e["year"]), prep(shapely.union_all([place.area(a) for a in e["areas"]]))) for e in entries])

    def years(self, at: shapely.Point) -> list[int]:
        return [year for year, area in self.areas if area.contains(at)]


def _wooden(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(shape, "wooden", float(rng.uniform(5.5, 8.0)), start, end, seed=int(rng.integers(1, 32000))), 1.2)


def _brick(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Houses grew taller as the town filled: two storeys and a loft in the 15th century, four or five in the 17th.
    tall = float(np.interp(start, [1450, 1600, 1700], [8.0, 11.0, 13.5])) + float(rng.uniform(-1.5, 1.5))
    building = roofed(Building(shape, "canal", tall + 3.0, start, end, seed=int(rng.integers(1, 32000))), 1.3)
    building.height = max(building.height - building.rise * 0.9, 5.0)
    return building


def _lots(shape: shapely.Polygon, rng: np.random.Generator) -> list[shapely.Polygon]:
    if shape.area <= SPLIT:
        return [shape]
    out = []
    for piece in halves(shape, LOT, 0.0, rng):
        lot = clean(piece, 0.5)
        if lot is not None and lot.area > 30:
            out.append(shapely.geometry.polygon.orient(lot))
    return out


def houses_on(shape: shapely.Polygon, first: int, last: int, fires: list[int], rng: np.random.Generator) -> list[Building]:
    """The houses that stood on one lot from `first` until `last`, wooden at first, burning in `fires`."""
    out, start = [], first
    brick = int(rng.integers(*BRICK))
    while last - start >= SHORTEST:
        wood = start < brick
        end = min(last, brick if wood else start + int(rng.integers(*LASTS)))
        burned = [year for year in fires if start < year < end and (wood or year < 1460)]
        if burned:
            end = burned[0]
        if end - start >= SHORTEST:
            out.append((_wooden if wood else _brick)(shape, start, end, rng))
        # A house that burned was built again within a few years, in brick after 1452.
        start = end + (int(rng.integers(1, 6)) if burned else 0)
        if burned and burned[0] >= 1452:
            brick = min(brick, start)
    return out


def before(found: list[House], growth: Growth, fires: Fires, closed: BaseGeometry, seed: int = 1275) -> list[Building]:
    """The houses that stood on the ground of today's ones, from the year the town reached them until today's was built."""
    rng = np.random.default_rng(seed)
    closed = prep(closed)
    out = []
    for house in found:
        at = shapely.Point(house.x, house.y)
        first = growth.year(at)
        if first is None or house.start - first < SHORTEST or closed.contains(at):
            continue
        burned = fires.years(at)
        for lot in _lots(house.shape, rng):
            out += houses_on(lot, first, house.start, burned, rng)
    return out


def lost(geography: dict, closed: BaseGeometry, seed: int = 1943) -> list[Building]:
    """Quarters that are gone without a building on the same ground: their lots by rule, with the share built on in each year."""
    found: list[Quarter] = quarters(geography["lost"], lot=LOT)
    rng = np.random.default_rng(seed)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return (_wooden if start < BRICK[0] else _brick)(shape, start, end, rng)

    return laid_out(found, closed, [], build, turns=(), rng=rng, lot=LOT, block=2600, lasts=LASTS)


def farms(lines: list[tuple[BaseGeometry, int, int]], closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """Farms along the dikes and the roads of the polders, each `line` with the years its farms stood: a house with its
    barn under one roof, about every 150 to 400 metres, set back from the road."""
    rng = np.random.default_rng(seed)
    closed = prep(closed)
    out = []
    for line, first, last in lines:
        at = float(rng.uniform(40, 200))
        while at < line.length:
            p, q = line.interpolate(at), line.interpolate(min(at + 2, line.length))
            dx, dy = (q.x - p.x) / 2, (q.y - p.y) / 2
            side = 1 if rng.random() < 0.5 else -1
            x, y = p.x - dy * 22 * side, p.y + dx * 22 * side
            if not closed.contains(shapely.Point(x, y)):
                turn = float(np.degrees(np.arctan2(dx, dy))) + 90 * side
                shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(9, 13), rng.uniform(18, 30), turn))
                start = first + int(rng.integers(0, 60))
                end = last - int(rng.integers(0, 30))
                while end - start >= SHORTEST:
                    until = min(end, start + int(rng.integers(120, 260)))
                    out.append(roofed(Building(shape, "farm", float(rng.uniform(4, 6)), start, until, seed=int(rng.integers(1, 32000)), paved=False), 1.0))
                    start = until
            at += float(rng.uniform(150, 400))
    return out
