"""The bare ground of Palenque: the forest is taken off the model of the surface, and the plazas are set level.

Copernicus measured the tops of the trees. The forest of today covers the national park, whose outline is OpenStreetMap's, and
the plain and the town around it lie open, so only the park's ground is lowered, by `COVER` metres. Two measurements give
that number: along the edge of the park in the plain the surface steps up by 4 to 16 metres, 11 in the middle, and at two aqueducts whose heights the survey
published (P-A1 and PB-A1, against the one by the Palace) it lies 12 and 18 metres too high. Where the ruins are kept free of trees nothing is taken off.
The levels of the plazas are then set by hand (`levels` in content/palenque/geography.yaml).

The published heights of the survey of 1998 to 2000 lie about 40 metres higher than this model on the shelf of the ruins. Heights
of one place against another agree, so the survey's zero is another one, and the model is kept.
"""

from __future__ import annotations

import numpy as np
from affine import Affine
from rasterio.features import rasterize
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.tikal import relief as tikal

# How high the forest stands over the ground on average, in metres.
COVER = 14.0
# The tree tops are smoothed over this many metres, and open land over this many.
SMOOTH, OPEN = 42.0, 14.0
# The edge of the forest is as soft as this, in metres.
EDGE = 28.0


def _inside(shape: BaseGeometry, half: float, cells: int) -> np.ndarray:
    if shape.is_empty:
        return np.zeros((cells, cells))
    step = 2 * half / cells
    return rasterize([(shape, 1)], out_shape=(cells, cells), transform=Affine(step, 0, -half, 0, -step, half), fill=0, dtype="uint8").astype(float)


def bare(surface: ground.Ground, woods: BaseGeometry, cleared: BaseGeometry) -> ground.Ground:
    """The ground without the trees of `woods`, which leave the `cleared` land open."""
    grids = []
    for grid, half in ((surface.all, place.HALF), (surface.inner, place.INNER)):
        step = 2 * half / grid.shape[0]
        blur = lambda values, metres: ndimage.gaussian_filter(values, metres / step, mode="nearest")  # noqa: B023, E731
        trees = np.clip(blur(_inside(woods.difference(cleared), half, grid.shape[0]), EDGE), 0, 1)
        grids.append((blur(grid, SMOOTH) - COVER) * trees + blur(grid, OPEN) * (1 - trees))
    return ground.Ground(*grids)


def levelled(heights: ground.Ground, levels: list[dict], zero: float, plaza: tuple[float, float]) -> ground.Ground:
    """The plazas at the heights given by hand against the Great Plaza, which lies `zero` metres above the sea."""
    now = float(np.median(heights.at(plaza[0] + np.linspace(-40, 40, 9), np.full(9, plaza[1]))))
    first = [entry for entry in levels if entry["height"] == 0]
    heights = tikal.levelled(heights, [{**entry, "height": zero - now} for entry in first], [], plaza)
    return tikal.levelled(heights, levels, [], plaza)
