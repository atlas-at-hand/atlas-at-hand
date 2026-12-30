"""The Baltic around the land that rises out of it, for content/shores/malaren.yaml, kvarken.yaml and oulu.yaml.

Everything starts from one image per region: how high each cell lies above the sea of 1950, as far as the sea ever reached it. The water of
a year is then all that lies below the level of that year at that place, with the lakes of today.

- In Sweden the height comes from the areas of SGU's shore displacement model. A cell that was last sea in the map of one age and land in
  that of the next lies between the levels of the two, and nearer to the one whose shore is nearer.
- In Finland, where SGU has heights of 1 to 10 km only, it comes from the Land Survey's model of 10 metres.
- The level of a year is SGU's own formula (importers/sgu_shore_displacement.py), between its places. It is higher in the north.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from typing import TYPE_CHECKING

import numpy as np
import rasterio.transform
import rasterio.warp
import shapely
from scipy import ndimage
from scipy.interpolate import RBFInterpolator
from shapely.geometry.base import BaseGeometry

from atlas.fetch import load_lock, raw_path
from atlas.importers import nls_finland_dem as finland
from atlas.importers import sgu_shore_displacement as sgu
from atlas.paths import SOURCES_DIR, data_dir

if TYPE_CHECKING:
    from atlas.derivations.shores import Grid

# West of this line, through the open water of the Kvarken, the heights are SGU's. East of it they are the Finnish ones.
BORDER = ((20.2, 62.0), (20.2, 63.3), (21.0, 63.55), (21.0, 64.6), (24.2, 65.8))
# Finnish heights count from the shore of about 2000, which N2000 has at 0.
N2000 = -50
# The height in metres that the Finnish sheets give the open sea is a little less than this.
FINNISH_SEA = 0.46
# Lakes of today that people dammed after 1850, by a place in each: Hirvijärvi, Kalajärvi, Kivijärvi and Levalampi, Kyrkösjärvi, Varpula,
# Pitkämö and, near Raahe, Haapajärvi with the basin beside it.
RESERVOIRS = ((23.079, 62.805), (23.13, 62.557), (22.02, 62.778), (22.795, 62.743), (23.144, 62.797), (22.4, 62.565), (24.514, 64.624), (24.398, 64.603))
# Land that no sea of the maps reached lies so many metres above the highest of them.
ABOVE = 50.0
# How many of the Finnish cells of 10 metres are read as one, each way.
BLOCK = 5
# The smallest pools and islets, in square metres, that a map of cells of 300 metres shows.
SPECK = 300_000


# The years with a map, by the name of the map, such as baltic-800 and baltic-8250bce.
YEARS = {f"baltic-{-year}bce" if year < 0 else f"baltic-{year}": year + 1 if year < 0 else year
         for year in (-9250, -8550, -8250, -7550, -6500, -5500, -4500, -3500, -2500, -1750, -1000, -500, 1, 400, 800, 1200, 1600, 1750, 1850)}


def _curves(grid: Grid) -> np.ndarray:
    """The parameters of the curve at every twelfth cell, as three images. They bend so little that this is enough."""
    lon, lat = np.meshgrid(grid.lon[::12], grid.lat[::12])
    places = np.array(sgu.PLACES, float)
    # Degrees of longitude are half as long here.
    shrink = [np.cos(np.radians(62)), 1]
    found = RBFInterpolator(places[:, :2] * shrink, places[:, 2:], kernel="thin_plate_spline")(np.column_stack([lon.ravel(), lat.ravel()]) * shrink)
    return found.T.reshape(3, *lon.shape)


def levels(age: float, grid: Grid) -> np.ndarray:
    """The level of an age in each finer cell, in metres above the shore of 1950."""
    level = sgu.level(*_curves(grid), age)
    down, across = (np.arange(fine) * cells / fine / 12 for fine, cells in zip(grid.fine_shape, grid.shape))
    return ndimage.map_coordinates(level, np.meshgrid(down, across, indexing="ij"), order=1, mode="nearest").astype(np.float32)


def _in_sweden(grid: Grid) -> np.ndarray:
    """The finer cells whose heights come from SGU's maps."""
    line = [(BORDER[0][0], -90), *BORDER, (BORDER[-1][0], 90)]
    return grid.mask(shapely.Polygon([*line, (-180, 90), (-180, -90)]))


