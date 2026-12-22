"""The houses of Antioch before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Two cities lie on each other. The Greek and Roman one keeps to a grid along the great street (alexandria/fabric.py draws such grids), and its last houses end
when the Mamluks burn the city in 1268. After that the small town of Antakya grows, whose lanes are those of today's old town. Earthquakes and wars leave heaps
of stone and clay until a new house or a garden takes the lot.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.alexandria.fabric import Grid
from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# Rome, the earthquakes of 115 and 526, Shapur, Khosrow, the Arabs, Byzantium, the crusaders, the earthquakes of 1170, 1822 and 1872, and Baybars: houses
# changed with each.
TURNS = (-64, 115, 260, 526, 540, 638, 969, 1098, 1170, 1268, 1516, 1822, 1872)
# The years after which the ruins of the houses lay about, and for how long.
FALLS = {115: (2, 14), 260: (4, 30), 526: (2, 12), 540: (20, 160), 1268: (20, 140), 1822: (1, 6), 1872: (1, 7)}
LOT = 330
# Groups of farm houses in the plain: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-250, 100, 500, 640), 150, (1, 5)), ((900, 1100, 1240, 1300), 60, (1, 5)), ((1500, 1800, 1950, 2000), 120, (2, 6)))


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, seed: int = 300) -> list[Building]:
    """Every quarter of every age, and the heaps they left. `closed` is ground without houses in every age."""
    entries = geography["towns"]
    ancient = [e for e in entries if e["layer"] == "ancient"]
    found = [*quarters(ancient, lot=LOT), *quarters([e for e in entries if e["layer"] == "later"], lot=LOT)]
    styles = {e["name"]: e["style"] for e in entries}
    grids = {name: Grid({"main": geography[name]["width"], **geography[name]}).streets() for name in ("grid", "island_grid")}
    by_name = {e["name"]: e for e in entries}
    later = shapely.union_all([place.area(e["area"]) for e in entries if e["layer"] == "later"])
    paths = lanes(features, later)
    ground = []
    for quarter in found:
        entry = by_name[quarter.name]
        quarter.slack = 2 if entry["layer"] == "ancient" else 5
        if "grid" in entry:
            quarter.area = quarter.area.difference(grids[entry["grid"]])
        elif entry["layer"] == "ancient":
            quarter.area = rough(quarter.area, 16, 170)
        else:
            quarter.area = rough(quarter.area, 14, 160)
        ground.append(paths if entry["layer"] == "later" else shapely.Polygon())
    SHARED.update(found=found, closed=[closed.union(extra) for extra in ground], styles=styles, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = [house for i in range(len(found)) for house in done[i]]
    return on_land([*houses, *heaps(houses)], dry)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter = SHARED["found"][i]
        style = SHARED["styles"][quarter.name]
        build = lambda _, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        # The blocks of the grid are far larger than those between lanes.
        return laid_out([quarter], SHARED["closed"][i], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=max(LOT, quarter.lot),
                        block=2600 if style == "city" else 1900, gap=2.5)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "old" or start >= 1268:
        # The houses of Antakya: blank walls on the lane, rooms around a paved court, under low roofs of red tiles.
        kind = "bayed" if throw < 0.6 else "mudbrick"
        return roofed(Building(courtyard(shape, 4.2) if rng.random() < 0.6 else shape, kind, rng.uniform(4, 7.5), start, end, seed=seed), 0.3)
    if style == "villa":
        return roofed(Building(courtyard(shape, 8), "domus", rng.uniform(4.5, 7), start, end, seed=seed, paved=False), 0.3)
    if start < -60:
        # Greek houses around a court, of mud brick on stone, under tiles.
        return roofed(Building(courtyard(shape, 5) if throw < 0.7 else shape, "adobe" if rng.random() < 0.7 else "mudbrick", rng.uniform(3.6, 6.5), start, end, seed=seed), 0.32)
    if start < 540:
        if style == "city" and throw < 0.2:
            # Rented houses of three and four floors. The rhetor Libanius writes of houses of three.
            return roofed(Building(shape, "insula", rng.uniform(9, 13), start, end, seed=seed), 0.32)
        return roofed(Building(courtyard(shape, 5.5) if throw < 0.75 else shape, "domus", rng.uniform(4.2, 8), start, end, seed=seed), 0.32)
    if start < 1090:
        return roofed(Building(courtyard(shape, 4.6) if throw < 0.5 else shape, "byzantine" if rng.random() < 0.5 else "mudbrick", rng.uniform(3.8, 7.5), start, end, seed=seed), 0.32)
    return roofed(Building(courtyard(shape, 4.6) if throw < 0.4 else shape, "medieval" if rng.random() < 0.5 else "mudbrick", rng.uniform(4, 8.5), start, end, seed=seed), 0.34)


def heaps(houses: list[Building], falls: dict[int, tuple[int, int]] = FALLS) -> list[Building]:
    """What was left of the houses that an earthquake or an army ended, until a new house took the lot. `falls` are the years of a city, as FALLS."""
    later: dict[tuple[int, int], list[int]] = {}
    for b in houses:
        later.setdefault(_lot(b), []).append(b.start)
    out = []
    for b in houses:
        fall = next((year for year in falls if year - 2 <= b.end <= year + 5 and b.start < year - 2), None)
        if fall is None:
            continue
        rng = np.random.default_rng(b.seed)
        end = min([b.end + int(rng.integers(*falls[fall])), *(s for s in later[_lot(b)] if s > b.end)])
        if end - b.end >= 1:
            out.append(Building(shapely.Polygon(b.shape.exterior), "adobe", rng.uniform(0.7, 2.1), b.end, end, seed=b.seed, paved=False))
    return out


def _lot(b: Building) -> tuple[int, int]:
    middle = b.shape.centroid
    return round(middle.x), round(middle.y)


def antigonia(geography: dict, dry: Dry, seed: int = 307) -> list[Building]:
    """The town before Antioch, on a grid of its own, at the one place of several that the map shows."""
    entry = geography["antigonia"]
    shape = place.area(entry["area"])
    middle = shape.centroid
    lon, lat = place.to_globe(middle.x, middle.y)
    grid = Grid({**entry, "at": [lat, lon], "main": 14, "rows": [-15, 15], "columns": [-32, 32]})
    years = np.array([place.year(y) for y, _ in entry["levels"]])
    found = Quarter("Antigonia", shape.difference(grid.streets()), years, np.array([s for _, s in entry["levels"]], float), 330, 1)
    build = lambda _, shape, start, end, rng: house("city", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out([found], shapely.Polygon(), [], build, turns=(), rng=np.random.default_rng(seed), lot=LOT, block=2600, gap=3), dry)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring.buffer(40).buffer(-40), 25, 110), years, np.array([share for _, share in entry["levels"]], float), 220))
    build = lambda _, shape, start, end, rng: farm(shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(540, 1268, 1872), rng=rng, lot=480, block=1800), dry)


def farm(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    return roofed(Building(courtyard(shape, 3.8) if rng.random() < 0.3 else shape, "mudbrick" if rng.random() < 0.7 else "farm", rng.uniform(3, 5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.3)
