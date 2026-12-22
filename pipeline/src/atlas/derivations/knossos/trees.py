"""The trees of the valley of the Kairatos and the plain of Heraklion: olives, vines, cypresses and the planes along the
streams.

Nobody mapped the trees of the past, so they are laid out by chance, thicker before the towns grew. Olives and vines
have been grown here since the Bronze Age, which the Linear B tablets and the presses of Vathypetro show; the groves
around the villages stand from the Venetian centuries on. Today's parks, woods, olive groves and vineyards are the
map's own. The years of each group are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.delhi.trees import dry
from atlas.importers.osm import Feature

GROUPS = 3000
# Square metres for each tree of a grove or a vineyard on the map.
GROVE = 110.0


def groves(features: list[Feature]) -> list[tuple[shapely.Polygon, str]]:
    """Today's olive groves and vineyards, which cover most of the countryside here."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    out = []
    for f in features:
        use = f.tags.get("landuse")
        if use not in ("orchard", "vineyard") or not f.shape.geom_type.endswith("Polygon"):
            continue
        for part in place.polygons(shapely.make_valid(place.plane(f.shape)).intersection(window)):
            if part.area > 400:
                out.append((part, "olive" if use == "orchard" else "round"))
    return out


def plant(green: list, grown: list, waters, buildings: list[Building], standing: list[Building], town: BaseGeometry,
          streams: BaseGeometry, heights) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1900)
    rng = trees.rng
    trees.parks(green, {"pine": 0.55, "cypress": 0.15, "round": 0.3})
    now, first = place.NOW, place.here().first
    for shape, kind in grown:
        x0, y0, x1, y1 = shape.bounds
        step = np.sqrt(GROVE) * (1 if np.hypot(*shape.centroid.coords[0]) < 7000 else 1.6)
        x, y = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
        start = int(rng.integers(1890, 1990))
        for a, b in zip(x[inside := shapely.contains_xy(shape, x, y)], y[inside], strict=True):
            trees.add(a + rng.normal(0, 0.7), b + rng.normal(0, 0.7), rng.uniform(3.2, 5.5) if kind == "olive" else rng.uniform(1.6, 2.2), kind, start, now)
    shapely.prepare(town)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    rise = heights.at(spots[:, 0], spots[:, 1])
    for (x, y), z in zip(spots, rise, strict=True):
        if z < 3 or shapely.contains_xy(town, x, y):
            continue
        near = np.hypot(x, y) < 6000
        high = z > 450
        spans: list[tuple[int, int, str]] = []
        if high:
            # Pine and cypress on the hills, cut back as the city grew.
            spans.append((first, int(rng.integers(1500, 1960)), "pine" if rng.random() < 0.6 else "cypress"))
        elif rng.random() < 0.6:
            # Olives, grown here since the Bronze Age, with gaps when the land went out of use.
            spans.append((int(rng.integers(-2200, -1400)), int(rng.integers(300, 900)), "olive"))
            spans.append((int(rng.integers(1200, 1700)), now, "olive"))
        else:
            spans.append((first, int(rng.integers(-1200, 500)), "round"))
            if rng.random() < 0.5:
                spans.append((int(rng.integers(1400, 1800)), now if rng.random() < 0.6 else int(rng.integers(1900, 1990)), "olive"))
        for dx, dy in rng.normal(0, 30, (int(rng.integers(4, 12 if near else 8)), 2)):
            for start, end, kind in spans:
                if end - start > 40:
                    height = {"olive": (3.5, 5.5), "cypress": (7, 13), "pine": (7, 13)}.get(kind, (6, 11))
                    trees.add(x + dx, y + dy, rng.uniform(*height), kind, start, end)
    # Planes and oleanders along the streams.
    for line in shapely.get_parts(streams.boundary):
        for at in np.arange(0, line.length, 38):
            if rng.random() < 0.55:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 8), p.y + rng.normal(0, 8), rng.uniform(6, 14), "round", first, now)
    # Cypresses and fruit trees by the houses of the villages.
    for b in standing:
        if b.kind in ("whitewashed", "villa") and rng.random() < 0.35:
            cx, cy = b.shape.centroid.coords[0]
            for _ in range(int(rng.integers(1, 4))):
                a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 16)
                trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(4, 9),
                          "cypress" if rng.random() < 0.3 else "olive", max(b.start, 1860), now)
    return dry(trees.all(), waters)
