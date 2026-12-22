"""Trees of Havana: the forest that the shipyard and the sugar mills felled, royal palms and ceibas over the country, the
laurels of the Prado and of Vedado's streets, the yards of its villas, and today's parks."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Laurels, ceibas, mahoganies and other broad trees, royal palms, and casuarinas (drawn as pines) by the sea.
PARKS = {"round": 0.72, "palm": 0.24, "pine": 0.04}
FOREST = {"round": 0.8, "palm": 0.2}
COUNTRY = {"round": 0.45, "palm": 0.55}
# The forest around the bay was felled between these years, for ships, for houses and for the boilers of the sugar mills.
FELLED = (1560, 1800)
YARD = 300


def plant(green: list, avenues: list, gardens: list[dict], shaded: list, water, buildings: list[Building], *, forest: int = 5200, close: int = 9000, country: int = 3000) -> np.ndarray:
    """`gardens` have their `shape`, and `shaded` are areas whose yards got trees, each with the years between which they were planted."""
    trees = Planting(water, buildings, seed=FELLED[0])
    rng = trees.rng
    trees.parks(green, PARKS)
    trees.avenues(avenues)
    for garden in gardens:
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(garden["shape"], int(garden["shape"].area / garden.get("spread", 160)), rng):
            kind = garden.get("trees") or str(rng.choice(list(PARKS), p=list(PARKS.values())))
            trees.add(x, y, rng.uniform(7, 14), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 15)), place.NOW))
    for shape, first, last in shaded:
        for x, y in scatter(shape, int(shape.area / YARD), rng):
            trees.add(x, y, rng.uniform(6, 13), "round" if rng.random() < 0.75 else "palm", int(rng.integers(first, last)), place.NOW)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups(trees, window, forest, FOREST, 26, lambda: (-1100, int(rng.triangular(FELLED[0], 1680, FELLED[1]))))
    # Forest stood close around the bay until the town and its shipyard took it first.
    near = shapely.Point(place.spot([23.1330, -82.3600])).buffer(5200)
    groups(trees, near, close, FOREST, 26, lambda: (-1100, int(rng.triangular(FELLED[0], 1600, 1740))))
    groups(trees, window, country, COUNTRY, 40, lambda: (int(rng.integers(1500, 1750)), 1950 if rng.random() < 0.5 else place.NOW))
    return trees.all()


def groups(trees: Planting, area, count: int, kinds: dict[str, float], apart: float, years) -> None:
    """Clumps of trees over the country, each clump with its years."""
    rng, inside = trees.rng, prep(area)
    for x, y in rng.uniform(-place.HALF, place.HALF, (count, 2)):
        if not inside.contains(shapely.Point(x, y)):
            continue
        start, end = years()
        for dx, dy in rng.normal(0, apart, (int(rng.integers(5, 12)), 2)):
            trees.add(x + dx, y + dy, rng.uniform(8, 17), str(rng.choice(list(kinds), p=list(kinds.values()))), start, end)
