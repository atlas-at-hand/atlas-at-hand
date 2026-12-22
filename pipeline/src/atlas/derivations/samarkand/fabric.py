"""The houses of Samarkand before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Houses of rammed earth and mud brick with flat roofs of earth, around a yard, stand on Afrasiab until 1220, in the
suburbs below it, and in the city inside Timur's wall, between today's lanes where the city has them. In the quarters
(mahallas) of the city they stand wall to wall in blocks between the lanes, turned inwards around their courts, and
whole patches of a quarter fill or empty together, those by the bazaars and the lanes first. Gardens and orchards take
more and more of the lots away from the bazaars, so that the town thins out towards its walls. The
Russian town has houses of brick under iron roofs in gardens along its avenues. Villages of houses along lanes, each
with a walled garden, and farms lie among the orchards of the oasis. Each quarter of the old city has its pool, and
Kok Saray lies half in ruins in the 18th century.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import hamlets, lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.city.trees import scatter
from atlas.derivations.common import SHARED, worker_count

# Alexander, the Arabs, the Mongols, Timur, the Shaybanids, the empty years of the 18th century and the Russians:
# houses changed with each.
TURNS = (-329, 712, 1220, 1370, 1500, 1720, 1868)
LOT = 300
WALLED = {"Afrasiab", "Kok Saray", "Old city"}
# The bazaars, from the Registan by Timur's street to the Siab bazaar, and on Afrasiab from the citadel to the south
# gate: houses stood closest along them, and gardens took more of the lots away from them.
SPINES = (((39.6550, 66.9760), (39.6612, 66.9800)), ((39.6745, 66.9850), (39.6640, 66.9880)))
# Metres between the points of the field that decides where gardens lie, so that they come in patches, and over how many
# metres from the bazaar more and more lots are gardens, up to the share in the second number.
PATCH, OPEN = 240.0, (900.0, 0.4)
# Quarters of courtyard houses wall to wall.
QUARTERS = ("old",)
# Square metres of a block between the lanes before an alley this many metres wide cuts it, and the half width of today's
# lanes in the quarters.
BLOCK, ALLEY, LANE = 1600, 2.4, 1.6
# Metres across a patch of a quarter that fills or empties together, and from a lane within which lots fill first.
FILL, NEAR = 110.0, 9.0
# The pools (hauz) of the quarters of the old city: metres between them, and the years in which the first were dug and
# the last were filled. Each quarter had one, with trees around it. Their places and years are estimates.
POOLS, DUG, FILLED = 230.0, (1380, 1600), (1925, 1940)
# The walls around the village gardens are lower than this, in metres.
GARDEN_WALL = 2.5
# Groups of farm houses among the orchards: from and until when, how many groups, and how many houses in each.
HAMLETS = (((-500, 0, 1220, 1225), 120, (2, 5)), ((700, 1100, 1220, 1260), 140, (2, 6)), ((1300, 1600, 1720, 1960), 180, (2, 7)),
           ((1760, 1880, 1950, 2000), 160, (2, 7)))


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, seed: int = 1370) -> tuple[list[Building], list[Building]]:
    """Every town and quarter of the geography, and the lots that were gardens instead. `closed` is ground without houses in every age."""
    entries = geography["towns"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    walled = WALLED | {entry["name"] for entry in entries if entry.get("walled")}
    found = quarters(entries, lot=LOT)
    for quarter in found:
        # Inside walls the edge is the wall's. Outside them the quarters fray into the orchards.
        quarter.area = rough(quarter.area, 10 if quarter.name in walled else 60, 160 if quarter.name in walled else 320)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "old"])
    # Today's roundabouts and the paths around today's flower beds are new, and no lane of the old city ran in a ring.
    alleys = lanes([f for f in features if not _ring(f)], old, half=LANE)
    near = alleys.buffer(NEAR, quad_segs=2)
    shapely.prepare(near)
    spines = _spines(geography)
    closed = shapely.union_all([closed, alleys, lanes(features, shapely.union_all([q.area for q in found if styles[q.name] == "russian"]), half=6)])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    # Each quarter is laid out by a worker of its own, with a seed of its own, the largest first.
    SHARED.update(found=found, closed=closed, gardens=geography["gardens"], build=build, here=place.here(), styles=styles, near=near, spines=spines,
                  turns=tuple(geography.get("turns", TURNS)))
    order = sorted(range(len(found)), key=lambda i: -found[i].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses = on_land([house for i in range(len(found)) for house in done[i]], dry)
    garden = Gardens(geography).of(houses)
    return [h for h, g in zip(houses, garden, strict=True) if not g], [h for h, g in zip(houses, garden, strict=True) if g]


def _spines(geography: dict) -> BaseGeometry:
    """The bazaar streets: a city that uses this module has its own as `spines` in its geography."""
    return shapely.union_all([shapely.LineString([place.spot(p) for p in spine]) for spine in geography.get("spines", SPINES)])


def _ring(feature) -> bool:
    """Whether a way is a roundabout, or a path that runs round in a ring."""
    tags = feature.tags
    return tags.get("junction") in ("roundabout", "circular") or (
        tags.get("highway") in ("footway", "path", "service", "pedestrian") and feature.shape.geom_type == "LineString" and feature.shape.is_closed)


def _quarter(i: int, seed: int) -> list[Building]:
    quarter = SHARED["found"][i]
    with place.visit(SHARED["here"]):
        if SHARED["styles"][quarter.name] in QUARTERS:
            return laid_out([quarter], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=SHARED["turns"],
                            rng=np.random.default_rng(seed), lot=380, block=BLOCK, gap=ALLEY, ranks=ranks)
        return laid_out([SHARED["found"][i]], SHARED["closed"], SHARED["gardens"], SHARED["build"], turns=SHARED["turns"],
                        rng=np.random.default_rng(seed), lot=380, block=2400)


def _smooth(seed: int, size: float):
    """A field of numbers between 0 and 1 over the city, which changes smoothly over about `size` metres."""
    grid = np.random.default_rng(seed).random((int(2 * place.HALF / size) + 3,) * 2)

    def at(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        gx, gy = (np.asarray(x, float) + place.HALF) / size, (np.asarray(y, float) + place.HALF) / size
        i, j = np.clip(gx.astype(int), 0, len(grid) - 2), np.clip(gy.astype(int), 0, len(grid) - 2)
        fx, fy = np.clip(gx - i, 0, 1), np.clip(gy - j, 0, 1)
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        return grid[i, j] * (1 - fx) * (1 - fy) + grid[i + 1, j] * fx * (1 - fy) + grid[i, j + 1] * (1 - fx) * fy + grid[i + 1, j + 1] * fx * fy

    return at


FILLS = _smooth(1405, FILL)


def ranks(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
    """The order in which the lots of a quarter fill: by the bazaars and today's lanes first, and in patches."""
    at = np.array([p.representative_point().coords[0] for p in pieces]).reshape(-1, 2)
    if not len(at):
        return np.zeros(0)
    far = shapely.distance(SHARED["spines"], shapely.points(at))
    near = shapely.contains_xy(SHARED["near"], at[:, 0], at[:, 1])
    patch = np.argsort(np.argsort(FILLS(*at.T))) / len(at)
    score = 0.4 * far / max(far.max(), 1.0) + 0.5 * patch + 0.1 * rng.random(len(at)) - 0.1 * near
    return (np.argsort(np.argsort(score)) + 0.5) / len(at)


