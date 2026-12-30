"""Trees of Beijing: willows, locusts and poplars, the cypresses and pines of the altars and temples, and today's parks."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Round ones are locusts, willows, elms and poplars. The altars and the palace gardens are planted with cypresses and pines.
PARKS = {"round": 0.72, "pine": 0.28}
ALTARS = {"round": 0.35, "pine": 0.65}
COUNTRY = {"round": 0.9, "pine": 0.1}


def plant(green: list, avenues: list, geography: dict, water, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1420)
    rng = trees.rng
    # Fewer trees than the parks have, to keep the files small.
    trees.parks([(shape, dense * 1.8) for shape, dense in green], PARKS)
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        kinds = ALTARS if "Temple" in garden["name"] or "Altar" in garden["name"] or garden["name"] == "Jingshan" else PARKS
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            trees.add(x, y, rng.uniform(10, 18) if kind == "pine" else rng.uniform(8, 15), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    trees.country(2400, COUNTRY)
    planted = trees.all()
    # Chang'an Avenue has a row on each side and none between its carriageways, which today's roads would give it.
    avenue, square = (next(s for s in geography["squares"] if s["name"] == name) for name in ("Chang'an Avenue", "Tiananmen Square"))
    road, since = place.area(avenue["area"]), place.year(avenue["from"])
    planted[shapely.contains_xy(road, planted[:, 0], planted[:, 1]) & (planted[:, 5] > since), 5] = since
    rows = Planting(water, buildings, seed=1958)
    for at in np.arange(0, road.exterior.length, 13.0):
        edge = road.exterior.interpolate(at)
        if edge.distance(place.area(square["area"])) > 20:
            rows.add(edge.x, edge.y, rows.rng.uniform(9, 15), "round", since, place.NOW)
    return np.vstack([planted[planted[:, 5] > planted[:, 4]], rows.all()])
