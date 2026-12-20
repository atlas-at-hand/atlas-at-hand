"""Trees of Hillerød: the old forests, the woods planted after the forest law of 1805, the castle's gardens and the hedges of the fields.

The old forests (`forests` in content/hillerod/geography.yaml) were the kings' hunting grounds and stand in every age,
over today's woods inside them. Today's other woods stood in the Middle Ages too and were felled, each in a year of its
own between 1400 and 1790 (FELLING), since Denmark had cut most of its forest by 1800; they were planted again between
1810 and 1960, after the forest law of 1805. Woods drawn by hand that are gone, felled for fields (`felled`), stand until
their year. A garden's `open` strip along its axis has no trees in the years it was kept. No tree stands where water was
in its time.

With `woods` (city/trees.py) the forests and woods are closed stands of beech and oak with some birch at their edges and
spruce from the 19th century (DANISH), and parks, hedges and groves are single trees of the same mix.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import dice
from atlas.derivations.city.trees import DANISH, Planting, Woods, scatter
from atlas.derivations.st_petersburg.trees import on_land
from atlas.derivations.st_petersburg.waters import Dry

# Beech and oak are drawn round, and spruce, fir and pine, planted from the 19th century, as narrow cones and pines.
OLD = {"round": 0.92, "cypress": 0.04, "pine": 0.04}
PLANTED = {"round": 0.55, "cypress": 0.3, "pine": 0.15}
# The woods before the 19th century, of beech and oak with some birch.
WILD = {"round": 0.92, "birch": 0.08}
# Square metres per tree in a forest, near the middle and beyond it: thinner far out, where the trees are seen from high up.
FOREST = (250, 330)
PLANTING = (1810, 1960)
FELLING = (1400, 1790)
# The fields of a village that the felled woods leave clear: those that reach within so many of its radii of its middle.
CLEARED = 2.2


def plant(green: list, avenues: list, geography: dict, water: shapely.Geometry, buildings: list[Building], dry: Dry,
          fields: list[shapely.Polygon], landmarks: shapely.Geometry, woods: Woods | None = None) -> np.ndarray:
    """All the trees, and with `woods` the closed woods as its stands. The felled woods leave clear today's fields near the
    villages and the landmarks, so their edges follow the fields' and are not round."""
    trees, closed = Planting(water, buildings, seed=1805), woods
    rng, add = trees.rng, trees.add
    old = [(prep(f["shape"] if "shape" in f else place.area(f["area"])), place.year(f["from"]), place.year(f["to"])) for f in geography["forests"]]
    gardens = prep(shapely.union_all([place.area(g["area"]) for g in geography["gardens"]] or [shapely.Polygon()]))
    for shape, dense in green:
        middle = shape.representative_point()
        if gardens.contains(middle):
            continue
        forest = next(((start, end) for area, start, end in old if area.contains(middle)), None)
        wooded = dense <= 230
        near = float(np.hypot(middle.x, middle.y)) < 4000
        own = dice(f"{middle.x:.0f},{middle.y:.0f}")
        if forest is None:
            start = int(own.integers(*PLANTING)) if wooded else 1880
            end, kinds = place.NOW, PLANTED if wooded else OLD
        else:
            (start, end), kinds = forest, OLD
        spread = FOREST[0 if near else 1] if wooded else dense
        felled = int(own.integers(*FELLING)) if forest is None and wooded else None
        if wooded and closed is not None:
            closed.close(trees, shape, DANISH, start, end)
            if felled is not None:
                closed.close(trees, shape, WILD, -1100, felled)
            continue
        if closed is not None:
            kinds = DANISH
        for x, y in scatter(shape, int(shape.area / spread), rng):
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            add(x, y, rng.uniform(16, 28) if kind != "round" else rng.uniform(14, 26), kind, start + int(rng.integers(0, 15)), end)
            if felled is not None:
                add(x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), rng.uniform(14, 26), "round", -1100, felled + int(rng.integers(-20, 20)))
    # Woods that are gone: the forest that covered much of the land before the villages cleared it, but not their fields
    # near the villages or the ground around the abbeys and churches.
    near = shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * CLEARED) for v in geography["villages"]] + [landmarks.buffer(350)])
    tree = shapely.STRtree(fields)
    cleared = shapely.union_all([*(fields[i] for i in tree.query(near, predicate="intersects")), landmarks.buffer(60)]).buffer(1)
    for wood in geography["felled"]:
        shape, last = place.area(wood["area"]).difference(cleared), place.year(wood["to"])
        if closed is not None:
            closed.close(trees, shape, WILD, -1100, last)
            continue
        for x, y in scatter(shape, int(shape.area / FOREST[1]), rng):
            add(x, y, rng.uniform(12, 24), "round", -1100, last + int(rng.integers(-60, 60)))
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape = place.area(garden["area"])
        first, last = place.year(garden["from"]), place.year(garden["to"])
        kept = garden.get("open")
        strip = prep(place.line(kept["along"]).buffer(kept["width"] / 2)) if kept else None
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            if strip is not None and strip.contains(shapely.Point(x, y)):
                # Grown over between the years it was kept open.
                (_, closed), (opened, _) = [(place.year(a), place.year(b)) for a, b in kept["years"]][:2]
                add(x, y, rng.uniform(7, 16), "round", closed + int(rng.integers(5, 30)), opened)
                continue
            add(x, y, rng.uniform(7, 18), "round", first + int(rng.integers(0, 15)), min(last + int(rng.integers(0, 30)), place.NOW))
    # Groves and hedges between the fields.
    trees.country(5000, OLD if closed is None else DANISH)
    return on_land(trees.all(), dry)
