"""The houses of Vijayanagara, its suburbs and the villages around it before today's, of which nobody knows each, so they
are estimates (city/quarters.py).

The areas are drawn by hand in content/vijayanagara/geography.yaml, with the share of their lots built on in each year. A lot near
an area's edge or on a steep slope fills last, as Hattusa's do. Duarte Barbosa saw thatched houses early in the 16th
century, and Domingo Paes houses of one storey with flat roofs, each behind a low wall, so both are mixed here. Great men had courts and
an upper floor. In 1565 the quarters empty at once. Cesare Federici found the houses still standing two years later, so
each stands empty for a few years or decades, then lies as a low heap of earth until grass and fields cover it.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.fabric import on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.delhi.fabric import _blob
from atlas.derivations.hattusa.fabric import footings, ranks

# The new capital, Krishnadevaraya's building years, the sack, and the villages of British times: houses changed with each.
TURNS = (1336, 1510, 1565, 1800)
SACK = 1565
# How many years a house stands empty before it falls, by quarter: the palaces burned, and the others were left to the rains.
FELL = {"palace": (1, 4), "city": (3, 45), "town": (3, 45), "village": (5, 50)}
# How long the heaps of earth can still be seen.
HEAPS = (40, 170)
LOT = 330
# Villages are drawn with this much of their lots built on, and today's houses take over from about these years.
SHARE, NOW_BUILT = 0.45, (1965, 2000)


def towns(geography: dict, dry: Dry, closed: BaseGeometry, heights: ground.Ground, seed: int = 1336) -> list[Building]:
    """Every quarter of every age, its houses that stand empty and fall after the sack, and the footings that lie open today."""
    entries = geography["towns"]
    found = quarters(entries, lot=LOT)
    for quarter in found:
        quarter.area = rough(quarter.area, 26, 170)
    styles = {e["name"]: e["style"] for e in entries}
    SHARED.update(found=found, closed=closed, styles=styles, heights=heights, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    out = []
    for i, quarter in enumerate(found):
        houses = on_land(done[i], dry)
        out += [*houses, *(footings(houses, geography["excavated"], (1336, SACK + 10)) if styles[quarter.name] == "palace" else []), *fallen(houses, styles[quarter.name])]
    return out


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        return laid_out([quarter], SHARED["closed"], [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=700, block=2600 if style != "palace" else 3400,
                        ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=5.0 if style != "village" else 7.0)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "palace":
        # Houses of the court: halls of wood under steep brown roofs, and rooms of plastered brick with flat ones around a yard.
        if throw < 0.5:
            return roofed(Building(shapely.affinity.scale(shape, 0.7, 0.7), "shinden", rng.uniform(4, 6.5), start, end, seed=seed), 0.6)
        return Building(courtyard(shapely.affinity.scale(shape, 0.86, 0.86), 6.0), "mudbrick" if throw < 0.88 else "adobe", rng.uniform(4.5, 7.5), start, end, seed=seed)
    part = rng.uniform(0.66, 0.84) if style == "village" else rng.uniform(0.76, 0.92)
    small = shapely.affinity.scale(shape, part, part)
    paved = style in ("city", "town")
    if throw < (0.55 if style == "village" else 0.42):
        return roofed(Building(small, "kayabuki", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=paved), 0.62)
    if style == "city" and throw > 0.93 and start < SACK:
        # The house of a merchant or a captain, with an upper floor around its yard.
        return Building(courtyard(small, 4.5), "mudbrick", rng.uniform(6, 7.6), start, end, seed=seed, paved=paved)
    return Building(courtyard(small, 4.2) if throw > 0.7 else small, "mudbrick" if rng.random() < 0.8 else "adobe", rng.uniform(2.9, 4.2), start, end, seed=seed, paved=paved)


def fallen(houses: list[Building], style: str) -> list[Building]:
    """What stood in 1565 and was left: each house stands empty for a while, and then lies as a heap of earth."""
    lots = shapely.STRtree([b.shape.centroid for b in houses]) if houses else None
    out = []
    for i, b in enumerate(houses):
        if not (SACK - 10 <= b.end <= SACK + 12):
            continue
        rng = np.random.default_rng(b.seed)
        b.end = SACK + int(rng.integers(*FELL[style]))
        # Where the lot was built on again, the new house stands on the heap.
        again = [houses[j].start for j in lots.query(b.shape.centroid.buffer(1)) if houses[j].start > b.start and j != i]
        until = min([b.end + int(rng.integers(*HEAPS)), *again])
        if until - b.end >= 5:
            out.append(Building(shapely.Polygon(b.shape.exterior), "ruin", rng.uniform(0.6, 1.6), b.end, until, seed=b.seed, paved=False))
    return out


def villages(geography: dict, dry: Dry, closed: BaseGeometry, heights: ground.Ground, seed: int = 1412) -> list[Building]:
    """The villages of the country, each a core of houses of earth and thatch from its first year until today's took its place."""
    rng = np.random.default_rng(seed)
    found = []
    taken = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    for entry in geography["villages"]:
        first = place.year(entry["from"])
        steps = [(first, 0.0), (first + 30, SHARE * 0.6), (max(1900, first + 40), SHARE), (NOW_BUILT[0], SHARE), (NOW_BUILT[1], 0.0)]
        if first > NOW_BUILT[0]:
            continue
        shape = _blob(*place.spot(entry["at"]), entry["radius"], rng).difference(taken)
        found.append(Quarter(entry["name"], shape, np.array([y for y, _ in steps]), np.array([s for _, s in steps]), 260))
    build = lambda q, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(found, closed, [], build, turns=TURNS, rng=rng, lot=700, block=1500, ranks=lambda q, lots, rng: ranks(q, lots, rng, heights), gap=6.0), dry)


