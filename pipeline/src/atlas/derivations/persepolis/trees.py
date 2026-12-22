"""Trees around Persepolis: orchards of the plain, rows along its rivers and canals, the parks of the kings, the park of 1971, and pistachios and
almonds on the hills.

Tablets from the terrace list fruit trees planted by the hundreds at places nearby. Nobody knows where each stood, so orchards are laid out by
chance on plots of the plain, as Samarkand's are, and a tree lasts until a house reaches it. The years of the groups on the hills are guesses.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry
from atlas.derivations.samarkand import trees as samarkand

# Groups of low trees and bushes on the hills.
GROUPS = 2600


def plant(green: list, geography: dict, plain: BaseGeometry, waters, buildings: list[Building], canals: list[BaseGeometry], avenues: list,
          yards: list[tuple], heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1971)
    rng = trees.rng
    trees.parks(green, {"round": 0.55, "pine": 0.3, "cypress": 0.15})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = garden.get("trees", {"round": 0.7, "cypress": 0.3})
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            trees.add(x, y, rng.uniform(11, 18) if kind == "cypress" else rng.uniform(6, 12), kind, first + int(rng.integers(0, max(1, min(20, (last - first) // 3)))), last)
    rows(trees, geography)
    samarkand.along(trees, canals, plain, buildings)
    samarkand.orchards(trees, plain, buildings, place.spot(geography["middle"]))
    for shape, first, last in yards:
        for x, y in scatter(shape, int(np.clip(shape.area / 130, 2, 5)), rng):
            trees.add(x, y, rng.uniform(5, 10), "cypress" if rng.random() < 0.15 else "round", first + int(rng.integers(0, 10)), last)
    hills(trees, plain, heights)
    return dry(trees.all(), waters)


def rows(trees: Planting, geography: dict) -> None:
    """Rows of planes and cypresses along the hand-drawn streets, in metres left (less than 0) and right of the middle, as long as the street was used."""
    rng = trees.rng
    for street in geography["streets"]:
        line, first, last = place.line(street["points"]), place.year(street["from"]), place.year(street["to"])
        for offset in street.get("trees", []):
            for at in np.cumsum(rng.uniform(8, 12, int(line.length / 10))):
                if at + 1 < line.length:
                    p, q = line.interpolate(at), line.interpolate(at + 1)
                    trees.add(p.x - (q.y - p.y) * offset, p.y + (q.x - p.x) * offset, rng.uniform(12, 20), "round" if rng.random() < 0.6 else "cypress",
                              first + int(rng.integers(3, 15)), last)


def hills(trees: Planting, plain: BaseGeometry, heights) -> None:
    """Wild pistachios, almonds and oaks on the slopes, open woods at first and few since people cut them for fuel and timber."""
    rng = trees.rng
    for x, y in rng.uniform(-place.HALF * 0.98, place.HALF * 0.98, (GROUPS, 2)):
        if shapely.contains_xy(plain, x, y) or rng.random() < (float(heights.at(x, y)[0]) - 1650) / 900:
            continue
        first = place.here().first
        end = int(rng.integers(-3500, 600)) if rng.random() < 0.6 else int(rng.integers(1200, 1950)) if rng.random() < 0.7 else place.NOW
        for dx, dy in rng.normal(0, 32, (int(rng.integers(3, 9)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(2.5, 6), "round", first, end)
