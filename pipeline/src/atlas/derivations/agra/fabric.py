"""The houses of Agra's towns and villages before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The houses look like Delhi's of the same times (delhi/fabric.py). In the old city the lanes of today are older than
its houses, so lots lie between them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.delhi.fabric import _blob, house

# The Lodis make Agra their capital, Babur comes, Akbar moves the city to the west bank, the court leaves for Delhi,
# the British take Agra, and the uprising.
TURNS = (1505, 1526, 1558, 1648, 1803, 1857)
LOT = 240
# The walls keep these to their own ground.
WALLED = {"Agra Fort", "Badalgarh"}
# Towns outside walls, whose edges frayed into the fields and gardens around them.
OPEN = {"Riverfront north of the fort", "Riverfront south of the fort", "Agra on the east bank", "Sikandra", "Sadar Bazaar"}
# Villages within this many metres of the river of the time are as old as the first farmers. The others began later.
OLD_BANK = 1500


def towns(geography: dict, features, dry: Dry, closed: BaseGeometry, seed: int = 1558) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        if quarter.name in OPEN:
            quarter.area = rough(rough(quarter.area, 55, 520), 22, 180)
        elif quarter.name not in WALLED and styles[quarter.name] != "colonial":
            quarter.area = rough(quarter.area, 22, 180)
    old = [q for q in found if styles[q.name] == "mughal" and q.name not in WALLED]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600)
    return on_land(houses, dry)


def levels(near_river: bool, rng: np.random.Generator) -> list[tuple[int, float]]:
    """How full a village was through time: those by the river from the first farmers on, the others from a later century.

    Today's houses, which satellites date, take over from about 1980.
    """
    if near_river:
        first = int(rng.integers(-1000, -400))
        return [(first, 0.25), (500, 0.3), (1500, 0.4), (1800, 0.45), (1975, 0.5), (1990, 0.0)]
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
