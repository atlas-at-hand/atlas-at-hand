"""The houses of Varanasi and the villages around it before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The lanes of the old city are older than its houses, so lots lie between them. Houses of the 18th and 19th centuries
were tall and of stone near the river, and lower away from it.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.agra.fabric import ragged, thinned
from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.delhi.fabric import _blob
from atlas.importers.osm import Feature

# Bricks replace mud at Rajghat, the Guptas, the raid of 1194, Akbar's temples, the Maratha century, and the great
# rebuilding after 1857.
TURNS = (-400, 350, 1194, 1585, 1735, 1857)
LOT = 190
# The city was of mud and wood before this year, and brick came in the centuries after it.
BRICK = -400
# The tall stone houses along the river began with the Marathas.
STONE = 1700
# Villages within this many metres of the river are as old as the first farmers. The others began later.
OLD_BANK = 1800
# Metres from the river within which houses are tall.
RIVERSIDE = 420.0
# These keep to their own walls or lines.
KEPT = {"palace", "monastery", "colonial"}


def house(style: str, shape: shapely.Polygon, start: int, end: int, near: bool, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "colonial":
        # Bungalows in their compounds, low and white, with a few offices of two floors.
        return Building(shape, "villa" if throw < 0.8 else "khedival", rng.uniform(5.5, 8) if throw < 0.8 else rng.uniform(9, 12), start, end, seed=seed, paved=False)
    if style == "monastery":
        return Building(courtyard(shape, 5), "bayed" if start > 300 else "mudbrick", rng.uniform(4, 8), start, end, seed=seed)
    if style == "palace":
        return Building(courtyard(shape, 6) if throw < 0.7 else shape, "bayed", rng.uniform(6, 11), start, end, seed=seed)
    if style == "village" or start < BRICK:
        return Building(courtyard(shape, 4) if throw < 0.3 else shape, "mudbrick", rng.uniform(3, 5.2), start, end, seed=seed)
    if start < STONE:
        # Brick and mud of one or two floors, and more of brick by the river.
        brick = rng.random() < (0.6 if near else 0.35)
        return Building(courtyard(shape, 4.5) if throw < 0.4 else shape, "bayed" if brick else "mudbrick", rng.uniform(3.5, 8) * (1.2 if near else 1.0), start, end, seed=seed)
    tall = rng.uniform(10, 18) if near else rng.uniform(6.5, 12)
    return Building(courtyard(shape, 4) if throw < 0.35 else shape, "bayed" if rng.random() < (0.95 if near else 0.75) else "mudbrick", tall, start, end, seed=seed)


def towns(geography: dict, features: list[Feature], roads: BaseGeometry, river: BaseGeometry, dry: Dry, closed: BaseGeometry, seed: int = 1194) -> list[Building]:
    """Every town and quarter of the geography. `roads` are those of agra.fabric.ways(), and `closed` is ground without
    houses in every age."""
    rng = np.random.default_rng(seed)
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    bank = river.buffer(260).difference(river)
    taken = shapely.union_all([q.area for q in found if styles[q.name] in KEPT])
    for quarter in found:
        if styles[quarter.name] not in KEPT:
            quarter.area = ragged(quarter.area, roads, bank, rng).difference(taken)
        elif styles[quarter.name] == "colonial":
            quarter.area = rough(quarter.area, 22, 180)
        taken = taken.union(quarter.area)
    old = shapely.union_all([q.area for q in found if styles[q.name] == "city"])
    closed = shapely.union_all([closed, lanes(features, old)])
    riverside = river.buffer(RIVERSIDE)
    shapely.prepare(riverside)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, riverside.contains(shape.centroid), rng)

    kept = [q for q in found if styles[q.name] in KEPT]
    grown = [q for q in found if styles[q.name] not in KEPT]
    houses = laid_out(kept, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=430, block=2600)
    houses += laid_out(grown, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=430, block=2200, gap=4, ranks=thinned(roads, river.boundary))
    return on_land(houses, dry)


def levels(near_river: bool, rng: np.random.Generator) -> list[tuple[int, float]]:
    """How full a village was through time: those by the river from the first farmers on, the others from a later century.

    Today's houses, which satellites date, take over from about 1980.
    """
    if near_river:
        growing = int(rng.integers(-800, 0))
        return [(-1022, 0.0), (-1004, 0.35), (growing, 0.4), (500, 0.4), (1500, 0.45), (1800, 0.5), (1975, 0.5), (1990, 0.0)]
    first = int(rng.integers(-400, 1700))
    return [(first, 0.0), (first + 40, 0.3), (max(first + 80, 1800), 0.45), (1975, 0.5), (1990, 0.0)]


def villages(geography: dict, river: BaseGeometry, dry: Dry, closed: BaseGeometry, seed: int = 635) -> list[Building]:
    """The villages of the plain, each a core and often a hamlet or two. Those with `from` began in that year."""
    rng = np.random.default_rng(seed)
    entries = []
    for i, entry in enumerate(geography["villages"]):
        x, y = place.spot(entry["at"])
        size = entry["radius"] * float(np.clip(rng.lognormal(0, 0.3), 0.55, 1.6))
        steps = levels("from" in entry or river.distance(shapely.Point(x, y)) < OLD_BANK, rng)
        years = np.array([year for year, _ in steps])
        shares = np.array([share for _, share in steps], float) * rng.uniform(0.75, 1.1)
        name = entry.get("name", f"village {i}")
        cores = [(x, y, size)]
        for _ in range(int(rng.choice([0, 1, 1, 2]))):
            turn, away = rng.uniform(0, 2 * np.pi), size * rng.uniform(1.4, 2.2)
            cores.append((x + np.cos(turn) * away, y + np.sin(turn) * away, size * rng.uniform(0.3, 0.5)))
        for part, (cx, cy, reach) in enumerate(cores):
            entries.append(Quarter(f"{name} {part}" if part else name, _blob(cx, cy, reach, rng), years, shares, 170))

    def build(_: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house("village", shape, start, end, False, rng)

    return on_land(laid_out(entries, closed, [], build, turns=(1194, 1857), rng=rng, lot=430, block=1500), dry)
