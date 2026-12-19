"""The houses of Venice and its lagoon before today's.

Most lots of the old city are those of the Middle Ages, so the houses before today's stand on today's outlines, cut
into lots where a later building took several. Each starts in the year the town reached its place (`growth` in
content/venice/geography.yaml). Houses were of wood with roofs of thatch or shingles at first, and of brick under
roofs of curved tiles once the city could afford it and fires had taught it to; a brick house was rebuilt about every
two to three hundred years. That is a rule, not a record of any one house. The Roman town of Altinum, the islands that
emptied, the quarter that Napoleon cleared and the villages of the mainland are laid out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.city.today import Outline
from atlas.derivations.paris.fabric import _patch

# Outlines larger than this, in square metres, stood on several old lots of about LOT square metres.
SPLIT, LOT = 300.0, 130.0
# Wooden houses gave way to brick ones between these years.
BRICK = (1150, 1450)
# A brick house stood about this long before it was rebuilt.
LASTS = (180, 330)
# A house is drawn only if it stood this many years.
SHORTEST = 12


def _wooden(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(shape, "wooden", float(rng.uniform(4.5, 7.0)), start, end, seed=int(rng.integers(1, 32000))), 0.7)


def _venetian(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Two floors in the 13th century, three or four by the 16th.
    tall = float(np.interp(start, [1200, 1450, 1600], [7.0, 10.0, 12.5])) + float(rng.uniform(-1.5, 1.5))
    return roofed(Building(shape, "venetian", tall, start, end, seed=int(rng.integers(1, 32000))), 0.33)


def _roman(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "domus" if rng.random() < 0.7 else "insula"
    return roofed(Building(shape, kind, float(rng.uniform(5, 8) if kind == "domus" else rng.uniform(8, 12)), start, end, seed=int(rng.integers(1, 32000))), 0.36)


def _house(start: int, brick: int):
    return _wooden if start < brick else _venetian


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
        burned = [year for year in fires if start < year < end]
        if burned:
            end = burned[0]
        if end - start >= SHORTEST:
            out.append(_house(start, brick)(shape, start, end, rng))
        # A house that burned was built again within a few years, in brick.
        start = end + (int(rng.integers(1, 6)) if burned else 0)
        if burned:
            brick = min(brick, start)
    return out


class Fires:
    """The areas that burned, each with its year."""

    def __init__(self, entries: list[dict], areas):
        self.areas = [(place.year(e["year"]), prep(areas(e))) for e in entries]

    def years(self, at: shapely.Point) -> list[int]:
        return [year for year, area in self.areas if area.contains(at)]


def before(rows: list[Outline], starts: dict[str, int], growth: Growth, fires: Fires, closed: BaseGeometry, seed: int = 421) -> list[Building]:
    """The houses that stood on the ground of today's ones, from the year the town reached them until today's was built."""
    rng = np.random.default_rng(seed)
    closed = prep(closed)
    out = []
    for row in rows:
        start = starts.get(row.name)
        if start is None or row.tags["building"] in ("church", "cathedral", "basilica"):
            continue
        first = growth.year(row.middle)
        if first is None or start - first < SHORTEST or closed.contains(row.middle):
            continue
        burned = fires.years(row.middle)
        for lot in _lots(row.shape, rng):
            out += houses_on(lot, first, start, burned, rng)
    return out


def lost(entries: list[dict], areas, closed: BaseGeometry, seed: int = 568) -> list[Building]:
    """Quarters that are gone without a building on the same ground: their lots by rule, with the share built on in each year."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in entries:
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([s for _, s in entry["levels"]], float)
        quarter = Quarter(entry["name"], areas(entry), years, shares, entry.get("lot", 260 if entry["kind"] == "roman" else LOT))

        def build(q: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, roman=entry["kind"] == "roman") -> Building:
            return _roman(shape, start, end, rng) if roman else _house(start, BRICK[1] - 100)(shape, start, end, rng)

        out += laid_out([quarter], closed, [], build, turns=(), rng=rng, lot=quarter.lot, block=2400, lasts=LASTS)
    return out


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry, seed: int = 900) -> list[Building]:
    """The villages and small towns of the lagoon and the mainland until today's houses took their place: a dense middle
    and a looser edge, of wood and then of brick."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        if len(centres):
            near = np.flatnonzero(np.hypot(centres[:, 0] - x, centres[:, 1] - y) < 400)
            if len(near) > 5:
                x, y = centres[near].mean(axis=0)
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * part, rng) for part in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.5, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 300))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        piece = shapely.affinity.scale(shape, 0.8, 0.8)
        return roofed(Building(piece, "wooden" if start < 1350 else "plastered", float(rng.uniform(4, 8)), start, end, seed=int(rng.integers(1, 32000))), 0.5)

    return laid_out(found, closed, [], build, turns=(), rng=rng, lot=300, lasts=(120, 260))
