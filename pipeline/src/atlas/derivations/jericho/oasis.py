"""The oasis of Jericho: how near each place lies to its springs, by which it was watered early or late.

Water runs only down from a spring, in channels that grew longer as more people dug them and shorter as they were given up. So each cell gets a
nearness from 0 to 1, and the oasis of an age is all ground nearer than the age's share (`levels` of `oasis` in content/jericho/geography.yaml,
which web/src/city/grounds/jericho.ts repeats as `withered`). The shares are estimates.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from atlas.derivations.city import ground, place

# Ground steeper than this, in metres per metre, was not planted. Water led along a slope reaches ground this much above a straight line's end.
STEEP, OVER = 0.12, 1.5
TODAY = 2026


def nearness(geography: dict, heights: ground.Ground) -> np.ndarray:
    """From the north-west, on the cells of the land picture. A spring is `first` near at its mouth, and less until `reach` metres away."""
    cells = ground.COVER_CELLS
    step = 2 * place.HALF / cells
    x = -place.HALF + step * (np.arange(cells) + 0.5)
    east, north = np.meshgrid(x, -x)
    level = ndimage.gaussian_filter(heights.at(east.ravel(), north.ravel()).reshape(cells, cells).astype(float), 1.5)
    slope = np.hypot(*np.gradient(level, step))
    near = np.zeros((cells, cells))
    for spring in geography["oasis"]["springs"]:
        sx, sy = place.spot(spring["at"])
        top = float(heights.at(np.array([sx]), np.array([sy]))[0])
        away = np.hypot(east - sx, north - sy)
        wet = ndimage.gaussian_filter(np.clip((top + OVER + spring.get("over", 0) - level) / OVER, 0, 1), 2)
        near = np.maximum(near, (spring["first"] - away / spring["reach"]) * wet)
    near *= ndimage.gaussian_filter((slope < STEEP).astype(float), 2)
    return np.clip(near, 0, 1)


def at(near: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    step = 2 * place.HALF / len(near)
    column, row = (((v / step).astype(int)).clip(0, len(near) - 1) for v in (np.asarray(x) + place.HALF, place.HALF - np.asarray(y)))
    return near[row, column]


def shares(geography: dict) -> np.ndarray:
    """The share of the oasis that was watered, for every year from the city's first to today's."""
    years, levels = zip(*((place.year(y), s) for y, s in geography["oasis"]["levels"]), strict=True)
    return np.interp(np.arange(place.here().first, TODAY + 1), years, levels)


def spans(watered: np.ndarray, near: float) -> list[tuple[int, int]]:
    """The years in which ground this near was watered, those until today ending with place.NOW."""
    on = watered > 1 - near
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    first = place.here().first
    return [(first + int(a), place.NOW if b == len(on) else first + int(b)) for a, b in zip(edges[::2], edges[1::2], strict=True)]
