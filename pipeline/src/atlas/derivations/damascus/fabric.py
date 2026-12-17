"""The houses of Damascus before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The walled city keeps the grid of the Hellenistic and Roman town under the lanes of later centuries, so its lots lie
between today's lanes. Its houses turn inwards around courts. The quarters outside the walls, the villages of the
Ghouta and the farms among the orchards are laid out by rule inside outlines drawn by hand, as many in each century as
a quarter is thought to have had.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets, lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count

# The Abbasid conquest, Timur's sack, the Ottoman conquest and the riots of 1860: houses changed with each.
TURNS = (750, 1401, 1516, 1860)
LOT = 260
WALLED = {"Hariqa", "Christian quarter", "Early town", "Walled city"}
# Over how many metres inside the edge of the old town gardens take more and more of the lots, how many they take at
# the edge outside the walls and inside them, how wide a patch of gardens is, and how near a road out of town keeps its houses.
EDGE = 320.0
OPEN = (0.8, 0.45)
PATCH = 230.0
ROADSIDE = 30.0
ROADS = {"trunk", "primary", "secondary"}
# The share of lots that were gardens along the roads out of town.
ALONG = 0.45
# Groups of farm houses among the orchards: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-900, -300, 0, 400), 160, (2, 6)), ((300, 900, 1300, 1500), 200, (2, 7)), ((1300, 1700, 1950, 2000), 260, (2, 8)))


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, green: list[BaseGeometry], seed: int = 661) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age, and `green` is today's parks."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # Inside the walls the edge is the wall's. Outside them quarters fray into the orchards.
        if quarter.name in WALLED:
            quarter.area = rough(quarter.area, 10, 160)
        elif styles[quarter.name] == "road":
            quarter.area = rough(quarter.area, 30, 220)
        elif styles[quarter.name] not in ("modern",):
            quarter.area = rough(quarter.area, 80, 350)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "old"])
    closed = shapely.union_all([closed, lanes(features, old), lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "modern"]), half=5)])
    # Today's outlines miss some old houses. Where none is mapped, an older one stays.
    open_now = shapely.union_all([*green, lanes(features, old, {"tertiary", "secondary", "primary", "trunk"}, 8)])
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style = styles[quarter.name]
        if style == "old" and end >= quarter.years[-1] and quarter.shares[-1] > 0 and not open_now.intersects(shape):
            end = place.NOW
        return house(style, shape, start, end, rng)

    # Each quarter is laid out by a worker of its own, with a seed of its own, the largest first.
    SHARED.update(found=found, closed=closed, gardens=geography["gardens"], build=build, here=place.here())
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    fray = Fray(geography, features)
    houses = [house for i in range(len(found)) for house in done[i]]
    gardens = fray.gardens(houses)
    return on_land([house for house, garden in zip(houses, gardens, strict=True) if not garden or house.start >= LATE], dry)


# Houses from this year on are those of the growing modern city, which the gardens do not thin.
LATE = 1900


class Fray:
    """Gardens and orchards between the houses towards the edge of the old town, so that it thins out into the Ghouta.

    Where they lay is a guess. A smooth random field, the same in every age, decides which lots were gardens: none deep
    inside the town, more and more towards its edge, and fewer along the main roads out of it, where houses stood in a
    line. Inside the walls fewer lots are gardens than outside them. Along the roads out of town (style `road`) gardens
    take a share of the lots everywhere, so that the houses stand in broken rows.
    """

    def __init__(self, geography: dict, features: list, seed: int = 1148):
        styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
        areas = [place.area(entry["area"]) for entry in geography["towns"] if styles[entry["name"]] == "old"]
        self.old = shapely.union_all(areas)
        self.edge = self.old.boundary
        self.road = shapely.union_all([place.area(entry["area"]) for entry in geography["towns"] if styles[entry["name"]] == "road"])
        self.walled = shapely.union_all([place.area(entry["area"]) for entry in geography["towns"] if entry["name"] in WALLED])
        lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in ROADS]
        near = self.old.buffer(EDGE)
        shapely.prepare(near)
        self.roads = shapely.union_all([line for line in lines if near.intersects(line)]).buffer(ROADSIDE)
        for shape in (self.old, self.edge, self.road, self.walled, self.roads):
            shapely.prepare(shape)
        self.grid = np.random.default_rng(seed).random((int(2 * place.HALF / PATCH) + 2,) * 2)

    def shares(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The share of lots that were gardens at each place."""
        points = shapely.points(x, y)
        inside = shapely.contains(self.old, points)
        deep = shapely.distance(self.edge, points)
        most = np.where(shapely.contains(self.walled, points), OPEN[1], OPEN[0])
        share = np.clip(1 - deep / EDGE, 0, 1) * most * inside
        share = np.where(~inside & shapely.contains(self.road, points), ALONG, share)
        return np.where(shapely.intersects(self.roads, points), share * 0.15, share)

    def field(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Smooth noise from 0 to 1, with a little of each lot's own so that the edge of a garden is ragged."""
        fx, fy = (x + place.HALF) / PATCH, (y + place.HALF) / PATCH
        i, j = np.clip(fx.astype(int), 0, len(self.grid) - 2), np.clip(fy.astype(int), 0, len(self.grid) - 2)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = self.grid
        smooth = (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v
        jitter = (np.sin(np.round(x) * 12.9898 + np.round(y) * 78.233) * 43758.5453) % 1 - 0.5
        return smooth + 0.16 * jitter

    def gardens(self, houses: list[Building]) -> np.ndarray:
        """True for each house whose lot was a garden."""
        if not houses:
            return np.zeros(0, bool)
        x, y = np.array([b.shape.centroid.coords[0] for b in houses]).T
        return self.field(x, y) < self.shares(x, y)


def _quarter(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        return laid_out([SHARED["found"][i]], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=TURNS,
                        rng=np.random.default_rng(seed), lot=380, block=2400)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # A tomb in a walled yard.
        return Building(courtyard(shape, 3.5) if throw < 0.5 else shape, "mudbrick", rng.uniform(2.6, 4.5), start, end, seed=seed, paved=False)
    if style == "modern":
        # Villas of stone in gardens and the first blocks of flats, in the quarters outside the old city.
        return Building(shape, "villa" if throw < 0.45 else "khedival", rng.uniform(7, 12.5), start, end, seed=seed)
    if style == "mud":
        # The houses of the villages: mud brick on a stone footing, one storey around a yard.
        return Building(courtyard(shape, 3.6) if throw < 0.35 else shape, "mudbrick", rng.uniform(3, 5.5), start, end, seed=seed)
    if start < 300:
        # Aramaean, Hellenistic and Roman houses around a court, of mud brick on stone.
        return Building(courtyard(shape, 4) if throw < 0.6 else shape, "courtyard" if rng.random() < 0.6 else "mudbrick", rng.uniform(3.5, 7), start, end, seed=seed)
    if start < 1150:
        return Building(courtyard(shape, 4.5) if throw < 0.6 else shape, "mudbrick", rng.uniform(4, 8), start, end, seed=seed)
    # The houses of medieval and Ottoman Damascus: blank walls on the lane, a court with a fountain and trees inside,
    # and an upper storey of timber and mud brick that juts over the lane.
    return Building(courtyard(shape, 4.5) if throw < 0.65 else shape, "bayed" if rng.random() < 0.7 else "mudbrick", rng.uniform(5.5, 9.5), start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """The villages of the Ghouta, each longer one way than the other and with a ragged edge."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        ring = rough(ring.buffer(40).buffer(-40), 30, 110)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 200))
    build = lambda _, shape, start, end, rng: house("mud", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(750, 1401, 1860), rng=rng, lot=430, block=1500), dry)


def farms(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 12) -> list[Building]:
    """Small groups of mud houses among the orchards."""
    return hamlets(valley, near, dry, seed, HAMLETS)
