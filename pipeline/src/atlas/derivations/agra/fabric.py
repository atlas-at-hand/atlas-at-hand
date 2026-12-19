"""The houses of Agra's towns and villages before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The houses look like Delhi's of the same times (delhi/fabric.py). In the old city the lanes of today are older than
its houses, so lots lie between them.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.delhi.fabric import _blob, house
from atlas.importers.osm import Feature

# The Lodis make Agra their capital, Babur comes, Akbar moves the city to the west bank, the court leaves for Delhi,
# the British take Agra, and the uprising.
TURNS = (1505, 1526, 1558, 1648, 1803, 1857)
LOT = 240
# The walls keep these to their own ground.
WALLED = {"Agra Fort", "Badalgarh"}
# Villages within this many metres of the river of the time are as old as the first farmers. The others began later.
OLD_BANK = 1500
# Today's main roads, which mostly follow the old roads to the gates.
MAIN = {"trunk", "primary", "secondary", "tertiary"}
# Metres: how far a town reaches along a road beyond its drawn outline, how wide the strip of houses along a road and
# along the bank is, how deep the edge in which houses stand only along roads, and how deep inside a town it is full.
REACH, ROADSIDE, BANK, EDGE, DEEP = 380.0, 120.0, 260.0, 150.0, 650.0
# Square metres of town for each patch of open ground, a garden, a tank or a field, inside it.
OPEN_EVERY = 140_000


def ways(features: list[Feature], geography: dict) -> BaseGeometry:
    """The roads that towns grew along: the old high roads of the geography and today's main roads, most of which follow older ones."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = [place.plane(f.shape) for f in features if f.tags.get("highway") in MAIN and f.shape.geom_type == "LineString"]
    lines += [place.line(s["points"]) for s in geography["streets"]]
    return shapely.union_all(lines).intersection(window).simplify(8)


def ragged(area: BaseGeometry, ways: BaseGeometry, bank: BaseGeometry, rng: np.random.Generator) -> BaseGeometry:
    """A town's ground as it grew: a core, and arms along the roads and the river bank that reach beyond the drawn outline,
    with fields, gardens and tanks cut into its edge and open ground between its quarters."""
    reach = area.buffer(REACH)
    arms = shapely.union_all([ways.intersection(reach).buffer(ROADSIDE), bank.intersection(reach)])
    shape = shapely.union_all([area.buffer(-EDGE), arms.intersection(reach)])
    shape = rough(rough(shape, 70, 520), 28, 170)
    holes = []
    for _ in range(int(area.area / OPEN_EVERY)):
        x0, y0, x1, y1 = area.bounds
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if area.contains(shapely.Point(x, y)):
            holes.append(_blob(x, y, rng.uniform(50, 170), rng))
    return shapely.make_valid(shape.difference(shapely.union_all(holes)) if holes else shape)


def thinned(ways: BaseGeometry, shore: BaseGeometry) -> Callable:
    """Lots fill first along the roads and the river and deep inside a town, and thin out towards its edge."""
    def ranks(quarter: Quarter, pieces: list, rng: np.random.Generator) -> np.ndarray:
        if not pieces:
            return np.array([])
        middles = shapely.centroid(np.array(pieces, dtype=object))
        near = shapely.union_all([ways.intersection(quarter.area.buffer(300)), shore.intersection(quarter.area.buffer(300))])
        inner = shapely.distance(middles, quarter.area.boundary)
        along = shapely.distance(middles, near) if not near.is_empty else np.full(len(pieces), 1e9)
        full = np.clip(0.15 + inner / DEEP, 0.15, 1.0)
        full = np.maximum(full, np.where(along < 70, 0.95, np.where(along < 160, 0.7, 0)))
        return 1 - (1 - rng.random(len(pieces))) * full
    return ranks


def towns(geography: dict, features, roads: BaseGeometry, dry: Dry, closed: BaseGeometry, seed: int = 1558) -> list[Building]:
    """Every town and quarter of the geography. `roads` are those of ways(), `closed` is ground without houses in every age."""
    rng = np.random.default_rng(seed)
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    # The bank of the fuller river, where the mansions and gardens lay.
    river = dry.waters.ages[0][1]
    bank = river.buffer(BANK).difference(river)
    # Each place belongs to the first town that holds it, as in quarters(), and never to the fort.
    taken = shapely.union_all([q.area for q in found if q.name in WALLED])
    for quarter in found:
        if quarter.name not in WALLED and styles[quarter.name] != "colonial":
            quarter.area = ragged(quarter.area, roads, bank, rng).difference(taken)
        taken = taken.union(quarter.area)
    old = [q for q in found if styles[q.name] == "mughal" and q.name not in WALLED]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    walled = [q for q in found if q.name in WALLED or styles[q.name] == "colonial"]
    grown = [q for q in found if q not in walled]
    houses = laid_out(walled, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=430, block=2600)
    houses += laid_out(grown, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=430, block=2600, ranks=thinned(roads, river.boundary))
    return on_land(houses, dry)


def levels(near_river: bool, rng: np.random.Generator) -> list[tuple[int, float]]:
    """How full a village was through time: those by the river from the first farmers on, the others from a later century.

    Today's houses, which satellites date, take over from about 1980.
    """
    if near_river:
        growing = int(rng.integers(-900, 0))
        return [(-1000, 0.15), (growing, 0.25), (500, 0.3), (1500, 0.4), (1800, 0.45), (1975, 0.5), (1990, 0.0)]
    first = int(rng.integers(300, 1750))
    return [(first, 0.0), (first + 40, 0.3), (max(first + 80, 1800), 0.4), (1975, 0.5), (1990, 0.0)]


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1505) -> list[Building]:
    """The villages of the plain, each a core and often a hamlet or two."""
    rng = np.random.default_rng(seed)
    wet = dry.waters.ages[0][1]
    entries = []
    for i, entry in enumerate(geography["villages"]):
        x, y = place.spot(entry["at"])
        size = entry["radius"] * float(np.clip(rng.lognormal(0, 0.3), 0.55, 1.6))
        near = wet.distance(shapely.Point(x, y)) < OLD_BANK
        steps = levels(near, rng)
        years = np.array([year for year, _ in steps])
        shares = np.array([share for _, share in steps], float) * rng.uniform(0.75, 1.1)
        name = entry.get("name", f"village {i}")
        cores = [(x, y, size)]
        for _ in range(int(rng.choice([0, 1, 1, 2]))):
            turn, away = rng.uniform(0, 2 * np.pi), size * rng.uniform(1.4, 2.2)
            cores.append((x + np.cos(turn) * away, y + np.sin(turn) * away, size * rng.uniform(0.3, 0.5)))
        for part, (cx, cy, reach) in enumerate(cores):
            entries.append(Quarter(f"{name} {part}" if part else name, _blob(cx, cy, reach, rng), years, shares, 170))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(1526, 1857), rng=rng, lot=430, block=1500), dry)