def families(geography: dict, entries: list[dict], standing: list[Building], dry: Dry, seed: int = 2011) -> list[Building]:
    """The small houses and shops of the Hampi bazaar until 2011 and the guest houses of Virupapura Gaddi until 2020. How many
    there were and where each stood are estimates."""
    rng = np.random.default_rng(seed)
    out = []
    bazaar = geography["bazaar"]
    row = next(e for e in entries if e["id"] == "virupaksha-bazaar")
    (x, y), shape, turn = place.spot(row["at"]), row["shape"], np.radians(row["turn"])
    ahead, right = np.array([np.sin(turn), np.cos(turn)]), np.array([np.cos(turn), -np.sin(turn)])
    here = prep(shapely.union_all([b.shape.buffer(2) for b in standing]))
    for _ in range(bazaar["count"]):
        side, along = rng.choice([-1, 1]), rng.uniform(-0.47, 0.3) * shape["length"]
        back = shape["width"] / 2 + shape["deep"] + rng.choice([4.5, 13.0], p=[0.7, 0.3])
        spot = np.array([x, y]) + right * along + ahead * side * back
        box = shapely.geometry.polygon.orient(place.rectangle(*spot, rng.uniform(6, 11), rng.uniform(5, 7.5), row["turn"]))
        if here.intersects(box) or any(box.intersects(b.shape) for b in out):
            continue
        end = bazaar["cleared"] if rng.random() < 0.85 else bazaar["last"]
        out.append(Building(box, "dusty" if rng.random() < 0.5 else "mudbrick", rng.uniform(2.7, 5.5), int(rng.integers(*bazaar["from"])), end, seed=int(rng.integers(1, 32000)), paved=False))
    gaddi = geography["gaddi"]
    area = place.area(gaddi["area"]).difference(dry.waters.today.buffer(12))
    west, south, east, north = area.bounds
    for sx, sy in rng.uniform((west, south), (east, north), (gaddi["count"] * 4, 2)):
        if sum(b.end == gaddi["cleared"] for b in out) >= gaddi["count"] or not area.contains(shapely.Point(sx, sy)):
            continue
        box = shapely.geometry.polygon.orient(place.rectangle(sx, sy, rng.uniform(8, 18), rng.uniform(6, 9), rng.uniform(0, 180)))
        if here.intersects(box) or any(box.buffer(4).intersects(b.shape) for b in out):
            continue
        out.append(roofed(Building(box, "kayabuki" if rng.random() < 0.6 else "dusty", rng.uniform(2.7, 3.4), int(rng.integers(*gaddi["from"])), gaddi["cleared"],
                                   seed=int(rng.integers(1, 32000)), paved=False), 0.6))
    return on_land(out, dry)
