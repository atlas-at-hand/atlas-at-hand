"""The rock of the Acropolis and the bare hills of Athens.

The model of heights has a cell every 30 metres, so the cliffs of the Acropolis come out as a round hill. Here the rock is
shaped again from its outline along the walls and from heights on its top, both in content/athens/geography.yaml.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.ground import Ground, centres
from atlas.derivations.city.place import HALF, INNER

# How far from its edge the rock falls steeply, in metres.
CLIFF = 8.0


def edge(geography: dict) -> shapely.Polygon:
    # The walls stand on its rim, so the top reaches a little farther than their line.
    return place.area(geography["rock"]["edge"]).buffer(4)


def hills(bare: Ground, surface: Ground, geography: dict) -> Ground:
    """The bare ground with the measured heights on the hills without houses, where no roof hides them."""
    areas = shapely.union_all([place.area(points) for points in geography["hills"]])
    grids = []
    for low, high, half in ((bare.all, surface.all, HALF), (bare.inner, surface.inner, INNER)):
        step = 2 * half / low.shape[0]
        x, y = centres(half, low.shape[0])
        share = ndimage.gaussian_filter(shapely.contains_xy(areas, x.ravel(), y.ravel()).reshape(x.shape).astype(float), 35 / step)
        grids.append(low * (1 - share) + ndimage.gaussian_filter(high, 12 / step) * share)
    return Ground(*grids)


def raised(below: Ground, geography: dict, on_top: Ground | None = None) -> Ground:
    """The ground with the rock on it. Where `on_top` is given, the top has its heights instead of those of the spots."""
    rock, foot = edge(geography), geography["rock"]["foot"]
    spots = np.array([(*place.spot(s[:2]), s[2]) for s in geography["rock"]["spots"]])
    top = RBFInterpolator(spots[:, :2], spots[:, 2], kernel="thin_plate_spline", smoothing=20)
    grids = []
    for i, (grid, half) in enumerate(((below.all, HALF), (below.inner, INNER))):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        x, y = centres(half, grid.shape[0])
        near = np.hypot(x - spots[:, 0].mean(), y - spots[:, 1].mean()) < 400
        at = np.column_stack([x[near], y[near]])
        away = shapely.distance(rock, shapely.points(at))
        values = grid[near]
        # Cells beside the rock hold part of its height, so the ground there comes from those farther out.
        free = (away > foot) & (away < foot + 60)
        hidden = away <= foot
        distance, others = cKDTree(at[free]).query(at[hidden], k=min(24, int(free.sum())))
        weight = 1 / np.maximum(distance, 1.0) ** 2
        values[hidden] = (values[free][others] * weight).sum(axis=1) / weight.sum(axis=1)
        crown = np.clip(top(at), spots[:, 2].min(), spots[:, 2].max())
        if on_top is not None:
            inside = away == 0
            crown[inside] = (on_top.all, on_top.inner)[i][near][inside]
        fall = np.clip(1 - away / max(CLIFF, step * 0.8), 0, 1)
        values = np.where(away == 0, crown, np.maximum(values, values + (crown - values) * fall))
        out[near] = values
        grids.append(out)
    return Ground(*grids)


def parted(floors: list[tuple[BaseGeometry, float]], geography: dict) -> tuple[list, list]:
    """Level floors on the rock, and those beside it."""
    rock = edge(geography)
    return [f for f in floors if rock.contains(f[0].centroid)], [f for f in floors if not rock.contains(f[0].centroid)]
