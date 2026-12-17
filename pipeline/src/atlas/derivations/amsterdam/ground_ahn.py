"""The bare ground of Amsterdam from AHN, the national height model, which has no heights under buildings and water.

Holes under buildings take the heights around them. The map draws the water itself at the sea's height (`sea` in the
index), so the holes under the water only need to meet the banks.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.fetch import raw_path
from atlas.importers import ahn


def _filled(heights: np.ndarray) -> np.ndarray:
    """Every hole takes the height of the nearest cell with one, smoothed inside the hole so that it shows no seams."""
    missing = np.isnan(heights)
    if not missing.any():
        return heights
    _, (rows, columns) = ndimage.distance_transform_edt(missing, return_indices=True)
    near = heights[rows, columns]
    soft = ndimage.gaussian_filter(near, 3)
    return np.where(missing, soft, heights)


def heights(data_dir: Path) -> ground.Ground:
    lock = city.lock(ahn.SOURCE_ID)
    grid, transform = ahn.mosaic([raw_path(data_dir, lock.get(name).sha256) for name in ahn.names()])
    return ground.heights([ground.Raster(_filled(grid), transform, ahn.CRS, ahn.STEP)])
