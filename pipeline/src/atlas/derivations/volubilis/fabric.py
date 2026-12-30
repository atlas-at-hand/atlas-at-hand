"""The houses of Volubilis and Moulay Idriss Zerhoun before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The towns lie over each other: the Mauretanian one, the Roman one, Walila of the Awraba and the farms of the 14th century. So
the quarters of each `age` in content/volubilis/geography.yaml are laid out on their own. When the Roman town fell in the
earthquake before 425 its houses became heaps, which lay about for centuries, and the blocks that were dug show the feet of
their walls again from the year of the dig (`dug`). The old quarters of Moulay Idriss stand until today, on lots
between today's lanes, because the outlines of today hold hardly any of their houses.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets, lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, lots
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# Juba II, the municipium, the wall, Caracalla, Rome's leaving, the new town, Idris I, the move to Fez, Moulay Ismail's
# shrine, the earthquake of 1755, and the protectorate: houses changed with each.
TURNS = (-24, 44, 169, 217, 285, 600, 789, 1318, 1720, 1755, 1912)
LOT = 200
# The levels of a quarter that is still there run on until the second of these years, and what stands in the first stands today.
THIS_YEAR, STANDING = 2026, 2100
# Houses that ended between these years fell, by the earthquake or by neglect, and lay as heaps for some of these years.
FALLS = (((250, 480), (240, 1500), 0.6), ((820, 1120), (60, 700), 0.5), ((1755, 1800), (5, 25), 0.5))
# The feet of the walls that were dug out, in metres, and the square metres of a room.
FEET, ROOM = (0.6, 1.9), 38
# Farms on the plain and the hills: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-200, 60, 250, 420), 90, (0, 3)), ((600, 800, 900, 1100), 40, (1, 4)), ((1350, 1650, 1950, 2000), 110, (2, 6)))


def towns(geography: dict, features: list, closed: dict[str, BaseGeometry], seed: int = 788) -> list[Building]:
    """Every quarter of every age, with the heaps they left. `closed` has the ground without houses of each age."""
    jobs, styles = [], {e["name"]: e["style"] for e in geography["towns"]}
    for age in dict.fromkeys(e["age"] for e in geography["towns"]):
        entries = [e for e in geography["towns"] if e["age"] == age]
        found = quarters(entries, lot=LOT)
        for quarter in found:
            # What stands today does not end with the last year of its levels.
            if quarter.years[-1] == place.NOW:
                quarter.years[-1] = STANDING
        ground = closed[age]
        if age == "idriss":
            ground = ground.union(lanes(features, shapely.union_all([q.area for q in found]), half=1.5))
        for quarter, entry in zip(found, entries, strict=True):
            if "dug" not in entry:
                quarter.area = rough(quarter.area, 5, 90)
            jobs.append((quarter, ground))
    SHARED.update(jobs=jobs, styles=styles, here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [b for i in range(len(jobs)) for b in done[i]]
    houses = [replace(b, end=place.NOW) if b.end > THIS_YEAR else b for b in houses if b.start <= THIS_YEAR]
    return [*houses, *heaps(houses)]


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, closed = SHARED["jobs"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        block, gap = (1500, 1.5) if style == "zerhoun" else (1300, 3.2) if style == "walila" else (2400, 3.4)
        return laid_out([quarter], closed, [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=1000, block=block, gap=gap)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "mauretanian":
        # Rooms of mud brick on a foot of stone around a yard, under flat roofs of earth.
        return Building(courtyard(shape, 3.8) if throw < 0.5 else shape, "mudbrick", rng.uniform(2.9, 4.3), start, end, seed=seed)
    if style in ("insula", "rich"):
        # The first Roman houses still had flat roofs. Tiles came with the municipium. Half were of one storey, some with a loft or flat above.
        height = rng.uniform(3.6, 5.2) if rng.random() < 0.6 else rng.uniform(6, 7.6)
        if start < 60 or (style == "insula" and throw < 0.25):
            return Building(shape, "mudbrick", min(height, 4.6), start, end, seed=seed)
        return roofed(Building(courtyard(shape, 4.6) if style == "rich" or throw > 0.7 else shape, "domus", height, start, end, seed=seed), 0.34)
    if style == "walila":
        # Long low houses of one or two rooms with walls of reused stone and rammed earth under a roof of reeds and clay, around open yards.
        ring = shape.minimum_rotated_rectangle
        corners = np.array(ring.exterior.coords)[:4]
        a, b = corners[1] - corners[0], corners[2] - corners[1]
        long = a if np.hypot(*a) > np.hypot(*b) else b
        wide = min(np.hypot(*a), np.hypot(*b))
        middle = shape.centroid
        turn = float(np.degrees(np.arctan2(long[0], long[1])))
        own = place.rectangle(middle.x, middle.y, min(wide * 0.85, rng.uniform(4.6, 5.8)), min(np.hypot(*long) * 0.92, rng.uniform(8, 13)), turn)
        return Building(shapely.geometry.polygon.orient(own), "mudbrick" if throw < 0.93 else "adobe", rng.uniform(2.6, 3.6), start, end, seed=seed)
    # Moulay Idriss: houses of stone and rammed earth, whitewashed or left ochre, wall to wall up the hill, higher in our time.
    late = end > 1950
    height = (1 + int(throw < 0.72) + int(late and throw < 0.22)) * 3.1 + rng.uniform(0.3, 0.9)
    white = rng.random() < (0.72 if late else 0.5)
    return Building(courtyard(shape, 3.4) if rng.random() < 0.3 else shape, "adobe" if white else "mudbrick", height, start, end, seed=seed)


def heaps(houses: list[Building]) -> list[Building]:
    """What was left of the houses that fell, until a new house took the place."""
    tree = shapely.STRtree([b.shape for b in houses])
    out = []
    for i, b in enumerate(houses):
        fall = next((f for f in FALLS if f[0][0] <= b.end <= f[0][1]), None)
        rng = np.random.default_rng(b.seed)
        if fall is None or rng.random() > fall[2]:
            continue
        end = b.end + int(rng.integers(*fall[1]))
        after = [houses[j].start for j in tree.query(b.shape, predicate="intersects") if j != i and houses[j].start >= b.end - 2]
        end = min([end, *after])
        if end - b.end >= 5:
            middle = b.shape.centroid
            shape = shapely.affinity.scale(shapely.Polygon(b.shape.exterior), *rng.uniform(0.3, 0.75, 2), origin=middle)
            out.append(Building(shapely.geometry.polygon.orient(shape), "ruin", rng.uniform(0.35, 1.2), b.end, end, seed=b.seed, paved=False))
    return out


def laid_open(geography: dict, closed: BaseGeometry, seed: int = 1915) -> list[Building]:
    """The feet of the walls in the blocks that were dug, room by room, from the year of the dig."""
    rng, out = np.random.default_rng(seed), []
    for entry in geography["towns"]:
        if "dug" not in entry:
            continue
        for room in lots(place.area(entry["area"]).difference(closed), block=700, lot=ROOM, gap=0.1, rng=rng):
            if rng.random() < 0.12:
                continue
            inner = shapely.set_precision(room.buffer(-0.38, join_style="mitre"), 0.01)
            if inner.geom_type != "Polygon" or inner.area < 3:
                continue
            walls = shapely.geometry.polygon.orient(shapely.Polygon(room.exterior, [inner.exterior.coords]))
            out.append(Building(walls, "roofless", rng.uniform(*FEET), place.year(entry["dug"]) + int(rng.integers(0, 9)), place.NOW, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1600) -> list[Building]:
    """The villages on the slopes of the Zerhoun and the plain, with ragged edges."""
    rng, entries = np.random.default_rng(seed), []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.6, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(20).buffer(-20)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring, 15, 90), years, np.array([share for _, share in entry["levels"]], float), 210))

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return Building(courtyard(shape, 3.6) if rng.random() < 0.5 else shape, "mudbrick", rng.uniform(2.8, 4.2), start, end, seed=int(rng.integers(1, 32000)))

    return on_land(laid_out(entries, closed, [], build, turns=(1755, 1912), rng=rng, lot=1000, block=1500), dry)


def farms(land: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 57) -> list[Building]:
    """Farms with oil presses of the Roman time, and the small hamlets of later ones."""
    return hamlets(land, near, dry, seed, HAMLETS)
