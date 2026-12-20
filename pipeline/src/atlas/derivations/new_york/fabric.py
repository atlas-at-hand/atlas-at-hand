"""The houses of New York before today's, of which nobody knows each, so they are estimates.

The city has torn itself down and built itself up again every few generations, mostly on the same lots. So the houses
before today's stand on today's outlines, cut into lots of about 25 by 100 feet where a later building took several.
Each lot is built on from the year the town reached it (content/new_york/geography.yaml, `growth`): first the lots on
the street, and those behind them, in the gardens of the Dutch and English town, only from the late 18th century. A
house stands for 50 to 110 years before the next one takes its lot, and each is drawn in the style of its time: wooden
houses of the first Dutch years, brick houses with stepped gables, Georgian and Federal houses, brownstones, then
tenements, and lofts and offices in the quarters of trade (`commerce`). The fires of 1776, 1835 and 1845 end the houses
in their areas. Villages before the city reached them, farms, Lenape settlements and quarters that were cleared without
a later building on the same ground (`lost`) are laid out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.amsterdam.fabric import Fires
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.new_york.growth import Growth
from atlas.derivations.new_york.modern import MIDDLE, House

# Outlines larger than this, in square metres, stood on several old lots of about LOT square metres, 25 by 100 feet.
SPLIT, LOT = 360.0, 232.0
# A house stood about this long before the next one took its lot.
LASTS = (50, 110)
SHORTEST = 12
# Lots more than this many metres behind the street were gardens until about BACKS.
FRONT, BACKS = 16.0, (1760, 1830)
# The Dutch built in wood at first, and in brick by about this year.
BRICK = (1645, 1680)
# A fire's ruins stood this long, after 1776 until the British left.
RUINS = {1776: (1783, 1795)}
# Far from the middle the first houses mostly still stand, so a house before today's is drawn only where today's came
# this many years after the town.
FAR_GAP = 40

__all__ = ["Fires", "before", "lost", "villages"]


def style(start: int, trade: bool, far: bool, rng: np.random.Generator) -> tuple[str, float, float]:
    """The kind, the height to the eaves and the pitch of the roof of a house begun in a year (0 for a flat roof)."""
    if start < BRICK[0] or (start < BRICK[1] and rng.random() < (BRICK[1] - start) / (BRICK[1] - BRICK[0])):
        return "wooden", float(rng.uniform(4.5, 6.5)), 1.1
    if start < 1720:
        return "canal", float(rng.uniform(7.5, 10.5)), 1.3
    if start < 1835:
        return "georgian", float(rng.uniform(8.5, 11.5)) + (2.5 if trade else 0), 0.7
    if start < 1870 or (far and start < 1915):
        if trade and not far:
            return "portland", float(rng.uniform(14, 20)), 0
        return "victorian", float(rng.uniform(11, 15.5)), 0
    if trade:
        return "portland", float(rng.uniform(18, 34) if start < 1900 else rng.uniform(26, 60)), 0
    return "council", float(rng.uniform(16.5, 22) if start < 1915 else rng.uniform(19, 28)), 0


def house(shape: shapely.Polygon, start: int, end: int, trade: bool, far: bool, rng: np.random.Generator) -> Building:
    kind, eaves, pitch = style(start, trade, far, rng)
    building = Building(shape, kind, eaves, start, end, seed=int(rng.integers(1, 32000)))
    if pitch:
        building = roofed(building, pitch)
        building.height = max(eaves, 3.0)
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


def on_lot(shape: shapely.Polygon, first: int, last: int, fires: list[int], trade, far: bool, rng: np.random.Generator,
           only: int | None = None) -> list[Building]:
    """The houses that stood on one lot from `first` until `last`, the next taking its place every few generations and
    after every fire. `trade` gives for a year whether the lot lay in a quarter of trade. `only` keeps that many houses at
    most, the last ones."""
    out, start = [], first
    while last - start >= SHORTEST:
        end = min(last, start + int(rng.integers(*LASTS)))
        if last - end < SHORTEST:
            end = last
        burned = [year for year in fires if start < year < end]
        if burned:
            end = burned[0]
        if end - start >= SHORTEST:
            out.append(house(shape, start, end, trade(start), far, rng))
        if burned:
            again = RUINS.get(burned[0])
            start = int(rng.integers(*again)) if again else end + int(rng.integers(1, 4))
        else:
            start = end
    return out[-only:] if only else out


def before(found: list[House], growth: Growth, fires: Fires, closed: BaseGeometry, commerce: list[tuple[int, BaseGeometry]],
           seed: int = 1625) -> list[Building]:
    """The houses that stood on the ground of today's ones, from the year the town reached them until today's was built.

    Near the middle each outline is cut into lots and holds all the houses before today's; far out it holds the one before."""
    rng = np.random.default_rng(seed)
    closed = prep(closed)
    trades = [(year, prep(area)) for year, area in commerce]
    out = []
    for found_house in found:
        at = shapely.Point(found_house.x, found_house.y)
        first = growth.year(at)
        if first is None or found_house.start - first < SHORTEST or closed.contains(at):
            continue
        far = np.hypot(found_house.x, found_house.y) > MIDDLE
        burned = fires.years(at)
        busy = [year for year, area in trades if area.contains(at)]

        def trade(year: int, busy=busy) -> bool:
            return any(year >= since for since in busy)

        if far:
            if found_house.start - first < FAR_GAP:
                continue
            out += on_lot(found_house.shape, first, found_house.start, burned, trade, far, rng, only=1)
            continue
        edge = found_house.shape.exterior
        for lot in _lots(found_house.shape, rng):
            start = first
            if len(lot.exterior.coords) and edge.distance(lot.centroid) > FRONT:
                # A garden behind the houses on the street until the town grew dense.
                start = max(first, int(rng.integers(*BACKS)))
            out += on_lot(lot, start, found_house.start, burned, trade, far, rng)
    return out


