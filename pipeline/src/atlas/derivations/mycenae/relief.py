"""The ground of the plain of Argos: its flat land without roofs and trees, and its hills as the satellites measured them.

terrain.bare takes roofs off a town, but it also wears down sharp hills. Here the towns are flat and the hills, with the
citadels on them, are bare rock and scrub, so each kind of ground keeps the heights that suit it.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place, terrain

# Between these slopes, as rise over run over about 100 metres, flat ground passes into hills.
FLAT, HILLY = 0.05, 0.13
SPREAD = 55.0
# A place this much above the smoothed ground stands on a hill, even on its level top: from the first to the second it passes over.
TOP = (3.5, 8.0)


def bare(surface: ground.Ground, sea: BaseGeometry, towns: BaseGeometry) -> ground.Ground:
    """The ground under the houses and orchards. `towns` are flat ground even at the foot of a hill."""
    low = terrain.bare(surface, sea)
    grids = []
    for raw, plain, half, middle in ((surface.all, low.all, place.HALF, (0.0, 0.0)), (surface.inner, low.inner, place.INNER, surface.fine)):
        step = 2 * half / raw.shape[0]
        rise = np.hypot(*np.gradient(ndimage.gaussian_filter(raw, SPREAD / step), step))
        above = ndimage.gaussian_filter(raw - plain, 15 / step)
        slope = np.maximum(np.clip((rise - FLAT) / (HILLY - FLAT), 0, 1), np.clip((above - TOP[0]) / (TOP[1] - TOP[0]), 0, 1))
        x, y = ground.centres(half, raw.shape[0], middle)
        built = shapely.contains_xy(towns, x.ravel(), y.ravel()).reshape(x.shape).astype(float)
        hill = slope * (1 - ndimage.gaussian_filter(built, 20 / step))
        wet = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, plain, np.maximum(raw, terrain.SHORE) * hill + plain * (1 - hill)))
    return ground.Ground(*grids, surface.fine)
