"""Trees of Madrid: the holm oaks and stone pines of the Casa de Campo and El Pardo, the royal gardens, today's parks,
the avenues, the poplars and willows along the Manzanares, and the holm oaks, olives and pines of the country around."""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.madrid import waters as rivers
from atlas.derivations.madrid.fabric import lanes, opened
from atlas.importers.osm import Feature

# Holm oaks are round and low; the woods of the Casa de Campo and El Pardo have stone pines among them.
WOODS = {"round": 0.7, "pine": 0.3}
PARKS = {"round": 0.7, "pine": 0.2, "cypress": 0.1}
COUNTRY = {"round": 0.55, "olive": 0.25, "pine": 0.15, "cypress": 0.05}


def plant(green: list, features: list[Feature], geography: dict, waters, buildings: list[Building], standing: list[Building], avenues: list) -> np.ndarray:
    trees = Planting(waters.before(waters.years[0]).union(waters.today), buildings, seed=1632)
    rng, add = trees.rng, trees.add
    named = {f.id: place.plane(f.shape) for f in features if f.id in {p["osm"] for p in geography["parks"]} and f.shape.geom_type.endswith("Polygon")}
    known = [(named[p["osm"]], place.year(p["from"]), p.get("wild", False)) for p in geography["parks"] if p["osm"] in named]
    for shape, _, _ in known:
        shapely.prepare(shape)
    spots = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    near = cKDTree(spots)
    for shape, dense in green:
        at = shape.representative_point()
        found = next(((first, wild) for whole, first, wild in known if whole.contains(at)), None)
        if found is None:
            # A park of today is as old as the houses around it.
            _, close = near.query(at.coords[0], k=12)
            first, wild = int(np.quantile(starts[close], 0.6)), False
        else:
            first, wild = found
        woods = wild or dense >= 230
        kinds = WOODS if woods else PARKS
        far = float(np.hypot(at.x, at.y)) > 6000
        for x, y in scatter(shape, int(shape.area / (dense * (2.0 if far else 1.0) * (1.3 if wild else 1.0))), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            tall = rng.uniform(12, 20) if kind == "pine" else rng.uniform(6, 10) if wild else rng.uniform(8, 16)
            add(x, y, tall, kind, (place.here().first if wild else first + int(rng.integers(0, 15))), place.NOW)
    trees.avenues(avenues)
    banks(trees, waters)
    gardens(trees, geography, features)
    trees.country(3200, COUNTRY)
    return trees.all()


def banks(trees: Planting, waters) -> None:
    """Poplars, elms and willows along the Manzanares: along its wider bed until its walls, and along the walls since."""
    rng = trees.rng
    old = waters.before(rivers.CHANNELLED)
    lines = [(line, 1, rivers.CHANNELLED) for line in shapely.get_parts(shapely.boundary(old)) if line.length > 600]
    lines += [(line, rivers.CHANNELLED + 15, place.NOW) for line in shapely.get_parts(shapely.boundary(waters.today)) if line.length > 600]
    for line, start, end in lines:
        for at in np.arange(rng.uniform(0, 10), line.length, 10.0):
            if rng.random() < 0.4:
                continue
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            side = rng.choice([-1, 1]) * rng.uniform(4, 12)
            kind = "cypress" if rng.random() < 0.3 else "round"
            trees.add(p.x - dy / norm * side, p.y + dx / norm * side, rng.uniform(9, 18), kind, start + int(rng.integers(0, 30)), min(end, place.NOW))


def gardens(trees: Planting, geography: dict, features: list[Feature]) -> None:
    """Fruit trees, vines on arbours and cypresses in the kitchen gardens and orchards behind the houses of the old town,
    fewer around the Plaza Mayor and more towards the walls, from the time each quarter was settled until the 19th century,
    when houses took most of the gardens. Each stands only while no house needs its place."""
    rng = trees.rng
    middle = place.spot([40.4155, -3.7074])
    kinds = {"round": 0.6, "olive": 0.25, "cypress": 0.15}
    whole = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    streets = lanes(features, whole, shapely.union_all([shape for _, shape in opened(geography)])).buffer(2)
    taken = shapely.Polygon()
    for town in geography["towns"]:
        area = place.area(town["area"]).difference(taken).difference(streets)
        taken = taken.union(place.area(town["area"]))
        first = place.year(town["levels"][0][0])
        for x, y in scatter(area, int(area.area / 160), rng):
            out = float(np.hypot(x - middle[0], y - middle[1]))
            if rng.random() > 0.15 + 0.85 * min(1.0, out / 900):
                continue
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            start = first + int(rng.integers(20, 120))
            trees.add(x, y, rng.uniform(4.5, 8.5) if kind != "cypress" else rng.uniform(8, 12), kind, start, int(rng.integers(1800, 1890)))