def lost(geography: dict, closed: BaseGeometry, commerce: list[tuple[int, BaseGeometry]], seed: int = 1966) -> list[Building]:
    """Quarters that were cleared without a building on the same ground today: their lots by rule, with the share built on
    in each year."""
    found: list[Quarter] = quarters(geography["lost"], lot=LOT)
    rng = np.random.default_rng(seed)
    trades = [(year, area) for year, area in commerce]

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        at = shape.representative_point()
        trade = any(start >= since and area.contains(at) for since, area in trades)
        return house(shape, start, end, trade, False, rng)

    return laid_out(found, closed, [], build, turns=(1776, 1835), rng=rng, lot=LOT, block=2600, lasts=LASTS)


def villages(entries: list[dict], closed: BaseGeometry, seed: int = 1658) -> list[Building]:
    """The villages around the town until it swallowed them, and the Lenape's settlements before them: houses of wood or
    of bark in a patch around each place, filling and emptying with the shares that each gives for its years."""
    rng = np.random.default_rng(seed)
    found, kinds = [], {}
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        lot = 900 if entry.get("lenape") else 700
        middle, whole = (_patch(x, y, r * part, rng) for part in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, lot))
        kinds[entry["name"]] = bool(entry.get("lenape"))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        part = _part(shape, rng, 0.3 if kinds[quarter.name] else 0.45)
        if kinds[quarter.name]:
            # Houses of bark on bent poles, long and rounded.
            return roofed(Building(part, "hut", float(rng.uniform(2.2, 3.2)), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)
        kind = "wooden" if start < 1700 or rng.random() < 0.5 else "georgian"
        return roofed(Building(part, kind, float(rng.uniform(4.5, 7.5)), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)

    return laid_out(found, closed, [], build, turns=(), rng=rng, lot=700, lasts=(60, 160))


def _patch(x: float, y: float, r: float, rng: np.random.Generator) -> shapely.Polygon:
    """The ground of a village: longer along its road than across it, with an uneven edge."""
    angles = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    reach = r * (1 + sum(rng.uniform(-0.16, 0.16) * np.cos(k * angles + rng.uniform(0, 6)) for k in (2, 3, 4, 5, 7)))
    turn, long = rng.uniform(0, np.pi), rng.uniform(1.15, 1.6)
    ring = np.column_stack([reach * np.cos(angles) * long, reach * np.sin(angles) / long])
    cos, sin = np.cos(turn), np.sin(turn)
    return shapely.make_valid(shapely.Polygon(ring @ np.array([[cos, sin], [-sin, cos]]) + (x, y)))


def _part(shape: shapely.Polygon, rng: np.random.Generator, share: float) -> shapely.Polygon:
    """A house in the middle of its lot, taking about `share` of it."""
    middle = shape.representative_point()
    small = shapely.affinity.scale(shape, np.sqrt(share), np.sqrt(share), origin=middle)
    part = clean(small, 0.5)
    return shapely.geometry.polygon.orient(part if part is not None and part.area > 12 else shapely.box(middle.x - 4, middle.y - 3, middle.x + 4, middle.y + 3))
