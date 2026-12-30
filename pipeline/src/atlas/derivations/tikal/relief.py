"""The bare ground of Tikal under its forest.

Copernicus measured the tops of the trees, and the forest is closed over nearly the whole picture, so there is no open
ground beside it to measure from, as there is on the plain of Angkor. What the model shows is the shape of the land
under a cover of about the same height: 25 to 35 metres on the dry ridges, and a low scrub in the flat swamps (bajos). So the
ground is the smoothed surface less that cover, `RIDGE` metres on the ridges and `SWAMP` in the swamps, which are found by how
flat they are. The temples stand higher than the trees, so near the centre what is narrower than `PEAK` metres is cut
off first; their pyramids are drawn as landmarks. The levels of the plazas, acropolises and reservoirs are then set by
hand (`levels` and `waters` in content/tikal/geography.yaml), against the height of the Great Plaza.

The ridges and swamps come out right against each other to within some ten metres. Above the sea the centre lies about 20 metres
higher than its published heights. Terraces, quarries, house
platforms and small ravines cannot be seen.
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import shapely
from scipy import ndimage

from atlas.derivations.city import ground, place

# How high the forest stands over the ridges and over the swamps, in metres.
RIDGE, SWAMP = 30.0, 8.0
# Land that rises less than the first number of metres within `AROUND` metres is swamp, and more than the second is ridge.
FLAT, AROUND = (5.0, 13.0), 420.0
# The tree tops are smoothed over this many metres, and more in the swamps.
SMOOTH = 55.0
# Near the centre, what stands out over less than this many metres is a temple, within so many metres of the middle.
PEAK, CENTRE = 190.0, 1100.0
# How steep the banks around a level are, in metres down for each metre out.
BANK = 0.8


def _smooth(grid: np.ndarray, metres: float, step: float) -> np.ndarray:
    return ndimage.gaussian_filter(grid, metres / step, mode="nearest")


def dry(surface: ground.Ground) -> np.ndarray:
    """How much each cell of the whole ground is dry ridge (1) or swamp (0)."""
    step = 2 * place.HALF / surface.all.shape[0]
    even = _smooth(surface.all, SMOOTH, step)
    size = max(3, round(AROUND / step))
    relief = ndimage.maximum_filter(even, size) - ndimage.minimum_filter(even, size)
    part = np.clip((relief - FLAT[0]) / (FLAT[1] - FLAT[0]), 0, 1)
    return _smooth(part * part * (3 - 2 * part), 90.0, step)


def sample(grid: np.ndarray, x, y) -> np.ndarray:
    """The values of a grid over the whole ground at places."""
    step = 2 * place.HALF / grid.shape[0]
    return ndimage.map_coordinates(grid, [(place.HALF - np.asarray(y)) / step - 0.5, (np.asarray(x) + place.HALF) / step - 0.5], order=1, mode="nearest")


def bare(surface: ground.Ground, land: np.ndarray, ridge: float = RIDGE, swamp: float = SWAMP) -> ground.Ground:
    """The ground under a forest `ridge` metres high on the dry land and `swamp` in the swamps. `land` is from `dry`."""
    grids = []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0])
        reach = max(1, round(PEAK / 2 / step))
        disk = np.hypot(*np.mgrid[-reach:reach + 1, -reach:reach + 1]) <= reach
        cut = _smooth(ndimage.grey_opening(_smooth(grid, 25, step), footprint=disk), 40, step)
        near = np.clip((CENTRE - np.hypot(x + 250, y)) / 400, 0, 1)
        even = _smooth(grid, SMOOTH, step) * (1 - near) + cut * near
        grids.append(even - (swamp + (ridge - swamp) * sample(land, x, y)))
    return ground.Ground(*grids)


def levelled(heights: ground.Ground, levels: Iterable[dict], pools: Iterable[tuple[dict, shapely.Geometry]], plaza: tuple[float, float]) -> ground.Ground:
    """The plazas and acropolises at the heights given by hand, and the reservoirs dug, with banks around them. An entry's own `bank`
    says how steep they are, for the cliffs of a sinkhole."""
    zero = float(np.median(heights.at(plaza[0] + np.linspace(-40, 40, 9), np.full(9, plaza[1]))))
    flats = [(place.area(entry["area"]), zero + entry["height"], entry.get("bank", BANK)) for entry in levels]
    for entry, shape in pools:
        if "level" in entry:
            flats.append((shape, zero + entry["level"] - 1.0, entry.get("bank", BANK)))
        elif "dig" in entry:
            edge = shapely.get_coordinates(shape.buffer(12).segmentize(20))
            flats.append((shape, float(np.percentile(heights.at(edge[:, 0], edge[:, 1]), 25)) - entry["dig"], entry.get("bank", BANK)))
    grids = []
    for grid, half, (mx, my) in ((heights.all, place.HALF, (0.0, 0.0)), (heights.inner, place.INNER, heights.fine)):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        inside = []
        for shape, level, bank in flats:
            shape = shapely.affinity.translate(shape, -mx, -my)
            west, south, east, north = shape.buffer(70).bounds
            rows = slice(max(0, int((half - north) / step)), max(0, int((half - south) / step) + 1))
            columns = slice(max(0, int((west + half) / step)), max(0, int((east + half) / step) + 1))
            part = out[rows, columns]
            if not part.size:
                continue
            j, i = np.mgrid[rows.start:rows.start + part.shape[0], columns.start:columns.start + part.shape[1]]
            away = shapely.distance(shape, shapely.points((i + 0.5) * step - half, half - (j + 0.5) * step))
            # Beyond 70 metres the land is left alone.
            slack = np.where(away < 45, away * bank, 45 * bank + (away - 45) * 20)
            out[rows, columns] = np.clip(part, level - slack, level + slack)
            inside.append((rows, columns, away <= step * 0.4, level))
        for rows, columns, here, level in inside:
            out[rows, columns][here] = level
        grids.append(out)
    return ground.Ground(*grids, heights.fine)
