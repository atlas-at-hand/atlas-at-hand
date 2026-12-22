"""The bare ground of Bruges and the height of its roofs from the height model of Flanders (importers/dhmv.py).

Holes under the water take the heights around them: the map draws the water itself at the sea's height (`sea` in the
index), so they only need to meet the banks. The sea has no heights either and counts as beach.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas.derivations import city
from atlas.derivations.amsterdam.ground_ahn import _filled
from atlas.derivations.city import ground
from atlas.importers import dhmv

# Nothing in the square lies outside these heights in metres: what does is an error of the measuring.
LOW, HIGH = -4.0, 45.0


def _clean(grid: np.ndarray) -> np.ndarray:
    return _filled(np.where((grid < LOW) | (grid > HIGH), np.nan, grid))


def heights(data_dir: Path) -> ground.Ground:
    find = dhmv.paths(city.lock(dhmv.SOURCE_ID), data_dir)
    grid, transform = dhmv.GROUND.read(find)
    return ground.heights([ground.Raster(_clean(grid), transform, dhmv.CRS, dhmv.GROUND.step)])