def _swedish(grid: Grid) -> np.ndarray:
    lock = load_lock(SOURCES_DIR, sgu.SOURCE_ID)
    west, south, east, north = grid.box
    box = next(name for name, (w, s, e, n) in sgu.BOXES.items() if w <= west and s <= south and n >= north and e >= min(east, BORDER[-1][0] - 3.2))
    ages = [age for age in sgu.AGES if age <= sgu.FIRST[box]]
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        maps = list(pool.map(lambda age: grid.mask(sgu.areas(raw_path(data_dir(), lock.get(sgu.name(age, box)).sha256))), ages))
        # Upwards, from the youngest map to the oldest. Where the water came back for a while, as the Ancylus Lake did, the highest shore counts.
        shores = [(maps[0], levels(ages[0], grid))]
        for age, wet in zip(ages[1:], maps[1:]):
            shores.append((wet | shores[-1][0], np.maximum(levels(age, grid), shores[-1][1])))
        bands = pool.map(lambda pair: _between(*pair, grid), zip(shores, shores[1:]))
        out = np.where(shores[0][0], -1.0, shores[-1][1] + ABOVE).astype(np.float32)
        for band, found in bands:
            out[band] = found
    return out


def _between(low: tuple[np.ndarray, np.ndarray], high: tuple[np.ndarray, np.ndarray], grid: Grid) -> tuple[np.ndarray, np.ndarray]:
    """The cells between the shores of two ages, and their heights: at the lower shore its level, and at the higher one that."""
    band = high[0] & ~low[0]
    if not band.any() or not low[0].any():
        return band, high[1][band]
    down, up = (ndimage.distance_transform_edt(inside, grid.fine_step)[band] for inside in (~low[0], high[0]))
    return band, (low[1][band] + (high[1] - low[1])[band] * down / (down + up)).astype(np.float32)


def _finnish(grid: Grid) -> np.ndarray:
    sheets = [finland.coarse(raw_path(data_dir(), file.sha256), BLOCK) for file in load_lock(SOURCES_DIR, finland.SOURCE_ID).files]
    size = finland.STEP * BLOCK
    # All sheets as one, from the north-western corner of them all.
    left, top = min(corner.c for _, corner in sheets), max(corner.f for _, corner in sheets)
    places = [(round((top - corner.f) / size), round((corner.c - left) / size)) for _, corner in sheets]
    ground = np.full([max(at[axis] + heights.shape[axis] for at, (heights, _) in zip(places, sheets)) for axis in (0, 1)], np.nan, np.float32)
    for (row, column), (heights, _) in zip(places, sheets):
        ground[row : row + heights.shape[0], column : column + heights.shape[1]] = heights
    out = np.full(grid.fine_shape, np.nan, np.float32)
    rasterio.warp.reproject(ground, out, src_transform=rasterio.transform.from_origin(left, top, size, size), src_crs=finland.CRS, src_nodata=np.nan,
                            dst_transform=rasterio.transform.from_bounds(*grid.box, *reversed(grid.fine_shape)), dst_crs="EPSG:4326", dst_nodata=np.nan,
                            resampling=rasterio.warp.Resampling.average)
    # What has no height is the sea, or lies in Sweden.
    return np.where(np.isnan(out) | (out < FINNISH_SEA), -1, out + levels(N2000, grid))


_KEPT: dict[tuple[float, ...], np.ndarray] = {}
# Several years are read at once, and need the same heights.
_LOCK = Lock()


def heights(grid: Grid) -> np.ndarray:
    """How high each finer cell lies above the shore of 1950, in metres. The sea lies below 0."""
    with _LOCK:
        if grid.box not in _KEPT:
            sweden = _in_sweden(grid)
            parts = [make(grid) if here.any() else 0 for make, here in ((_swedish, sweden), (_finnish, ~sweden))]
            _KEPT[grid.box] = np.where(sweden, *parts).astype(np.float32)
        return _KEPT[grid.box]


def _without_specks(water: np.ndarray, grid: Grid) -> np.ndarray:
    """Water without pools and islets that are too small to see."""
    least = SPECK / np.prod(grid.fine_step)
    for wet in (True, False):
        parts, count = ndimage.label(water == wet)
        small = np.append(True, ndimage.sum_labels(np.ones(parts.shape, np.float32), parts, np.arange(1, count + 1)) < least)
        small[0] = False
        water = np.where(small[parts], not wet, water)
    return water


def read(year: int, grid: Grid, today_water: BaseGeometry) -> np.ndarray:
    """All water of a year on the finer cells of a region's grid."""
    height = heights(grid)
    water = height < levels(1950 - year, grid)
    # SGU's areas are the sea, and the Finnish heights have hollows inland too, which the sea never reached.
    pools, count = ndimage.label(water)
    kept = np.zeros(count + 1, bool)
    kept[pools[water & _in_sweden(grid)]] = True
    kept[np.argmax(np.bincount(pools.ravel(), water.ravel()))] = True
    dammed = shapely.multipoints(RESERVOIRS)
    lakes = [part for part in shapely.get_parts(today_water).tolist() if not part.intersects(dammed)]
    return _without_specks((water & kept[pools]) | grid.mask(lakes), grid)
