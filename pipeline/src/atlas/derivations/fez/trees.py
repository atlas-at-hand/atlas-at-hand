"""Trees of Fez: the gardens and orchards of the river's valley with poplars along their channels, the olive groves on
the hills around the walls, the trees in the courts of the riads, the gardens of the palaces, and today's parks and
avenues.

Nobody mapped each orchard or grove, so they are laid out by chance on plots inside the areas drawn in
content/fez/geography.yaml, thickest near the medina, where the eye comes closest. A grove lasts until today's houses
reach it, and a tree in the court of a house lasts as long as the house.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.damascus.trees import _tracts
from atlas.derivations.delhi.trees import dry

# Figs, pomegranates, quinces, oranges and mulberries in the gardens are round. Poplars and cypresses stand along the channels.
GARDEN = {"round": 0.85, "olive": 0.1, "cypress": 0.05}
# Plots of about 80 by 60 metres, and for each distance from the medina's middle the share of them that hold trees,
# the metres between the trees, and how much larger than an average tree they are drawn. The trees stand further
# apart than in a real grove and are drawn larger, so that a plot looks as full with fewer trees to draw.
MIDDLE = (1000.0, 400.0)
PLOT = (80.0, 60.0)
RINGS = ((3_500, 0.75, 12.0, 1.35), (6_500, 0.5, 14.0, 1.25), (place.HALF * 1.5, 0.3, 16.0, 1.1))
# Metres between the poplars of a row.
POPLARS = 9.0
# Metres between the trees in the gardens inside the walls.
INNER = 9.0
# Today's houses closer than this, in metres, end the trees around them.
REACH = 28.0


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building], standing: list[Building], fray) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=789)
    rng = trees.rng
    trees.parks(green, {"round": 0.55, "pine": 0.2, "cypress": 0.15, "palm": 0.1})
    trees.avenues(avenues)
    # The courts of a landmark lie inside its ground, where no tree would stand, so their trees are kept apart.
    inside = []
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        points = orchard(shape, garden["rows"], rng) if "rows" in garden else scatter(shape, int(shape.area / garden.get("spread", 200)), rng)
        for x, y in points:
            kind = "cypress" if rng.random() < 0.15 else "palm" if rng.random() < garden.get("palms", 0.05) else "round"
            tall, start, end = rng.uniform(6, 13), first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW)
            if garden.get("court"):
                inside.append((round(x, 1), round(y, 1), round(float(tall) * 0.7, 1), TREES[kind], start, end))
            else:
                trees.add(x, y, tall, kind, start, end)
    near = _near(standing)
    groves(trees, valley, near, GARDEN, angle=15.0, poplars=0.5, first=(750, 0.6))
    olives = shapely.union_all([place.area(area) for area in geography["olives"]])
    groves(trees, olives.difference(valley), near, {"olive": 1.0}, angle=-10.0, poplars=0.0, first=(750, 0.4))
    inner(trees, fray, geography, near)
    rows = dry(trees.all(), waters)
    return np.concatenate([rows, courts(buildings, np.random.default_rng(1350)), np.array(inside, float).reshape(-1, 6)])


def orchard(shape: BaseGeometry, rows: dict, rng: np.random.Generator) -> np.ndarray:
    """A royal garden's trees in rows `apart` metres apart, turned `angle` degrees, cut into four by two paths `paths` metres
    wide, with gaps here and there and fewer trees towards a ragged edge."""
    apart, angle, paths = rows["apart"], np.radians(rows.get("angle", 0.0)), rows.get("paths", 14.0)
    middle = shape.centroid
    reach = np.hypot(*(np.array(shape.bounds[2:]) - shape.bounds[:2])) / 2
    u, v = np.meshgrid(np.arange(-reach, reach, apart), np.arange(-reach, reach, apart))
    u, v = u.ravel() + rng.normal(0, apart * 0.12, u.size), v.ravel() + rng.normal(0, apart * 0.12, v.size)
    keep = (np.abs(u) > paths / 2) & (np.abs(v) > paths / 2) & (rng.random(u.size) > 0.12)
    x = middle.x + u * np.cos(angle) - v * np.sin(angle)
    y = middle.y + u * np.sin(angle) + v * np.cos(angle)
    inside = shapely.contains_xy(shape, x, y) & keep
    x, y = x[inside], y[inside]
    # Within 60 metres of the edge, fewer and fewer trees stand.
    edge = shapely.distance(shape.exterior, shapely.points(x, y))
    kept = rng.random(x.size) < np.clip(edge / 60.0, 0.15, 1.0)
    return np.column_stack([x[kept], y[kept]])


def inner(trees: Planting, fray, geography: dict, near: tuple[cKDTree, np.ndarray]) -> None:
    """Fruit trees in the gardens inside the walls, on the lots where the houses gave way to gardens (fabric.Fray).

    A garden lot is one in every age, so its trees stand from the town's first houses until a house of today comes.
    """
    rng, (tree, starts) = trees.rng, near
    for entry in geography["towns"]:
        if not entry.get("walled"):
            continue
        area = place.area(entry["area"])
        first = next(year for year, share in entry["levels"] if share > 0)
        x0, y0, x1, y1 = area.bounds
        x, y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1, INNER), np.arange(y0, y1, INNER)))
        x, y = x + rng.normal(0, INNER * 0.25, x.size), y + rng.normal(0, INNER * 0.25, y.size)
        keep = shapely.contains_xy(area, x, y)
        x, y = x[keep], y[keep]
        garden = fray.field(x, y) < fray.shares(x, y)
        for px, py in zip(x[garden], y[garden], strict=True):
            if rng.random() < 0.2:
                continue
            found = tree.query_ball_point((px, py), REACH * 0.5)
            end = int(min(starts[found])) if found else place.NOW
            kind = "cypress" if rng.random() < 0.08 else "palm" if rng.random() < 0.04 else "round"
            trees.add(px, py, rng.uniform(5, 10), kind, first + int(rng.integers(5, 40)), end)


def _near(standing: list[Building]) -> tuple[cKDTree, np.ndarray]:
    return cKDTree(np.array([b.shape.centroid.coords[0] for b in standing])), np.array([b.start for b in standing])


def groves(trees: Planting, land: BaseGeometry, near: tuple[cKDTree, np.ndarray], kinds: dict[str, float], *, angle: float, poplars: float,
           first: tuple[int, float]) -> None:
    """Plots of trees in rows over `land`, some with a line of poplars along one side, each until today's houses reach it.

    `first` is the first year shown and the share of the plots that were there by then. The rest came in the
    centuries after, most under the Marinids.
    """
    rng, (tree, starts) = trees.rng, near
    shapely.prepare(land)
    turn = np.radians(angle)
    c, s = np.cos(turn), np.sin(turn)
    across, along = PLOT
    span = place.HALF * 1.45
    for i in np.arange(-span, span, across):
        for j in np.arange(-span, span, along):
            x, y = MIDDLE[0] + c * i - s * j + rng.normal(0, 10), MIDDLE[1] + s * i + c * j + rng.normal(0, 10)
            if max(abs(x), abs(y)) > place.HALF * 0.97 or not shapely.contains_xy(land, x, y):
                continue
            away = float(np.hypot(x - MIDDLE[0], y - MIDDLE[1]))
            _, share, gap, grow = next(ring for ring in RINGS if away < ring[0])
            # Groves lie together in tracts, with fields and fallow between them.
            if rng.random() > share * 2 * _tracts(x, y):
                continue
            own = turn + np.radians(rng.normal(0, 8))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = across * rng.uniform(0.75, 0.95), along * rng.uniform(0.7, 0.95)
            start = first[0] if rng.random() < first[1] else int(rng.integers(first[0], 1900))
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.1, u.size), v.ravel() + rng.normal(0, gap * 0.1, v.size)
            keep = rng.random(u.size) < rng.uniform(0.7, 0.97)
            spots = [(x + pc * a - ps * b, y + ps * a + pc * b, "tree") for a, b in zip(u[keep], v[keep], strict=True)]
            if rng.random() < poplars:
                side = rng.choice([-1, 1]) * deep / 2
                spots += [(x + pc * a - ps * side, y + ps * a + pc * side, "poplar") for a in np.arange(-wide / 2, wide / 2, POPLARS)]
            kind = rng.choice(list(kinds), p=list(kinds.values()))
            for px, py, what in spots:
                end = place.NOW
                found = tree.query_ball_point((px, py), REACH)
                if found:
                    end = int(min(starts[found]))
                if end - start < 30:
                    continue
                if what == "poplar":
                    trees.add(px, py, rng.uniform(13, 20), "cypress", start, end)
                elif kind == "olive":
                    trees.add(px, py, rng.uniform(4, 6.5) * grow, "olive", start, end)
                else:
                    tall = rng.uniform(4.5, 8.5) if rng.random() < 0.85 else rng.uniform(9, 14)
                    trees.add(px, py, tall * grow, kind, start, end)


def courts(buildings: list[Building], rng: np.random.Generator) -> np.ndarray:
    """Orange, lemon and fig trees in the courts of many houses before our time, the riads with a garden, while the house stands."""
    rows = []
    for b in buildings:
        if not b.shape.interiors or b.start > 1930 or b.kind not in ("adobe", "mudbrick", "bayed", "marrakshi") or rng.random() > 0.45:
            continue
        court = shapely.Polygon(b.shape.interiors[0])
        if court.area < 25:
            continue
        at = court.representative_point()
        # A riad's garden has trees in its corners. A dar has one in the middle of its court, or none.
        spots = [at]
        inner = court.buffer(-2.2, join_style="mitre")
        if court.area > 70 and inner.geom_type == "Polygon" and rng.random() < 0.5:
            spots = [shapely.Point(x, y) for x, y in np.array(inner.exterior.coords)[:-1]][:4]
        for p in spots:
            kind = "cypress" if rng.random() < 0.06 else "palm" if rng.random() < 0.05 else "round"
            rows.append((round(p.x, 1), round(p.y, 1), round(float(rng.uniform(4, 7.5)), 1), TREES[kind], b.start + 5, b.end))
    return np.array(rows, float) if rows else np.empty((0, 6))
