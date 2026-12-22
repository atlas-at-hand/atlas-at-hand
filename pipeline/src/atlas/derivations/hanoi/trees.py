"""Trees of Hanoi: the bamboo hedges and the gardens of the villages, the trees on Cổ Loa's ramparts, the avenues of the
French quarter, and today's parks. Round crowns stand for bamboo, fruit trees and banyans, palms for the areca and
coconut palms of the gardens. Where each stands is drawn by chance, so no single tree is evidence of one."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

GARDENS = {"round": 0.65, "palm": 0.35}
PARKS = {"round": 0.85, "palm": 0.15}
# Far from the middle the parks get fewer trees, to keep the files small.
THIN = ((4000, 1.6), (7000, 3.0), (10000, 5.0))

# Trees among the halls of the court are planted again every this many years.
GROVE_AGE = 80
# No tree is planted after this year.
TODAY = 2020


def plant(green: list, avenues: list, geography: dict, water: BaseGeometry, buildings: list[Building], villages: list[tuple[dict, BaseGeometry]]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1010)
    rng = trees.rng
    for shape, dense in green:
        away = float(np.hypot(*shape.centroid.coords[0]))
        dense = dense * 1.4 * max([1.0, *(factor for far, factor in THIN if away > far)])
        for x, y in scatter(shape, int(shape.area / dense), rng):
            kind = rng.choice(list(PARKS), p=list(PARKS.values()))
            trees.add(x, y, rng.uniform(8, 16), kind, 1958, place.NOW)
    trees.avenues(avenues)
    for grove in geography["groves"]:
        # Halls came and went among them, so each tree is planted again in each age, and stands while no hall needs its place.
        shape, first, last = place.area(grove["area"]), place.year(grove["from"]), place.year(grove["to"])
        # The last trees of a grove that is still there stand until today.
        ages = [(start, min(start + GROVE_AGE, last)) for start in range(first, min(last, TODAY), GROVE_AGE)]
        if last > TODAY:
            ages[-1] = (ages[-1][0], last)
        for x, y in scatter(shape, int(shape.area / grove["spread"]), rng):
            height = rng.uniform(8, 18)
            for start, end in ages:
                trees.add(x, y, height, "round", start + int(rng.integers(0, 15)), end)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            trees.add(x, y, rng.uniform(8, 18), "round", first + int(rng.integers(0, 15)), last)
    for entry, ring in villages:
        first, last = place.year(entry["levels"][0][0]), place.year(entry["levels"][-1][0])
        last = place.NOW if last >= 1990 else last + int(rng.integers(0, 10))
        # A hedge of bamboo around the village, thick and a little outside its houses.
        edge = ring.buffer(4).exterior if ring.geom_type == "Polygon" else shapely.union_all([p.buffer(4).exterior for p in shapely.get_parts(ring)])
        for at in np.arange(0, edge.length, 5.5):
            p = edge.interpolate(at)
            trees.add(p.x + rng.normal(0, 1.5), p.y + rng.normal(0, 1.5), rng.uniform(7, 11), "round", first + int(rng.integers(0, 30)), last)
        # Fruit trees and areca palms in the gardens.
        for x, y in scatter(ring, int(ring.area / 260), rng):
            kind = rng.choice(list(GARDENS), p=list(GARDENS.values()))
            trees.add(x, y, rng.uniform(7, 12) if kind == "palm" else rng.uniform(5, 10), kind, first + int(rng.integers(0, 40)), last)
    # Trees and bamboo grow on Cổ Loa's ramparts.
    for wall in geography["walls"]:
        if not wall["name"].endswith("of Cổ Loa"):
            continue
        line = place.line(wall["points"])
        for at in np.arange(0, line.length, 11.0):
            p = line.interpolate(at)
            trees.add(p.x + rng.normal(0, 4), p.y + rng.normal(0, 4), rng.uniform(7, 13), "round", int(rng.integers(-100, 600)), place.NOW)
    return trees.all()