class Gardens:
    """Which lots were gardens and orchards instead of houses.

    Where they lay is a guess. A smooth random field, the same in every age, decides: few near the bazaars, more and
    more away from them, so that each town thins out towards its walls. In the Russian town every lot has a garden
    around its house, so none is left out there.
    """

    def __init__(self, geography: dict, seed: int = 1404):
        self.spines = _spines(geography)
        self.old = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] in ("old", "sogdian")])
        shapely.prepare([self.spines, self.old])
        self.grid = np.random.default_rng(seed).random((int(2 * place.HALF / PATCH) + 2,) * 2)

    def field(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        fx, fy = (x + place.HALF) / PATCH, (y + place.HALF) / PATCH
        i, j = np.clip(fx.astype(int), 0, len(self.grid) - 2), np.clip(fy.astype(int), 0, len(self.grid) - 2)
        u, v = fx - i, fy - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        g = self.grid
        smooth = (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v
        # A little chance of each lot's own, the same in every age, so that the edge of a garden is ragged.
        jitter = (np.sin(np.round(x) * 12.9898 + np.round(y) * 78.233) * 43758.5453) % 1 - 0.5
        return smooth + 0.16 * jitter

    def of(self, houses: list[Building]) -> np.ndarray:
        if not houses:
            return np.zeros(0, bool)
        x, y = np.array([b.shape.centroid.coords[0] for b in houses]).T
        points = shapely.points(x, y)
        reach, most = OPEN
        share = np.clip((shapely.distance(self.spines, points) - 120) / reach, 0, 1) * most * shapely.contains(self.old, points)
        late = np.array([b.start >= 1900 for b in houses])
        return (self.field(x, y) < share) & ~late


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "sogdian" or start < 712:
        # Houses of rammed earth and mud brick of two floors, flat roofed, many around a yard, as dug on Afrasiab.
        return Building(courtyard(shape, 4.5) if throw < 0.45 else shape, "rammed" if rng.random() < 0.55 else "mudbrick", rng.uniform(4.5, 8.5), start, end, seed=seed)
    if style == "palace":
        # Halls and courts of the palace and the household, of fired brick, many faced with tiles.
        return Building(courtyard(shape, 7) if throw < 0.6 else shape, "baghdadi", rng.uniform(6, 10), start, end, seed=seed)
    if style == "russian":
        # A house of one floor, of fired brick under an iron roof, in its garden.
        small = shapely.affinity.scale(shape, 0.62, 0.62)
        return roofed(Building(small, "pastel" if rng.random() < 0.75 else "khedival", rng.uniform(4.2, 6.5), start, end, seed=seed, paved=False), 0.35)
    if style == "village":
        return Building(courtyard(shape, 4) if throw < 0.35 else shape, "mudbrick", rng.uniform(3, 4.8), start, end, seed=seed, paved=False)
    # The houses of the city: mud brick on a frame of timber, wall to wall, blind to the lane and turned inwards around a
    # court, with flat roofs of earth. The rich had rooms of fired brick with painted ceilings.
    kind = "mudbrick" if rng.random() < (0.85 if start < 1400 else 0.75) else "baghdadi"
    return Building(courtyard(shape, 4.4) if throw < 0.8 else shape, kind, rng.uniform(3.8, 6.5), start, end, seed=seed)


@dataclass
class Village:
    """The houses of the villages, the low walls of their gardens, and the gardens with their years, for the trees."""
    houses: list[Building]
    walls: list[Building]
    gardens: list[tuple[shapely.Polygon, int, int]]


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1300) -> Village:
    """The villages of the oasis: houses side by side along a few winding lanes, each with a walled garden behind it.

    A village fills from its middle outwards, as the share of its lots in geography.yaml grows, and empties from its edge.
    """
    rng = np.random.default_rng(seed)
    out = Village([], [], [])
    shapely.prepare(closed)
    for entry in geography["villages"]:
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        # Each village a little fuller or emptier than the others.
        shares = np.array([share for _, share in entry["levels"]], float) * rng.uniform(0.8, 1.15)
        quarter = Quarter(entry["name"], shapely.Polygon(), years, shares, 0)
        centre, reach = np.array(place.spot(entry["at"])), entry["radius"]
        lots = [lot for lane in _lanes(centre, reach, rng) for lot in _plots(lane, centre, reach, rng)]
        taken: list[shapely.Polygon] = []
        kept = []
        for (house_shape, garden), _, _ in sorted(lots, key=lambda lot: lot[2]):
            whole = house_shape.union(garden)
            if closed.intersects(whole) or max(np.abs(whole.bounds)) > place.HALF * 0.97:
                continue
            # Where two lanes meet, the plot that fills first keeps its place.
            if taken and shapely.intersects(np.array(taken, dtype=object), whole).any():
                continue
            taken.append(whole.buffer(-0.3))
            kept.append((house_shape, garden))
        # The plots fill in their order from the middle, so that the village is full at its largest share.
        for i, (house_shape, garden) in enumerate(kept):
            rank = ((i + 0.5) / len(kept)) ** 1.4 * shares.max() * 0.98
            for first, last in quarter.spans(rank, rng):
                built = house("village", house_shape, first, last, rng)
                built.paved = True
                out.houses.append(built)
                ring = garden.difference(garden.buffer(-0.7))
                if ring.geom_type == "Polygon":
                    out.walls.append(Building(ring, "mudbrick", rng.uniform(1.8, GARDEN_WALL - 0.1), first + int(rng.integers(0, 10)), last, seed=int(rng.integers(1, 32000)), paved=False))
                out.gardens.append((garden.buffer(-2), first + 5, last))
    out.houses, out.walls = on_land(out.houses, dry), on_land(out.walls, dry)
    return out


def _lanes(centre: np.ndarray, reach: float, rng: np.random.Generator) -> list[shapely.LineString]:
    """A winding main lane through the village and a few side lanes off it."""
    turn = rng.uniform(0, np.pi)
    along = np.array([np.cos(turn), np.sin(turn)])
    across = np.array([-along[1], along[0]])
    steps = np.linspace(-0.95, 0.95, 7) * reach
    main = shapely.LineString([centre + along * t + across * rng.normal(0, 18) for t in steps])
    lanes = [main]
    for _ in range(int(rng.integers(3, 7))):
        at = main.interpolate(rng.uniform(0.15, 0.85), normalized=True)
        side = rng.choice([-1, 1])
        bend = np.radians(rng.normal(0, 15))
        way = across * side * np.cos(bend) + along * np.sin(bend)
        length = reach * rng.uniform(0.4, 0.8)
        lanes.append(shapely.LineString([np.array(at.coords[0]) + way * t + along * rng.normal(0, 8) for t in np.linspace(6, length, 4)]))
    return lanes


def _plots(lane: shapely.LineString, centre: np.ndarray, reach: float, rng: np.random.Generator):
    """Plots on both sides of a lane: a house by the lane and its garden behind, and the plot's rank, lowest in the middle."""
    at = rng.uniform(2, 10)
    while at < lane.length - 8:
        front = rng.uniform(15, 23)
        p, q = lane.interpolate(at + front / 2), lane.interpolate(min(at + front / 2 + 1, lane.length))
        d = np.array([q.x - p.x, q.y - p.y])
        d /= max(np.hypot(*d), 1e-9)
        facing = np.degrees(np.arctan2(d[0], d[1]))
        for side in (-1, 1):
            normal = np.array([d[1], -d[0]]) * side
            deep, yard = rng.uniform(11, 16), rng.uniform(18, 40)
            base = np.array([p.x, p.y]) + normal * 5
            house_at = base + normal * deep / 2
            garden_at = base + normal * (deep + 0.6 + yard / 2)
            shape = shapely.geometry.polygon.orient(place.rectangle(*house_at, front - 1.5, deep, facing + 90 * side - 90 + rng.normal(0, 2)))
            garden = shapely.geometry.polygon.orient(place.rectangle(*garden_at, front - 1, yard, facing + 90 * side - 90))
            rank = 0.8 * min(1.0, np.hypot(*(house_at - centre)) / reach) + 0.2 * rng.random()
            yield (shape, garden), front, rank
        at += front + rng.uniform(0, 3)


def farms(valley: BaseGeometry, near: BaseGeometry, dry: Dry, seed: int = 13) -> list[Building]:
    """Small groups of mud houses among the orchards."""
    return hamlets(valley, near, dry, seed, HAMLETS)



def ruins(geography: dict, houses: list[Building], dry: Dry, seed: int = 1720) -> list[Building]:
    """Stubs of fallen walls of rammed earth on the ground of a town in its `ruins` years, where no house stands."""
    rng = np.random.default_rng(seed)
    out = []
    for town in geography["towns"]:
        if "ruins" not in town:
            continue
        first, last = (place.year(y) for y in town["ruins"])
        area = place.area(town["area"]).buffer(-12)
        standing = [h.shape for h in houses if h.start < last and h.end > first and area.intersects(h.shape)]
        near = shapely.STRtree(standing) if standing else None
        for x, y in scatter(area, int(area.area / 420), rng):
            turn = 2 + 90 * int(rng.integers(0, 2)) + rng.normal(0, 4)
            shape = place.rectangle(x, y, rng.uniform(1.2, 2.2), rng.uniform(5, 22), turn)
            if rng.random() < 0.35:
                arm = rng.uniform(4, 12)
                shape = shape.union(place.rectangle(x + np.cos(np.radians(turn)) * arm / 2, y - np.sin(np.radians(turn)) * arm / 2, arm, 1.6, turn))
            if near is not None and len(near.query(shape, predicate="intersects")):
                continue
            shape = shapely.geometry.polygon.orient(shape.simplify(0.1))
            if shape.geom_type != "Polygon":
                continue
            out.append(Building(shape, "rammed", rng.uniform(0.8, 3.2), first + int(rng.integers(0, 30)), last - int(rng.integers(0, 15)), seed=int(rng.integers(1, 32000))))
    return on_land(out, dry)


def pools(geography: dict, free: BaseGeometry, seed: int = 1404) -> tuple[list[tuple], list[tuple]]:
    """The pools of the old city's quarters, as (x, y, side, first, last), and the elms and mulberries around them, as trees.

    Another city can say in its geography how far apart its `pools` lay (`every`) and between which years they were `dug` and `filled`."""
    own = geography.get("pools", {})
    every, dug, filled = own.get("every", POOLS), own.get("dug", DUG), own.get("filled", FILLED)
    rng = np.random.default_rng(seed)
    old = place.area(next(t["area"] for t in geography["towns"] if t["name"] == "Old city")).buffer(-40)
    shapely.prepare(free)
    x0, y0, x1, y1 = old.bounds
    found, trees = [], []
    for gx in np.arange(x0, x1, every):
        for gy in np.arange(y0, y1, every):
            x, y = gx + rng.uniform(0, every), gy + rng.uniform(0, every)
            side = rng.uniform(16, 24)
            if not old.contains(shapely.Point(x, y)) or not free.contains(shapely.Point(x, y).buffer(side / 2 + 8)):
                continue
            first, last = int(rng.integers(*dug)), int(rng.integers(*filled))
            found.append((x, y, side, first, last))
            for a in np.linspace(0, 2 * np.pi, int(rng.integers(5, 10)), endpoint=False) + rng.uniform(0, 1):
                reach = side / 2 + rng.uniform(3, 5)
                trees.append((x + np.cos(a) * reach, y + np.sin(a) * reach, rng.uniform(11, 17), "round", first + int(rng.integers(5, 30)), last + int(rng.integers(0, 40))))
    return found, trees
