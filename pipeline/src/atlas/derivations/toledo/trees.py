"""Trees of Toledo: today's parks, the poplars, willows and tamarisks along the Tagus, the olives, almonds and apricots
of the cigarrales on the hills south of the gorge, the avenues, and the holm oaks and olives of the country around."""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.importers.osm import Feature

PARKS = {"round": 0.6, "pine": 0.2, "cypress": 0.2}
# Holm oaks are round and low; the dry hills have olives, and pines were planted on some since the 20th century.
WOODS = {"round": 0.75, "pine": 0.25}
COUNTRY = {"round": 0.45, "olive": 0.45, "pine": 0.05, "cypress": 0.05}
ORCHARDS = {"olive": 0.5, "round": 0.4, "cypress": 0.1}


def plant(green: list, features: list[Feature], geography: dict, waters, buildings: list[Building], standing: list[Building], avenues: list) -> np.ndarray:
    trees = Planting(waters.before(waters.years[0]).union(waters.today), buildings, seed=1085)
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
        far = float(np.hypot(at.x, at.y)) > 5000
        for x, y in scatter(shape, int(shape.area / (dense * (2.0 if far else 1.0) * (1.3 if wild else 1.0))), rng):
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            tall = rng.uniform(10, 18) if kind == "pine" else rng.uniform(5, 9) if wild else rng.uniform(7, 14)
            add(x, y, tall, kind, (place.here().first if wild else first + int(rng.integers(0, 15))), place.NOW)
    trees.avenues(avenues)
    banks(trees, waters)
    orchards(trees, geography)
    trees.country(3000, COUNTRY)
    return trees.all()


def banks(trees: Planting, waters) -> None:
    """Poplars, willows and tamarisks along the Tagus, thinner in the gorge, where the banks are rock."""
    rng = trees.rng
    for line in shapely.get_parts(shapely.boundary(waters.before(waters.years[0]))):
        if line.length < 600:
            continue
        for at in np.arange(rng.uniform(0, 9), line.length, 9.0):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            gorge = np.hypot(p.x, p.y) < 1300
            if rng.random() < (0.75 if gorge else 0.35):
                continue
            dx, dy = q.x - p.x, q.y - p.y
            norm = max(float(np.hypot(dx, dy)), 1e-6)
            side = rng.choice([-1, 1]) * rng.uniform(3, 14)
            kind = "cypress" if rng.random() < 0.35 else "round"
            trees.add(p.x - dy / norm * side, p.y + dx / norm * side, rng.uniform(7, 17), kind, place.here().first, place.NOW)


def orchards(trees: Planting, geography: dict) -> None:
    """Olives, almonds and apricots in the cigarrales, the walled orchards of the hills south of the gorge, from the 16th
    century on, and the orchards of the Huerta del Rey and the Vega since the Middle Ages. Each stands only while no
    house needs its place."""
    rng = trees.rng
    for entry in geography.get("orchards", []):
        area = place.area(entry["area"])
        first, last = place.year(entry["from"]), place.year(entry.get("to", "now"))
        for x, y in scatter(area, int(area.area / entry["spacing"]), rng):
            kind = rng.choice(list(ORCHARDS), p=list(ORCHARDS.values()))
            start = first + int(rng.integers(0, 80))
            trees.add(x, y, rng.uniform(4, 6.5) if kind == "olive" else rng.uniform(5, 9) if kind == "round" else rng.uniform(8, 12), kind, start, last)
