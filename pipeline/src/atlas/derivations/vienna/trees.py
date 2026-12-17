"""Trees of Vienna: the woods of the Wienerwald and the meadow woods by the Danube, the gardens and orchards of 1829,
the palace gardens, today's parks and the avenues."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.vienna.ogd import Ogd

NORTHERN = {"round": 0.9, "pine": 0.1}
WOODS = {"Laubwald", "Mischwald", "Nadelwald"}
ORCHARDS = {"Obstgarten": 140, "Ziergarten": 260, "Park": 200}
# Gardens of palaces and monasteries that the city lists as historic, planted from about this year.
PLANTED = 1700


def plant(green: list, avenues: list, data: Ogd, geography: dict, water: shapely.Geometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1683)
    rng, add = trees.rng, trees.add
    cadastre = data.read("FRANZKATOGD")
    woods = shapely.union_all([f.shape for f in cadastre if f.tags.get("TYP") in WOODS])
    gardens = shapely.union_all([f.shape for f in data.read("HISTGARTENOGD") if f.tags.get("KATEGORIE") in ("Schloßpark", "Palaisgarten", "Klostergarten", "Landhausgarten")])
    shapely.prepare(woods)
    shapely.prepare(gardens)
    young = []
    for shape, dense in green:
        at = shape.representative_point()
        if woods.contains(at):
            for x, y in scatter(shape, int(shape.area / (dense * 1.6)), rng):
                kind = "pine" if rng.random() < 0.08 else "round"
                add(x, y, rng.uniform(12, 22), kind, -1100, place.NOW)
        elif gardens.contains(at):
            for x, y in scatter(shape, int(shape.area / dense), rng):
                add(x, y, rng.uniform(9, 18), "round", PLANTED + int(rng.integers(0, 60)), place.NOW)
        else:
            young.append((shape, dense))
    trees.parks(young, NORTHERN)
    # Woods of 1829 that are gone, and those that are older, as the forest once reached further.
    for part in place.polygons(woods):
        for x, y in scatter(part, int(part.area / 420), rng):
            add(x, y, rng.uniform(12, 20), "round", -1100, int(rng.integers(1830, 1960)))
    for f in cadastre:
        if (spread := ORCHARDS.get(f.tags.get("TYP"))) is None:
            continue
        for part in place.polygons(f.shape):
            for x, y in scatter(part, int(part.area / spread), rng):
                add(x, y, rng.uniform(4, 9), "round", int(rng.integers(1550, 1800)), int(rng.integers(1840, 1960)))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            add(x, y, rng.uniform(7, 15), "round", first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 40)), place.NOW))
    trees.country(6000, NORTHERN)
    return trees.all()
