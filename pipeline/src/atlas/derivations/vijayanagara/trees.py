"""Trees and boulders of Vijayanagara: palms and orchards in the watered valleys, gardens between the houses, thorn on the
hills and over the ruins, and the granite boulders that lie everywhere.

Domingo Paes writes of mangoes, areca palms, jack trees, limes and oranges below the Muslim quarter, of a palm grove by the palace,
and of trees in the gardens of the houses. Nobody mapped a tree before our time, so all are laid out by chance. The boulders are as old as the
hills. They are drawn like trees, and lie where OpenStreetMap has bare rock and on the steep slopes of the granite hills,
one by one by chance: none stands for a certain rock.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry
from atlas.importers.osm import Feature

BOULDER = TREES["boulder"]
# Square metres for each boulder on the rock that the map has, near the city and farther out, and tries on slopes.
ROCK, FAR_ROCK, SLOPES = 85, 330, 210_000
# Slopes from the first of these steepnesses on carry boulders, and all of them from the second on.
STEEP = (0.12, 0.42)
# South of this line the hills are of other rock, without boulders.
GRANITE = -6900.0
NEAR = 6500.0
# Fruit trees and palms of the watered valley, square metres each.
GROVES = 420


def plant(green: list, waters, buildings: list[Building], standing: list[Building], geography: dict, features: list[Feature], open_land: list, canals: list[dict], heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1509)
    rng, first = trees.rng, place.here().first
    farmland = shapely.union_all(open_land)
    ways = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 2) for s in geography["streets"]] + [shapely.LineString(c["points"]).buffer(c["width"] / 2 + 1) for c in canals])
    _boulders(trees, features, farmland, ways, heights)
    # Thorn and low trees on the hills: cut for fuel while the city stood, grown back over the ruins since.
    for shape, _ in green:
        near = float(np.hypot(shape.centroid.x - 3200, shape.centroid.y - 1900)) < NEAR
        for x, y in scatter(shape, int(shape.area / (1400 if near else 3200)), rng):
            size = rng.uniform(2.5, 6)
            kind = "olive" if rng.random() < 0.6 else "round"
            if rng.random() < 0.45:
                trees.add(x, y, size, kind, first, place.NOW)
            else:
                trees.add(x, y, size, kind, first, int(rng.integers(1340, 1450)))
                trees.add(x, y, size, kind, int(rng.integers(1580, 1750)), place.NOW)
    # Groves in the watered valleys: areca and coconut palms, mangoes and limes, and bananas today, drawn small.
    for field in geography["fields"]:
        if "irrigated" not in field["name"] and "valley" not in field["name"] and "Anegundi" not in field["name"] and "Hampi" not in field["name"]:
            continue
        start = place.year(field["from"])
        shape = place.area(field["area"]).difference(ways)
        middles = scatter(shape, int(shape.area / 26_000) + 1, rng)
        count = int(shape.area / GROVES * 0.55)
        for x, y in middles[rng.integers(0, len(middles), count)] + rng.normal(0, 38, (count, 2)):
            if not shape.contains(shapely.Point(x, y)):
                continue
            palm = rng.random() < 0.55
            a = start + int(rng.integers(0, 80))
            b = place.NOW if rng.random() < 0.6 else int(rng.integers(1570, 1900))
            trees.add(x, y, rng.uniform(8, 15) if palm else rng.uniform(4, 8), "palm" if palm else "round", a, b)
    # Trees in the gardens of the city, gone some time after its people. Thorn grew over the empty lots until our time.
    for town in geography["towns"]:
        shape = place.area(town["area"]).difference(ways)
        levels = [(place.year(y), share) for y, share in town["levels"]]
        start, last = levels[0][0], levels[-1][0]
        for x, y in scatter(shape, int(shape.area / 620), rng):
            palm = rng.random() < 0.3
            trees.add(x, y, rng.uniform(7, 13) if palm else rng.uniform(4, 10), "palm" if palm else "round", start + int(rng.integers(0, 90)), last + int(rng.integers(0, 40)))
        if last < 1700:
            for x, y in scatter(shape, int(shape.area / 900), rng):
                trees.add(x, y, rng.uniform(2, 5), "olive" if rng.random() < 0.6 else "round", int(rng.integers(1580, 1700)), int(rng.integers(1880, 2000)))
    # The open plain: a tree here and there, and along the canals.
    for x, y in rng.uniform(-place.HALF, place.HALF, (16_000, 2)):
        a = first if rng.random() < 0.4 else int(rng.integers(first, 1900))
        trees.add(x, y, rng.uniform(4, 10), "round" if rng.random() < 0.75 else "olive", a, place.NOW if rng.random() < 0.6 else int(rng.integers(max(a + 40, 1400), 2000)))
    for canal in canals:
        line = shapely.LineString(canal["points"])
        for at in np.arange(10, line.length, 34.0):
            p = line.interpolate(at + rng.uniform(-9, 9))
            palm = rng.random() < 0.5
            side = rng.uniform(6, 14, 2) * rng.choice([-1, 1], 2)
            trees.add(p.x + side[0], p.y + side[1], rng.uniform(8, 15) if palm else rng.uniform(5, 9), "palm" if palm else "round", canal["from"] + int(rng.integers(5, 90)), place.NOW)
    # Neem, tamarind and coconut by today's houses.
    for b in standing:
        if rng.random() < 0.3:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 17)
            palm = rng.random() < 0.35
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(8, 14) if palm else rng.uniform(5, 10), "palm" if palm else "round", max(b.start - 20, 1900), place.NOW)
    return dry(trees.all(), waters)


def _boulders(trees: Planting, features: list[Feature], farmland: BaseGeometry, ways: BaseGeometry, heights) -> None:
    rng, first = trees.rng, place.here().first
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rock = [shapely.make_valid(place.plane(f.shape)).intersection(window) for f in features
            if (f.tags.get("natural") or "") in ("bare_rock", "rock", "rock;scrub") and f.shape.geom_type.endswith("Polygon")]
    spots = []
    for shape in rock:
        near = shape.distance(shapely.Point(3200, 1900)) < NEAR
        spots.append(scatter(shape, int(shape.area / (ROCK if near else FAR_ROCK)), rng))
    # More tries near the city than in the far hills.
    tries = np.vstack([rng.uniform(-place.HALF, place.HALF, (SLOPES // 2, 2)), rng.uniform((-2500, -3500), (7500, 7000), (SLOPES // 2, 2))])
    tries = tries[tries[:, 1] > GRANITE]
    x, y = tries.T
    step = 15.0
    slope = np.hypot((heights.at(x + step, y) - heights.at(x - step, y)) / (2 * step), (heights.at(x, y + step) - heights.at(x, y - step)) / (2 * step))
    spots.append(tries[rng.random(len(tries)) < np.clip((slope - STEEP[0]) / (STEEP[1] - STEEP[0]), 0, 1)])
    places = np.vstack([s for s in spots if len(s)])
    closed = farmland.buffer(-6).union(ways)
    shapely.prepare(closed)
    places = places[~shapely.contains_xy(closed, places[:, 0], places[:, 1])]
    for bx, by in places:
        size = float(np.clip(rng.lognormal(1.15, 0.5), 1.4, 11))
        trees.add(bx, by, size, "boulder", first, place.NOW)
