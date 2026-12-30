"""The bare ground of Dubrovnik, from a model of its surface.

Copernicus measured roofs and treetops in cells of 30 metres. terrain.bare takes the lowest cells of 150 metres around each place, which would wear down the
cliffs of this coast. So the roofs are taken off instead: the share of a place that today's houses cover, times how high they stand there. Rocks that the cells of
30 metres miss, such as the one under Lovrijenac, and flat ground that is known, such as the Placa, are given by hand (`relief` in geography.yaml).
"""

from __future__ import annotations

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy import ndimage

from atlas.derivations.city import ground, place
from atlas.derivations.city.place import HALF, INNER

# How much a full cover of roofs lifts the model: inside the walls, and elsewhere. Smoothed over as many metres as the model's own cells blur.
INSIDE, OUTSIDE, BLUR = 14.0, 8.0, 26.0
SHORE = 1.0


def bare(surface: ground.Ground, sea: shapely.Geometry, houses: list[shapely.Polygon], walled: shapely.Geometry, relief: list[dict]) -> ground.Ground:
    grids = []
    for grid, half in ((surface.all, HALF), (surface.inner, INNER)):
        cells = grid.shape[0]
        step = 2 * half / cells
        x, y = ground.centres(half, cells)
        across = Affine(step, 0, -half, 0, -step, half)
        water = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        inside = shapely.contains_xy(walled, x.ravel(), y.ravel()).reshape(x.shape)
        fine = 3
        near = [h for h in houses if max(abs(v) for v in h.bounds) < half]
        cover = rasterize(near, (cells * fine, cells * fine), transform=across * Affine.scale(1 / fine), dtype="uint8").reshape(cells, fine, cells, fine).mean(axis=(1, 3))
        lifted = ndimage.gaussian_filter(cover * np.where(inside, INSIDE, OUTSIDE), BLUR / step)
        land = ndimage.gaussian_filter(np.where(water, 0.0, grid - lifted), 5 / step)
        out = np.maximum(land, SHORE)
        for entry in relief:
            shape, soft = place.area(entry["area"]), entry.get("soft", 12)
            west, south, east, north = shape.buffer(soft).bounds
            rows = slice(max(0, int((half - north) / step)), max(0, int((half - south) / step) + 2))
            columns = slice(max(0, int((west + half) / step)), max(0, int((east + half) / step) + 2))
            part = out[rows, columns]
            if not part.size:
                continue
            away = shapely.distance(shape, shapely.points(x[rows, columns], y[rows, columns]))
            share = np.clip(1 - away / soft, 0, 1)
            out[rows, columns] = part + (entry["height"] - part) * share * share * (3 - 2 * share)
        grids.append(np.where(water, 0.0, out))
    return ground.Ground(*grids, surface.fine)
