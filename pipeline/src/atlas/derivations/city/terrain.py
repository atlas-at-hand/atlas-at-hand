"""The bare ground around a city, estimated from a model of its surface.

Copernicus measured the tops of roofs and trees. In a dense city every cell is too high, by about half the height of its
houses. Streets and yards between them lie lower, so the ground is taken from the lowest cells around each place.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

import numpy as np
import rasterio
import shapely
from affine import Affine
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.merge import merge
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.derivations.city.place import HALF, INNER
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem
from atlas.importers.osm import Feature

# The hills are wider than this and houses narrower, in metres.
WIDE = 150
# The share of the cells around a place that are taken to be ground.
LOW_SHARE = 18
# Land lies at least this far above the sea.
SHORE = 1.0
# How far the embankment of a railway and of a motorway reaches to each side of its line, in metres.
EMBANKMENT = (16.0, 22.0)
# The south-west corner in the name of a tile of one degree, as in Copernicus_DSM_COG_10_N39_00_E064_00_DEM.tif.
DEGREE = re.compile(r"_([NS])(\d\d)_00_([EW])(\d{3})_00_")


def rasters(data_dir: Path, source_id: str) -> Iterator[ground.Raster]:
    """One raster of the tiles around the city, as it can lie where four of them meet."""
    lon, lat = place.to_globe([-HALF, HALF], [-HALF, HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(source_id).files if _near(file.name, window)]
    tiles = [tile for tile in tiles if shapely.box(*tile.bounds).intersects(window)]
    data, transform = merge(tiles)
    for tile in tiles:
        tile.close()
    yield ground.Raster(data[0].astype(float), transform, copernicus_dem.CRS, 30)


def _near(name: str, window: shapely.Polygon) -> bool:
    """Whether a tile can touch the window, by the degree in its name, so that a computer needs the tiles of its own cities
    only. A name without a degree may be anywhere."""
    found = DEGREE.search(name)
    if not found:
        return True
    south, west = int(found[2]) * (-1 if found[1] == "S" else 1), int(found[4]) * (-1 if found[3] == "W" else 1)
    return shapely.box(west, south, west + 1, south + 1).buffer(0.01).intersects(window)


def bare(surface: ground.Ground, sea: shapely.Geometry) -> ground.Ground:
    """The ground under the houses. The sea lies at 0."""
    grids = []
    for grid, half, middle in ((surface.all, HALF, (0.0, 0.0)), (surface.inner, INNER, surface.fine)):
        step = 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0], middle)
        water = shapely.contains_xy(sea, x.ravel(), y.ravel()).reshape(x.shape)
        # Away from the shore, so that the sea does not pull the land down.
        land = np.where(water, np.nan, grid)
        hills = _smooth(land, WIDE / step / 2)
        over = np.where(water, 0, grid - hills)
        size = max(3, round(WIDE / step) // 2 * 2 + 1)
        # Every fourth cell is enough for a slowly changing share, and much faster.
        skip = max(1, size // 12)
        low = ndimage.percentile_filter(np.where(water, np.nan_to_num(over), over)[::skip, ::skip], LOW_SHARE, size=max(3, size // skip))
        low = ndimage.zoom(low, np.array(grid.shape) / np.array(low.shape), order=1)
        out = hills + np.minimum(_smooth(low, WIDE / step / 3), 0)
        grids.append(np.where(water, 0.0, np.maximum(np.nan_to_num(out), SHORE)))
    return ground.Ground(*grids, surface.fine)


def _smooth(grid: np.ndarray, sigma: float) -> np.ndarray:
    """A running mean that leaves out cells without a height."""
    known = ~np.isnan(grid)
    total = ndimage.gaussian_filter(np.where(known, grid, 0.0), sigma, mode="nearest")
    weight = ndimage.gaussian_filter(known.astype(float), sigma, mode="nearest")
    return np.where(weight > 1e-3, total / np.maximum(weight, 1e-3), 0.0)


def averaged(data_dir: Path, importer: ModuleType, side: int, step: int = 5) -> ground.Raster:
    """A state's tiles of 1 metre, each `side` metres wide, averaged to `step` metres in one raster with NaN where it has none.
    The importer lists its tiles by their south-west corners in kilometres."""
    lock = city.lock(importer.SOURCE_ID)
    east, north = zip(*importer.TILES, strict=True)
    west, top = min(east) * 1000, max(north) * 1000 + side
    size = side // step
    grid = np.full(((top - min(north) * 1000) // step, (max(east) * 1000 + side - west) // step), np.nan, np.float32)

    def read(corner: tuple[int, int]) -> np.ndarray:
        with rasterio.open(raw_path(data_dir, lock.get(importer.name(*corner)).sha256)) as tile:
            return tile.read(1, out_shape=(size, size), resampling=Resampling.average, masked=True).filled(np.nan)

    # Reading the metres takes nearly all of the time, and threads share it well.
    with ThreadPoolExecutor(4) as pool:
        for (e, n), data in zip(importer.TILES, pool.map(read, importer.TILES), strict=True):
            row, column = (top - n * 1000 - side) // step, (e * 1000 - west) // step
            grid[row:row + size, column:column + size] = data
    return ground.Raster(grid.astype(float), Affine(step, 0, west, 0, -step, top), importer.CRS, step)


def with_copernicus(measured: ground.Ground, data_dir: Path) -> ground.Ground:
    """A state's bare ground, and beyond its borders the bare ground estimated from Copernicus, moved to meet it."""
    estimated = bare(ground.heights(rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    grids = []
    for have, fill in ((measured.all, estimated.all), (measured.inner, estimated.inner)):
        missing = np.isnan(have)
        if not missing.any():
            grids.append(have)
            continue
        # Copernicus lies a little apart from the state's ground: move it by the middle difference near the edge, and
        # blend the two over ten cells.
        near = ndimage.binary_dilation(missing, iterations=8) & ~missing
        shift = float(np.median(have[near] - fill[near])) if near.any() else 0.0
        part = np.clip(ndimage.distance_transform_edt(~missing) / 10, 0, 1)
        grids.append(np.where(missing, fill + shift, np.nan_to_num(have) * part + (fill + shift) * (1 - part)))
    return ground.Ground(*grids)


def without_embankments(heights: ground.Ground, features: list[Feature], water: shapely.Geometry) -> ground.Ground:
    """A model of the bare ground has the embankments and cuttings of today's railways and motorways, which would cross the
    fields of earlier ages as straight ridges and trenches. The ground along them is filled in from both sides."""
    lines = [place.plane(f.shape).buffer(EMBANKMENT[1] if f.tags.get("highway") else EMBANKMENT[0]) for f in features
             if f.shape.geom_type == "LineString" and not f.tags.get("bridge") and not f.tags.get("tunnel")
             and (f.tags.get("railway") in ("rail", "light_rail", "subway", "disused", "abandoned") or f.tags.get("highway") in ("motorway", "motorway_link", "trunk"))]
    return filled_in(heights, shapely.union_all(lines).difference(water.buffer(4)))


def filled_in(heights: ground.Ground, corridor: shapely.Geometry) -> ground.Ground:
    """The heights with those inside a long and narrow area spread into it from both of its sides."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        cells = grid.shape[0]
        step = 2 * half / cells
        window = shapely.box(-half, -half, half, half)
        shapes = [p for p in place.polygons(corridor.intersection(window)) if not p.is_empty]
        if not shapes:
            grids.append(grid)
            continue
        inside = rasterize(shapes, (cells, cells), transform=Affine(step, 0, -half, 0, -step, half), all_touched=True).astype(bool)
        filled = np.where(inside, 0.0, grid)
        weight = (~inside).astype(float)
        # Spread the ground beside the corridor into it, more widely where it is far from either side.
        for sigma in (1, 2, 4, 8, 16):
            spread = ndimage.gaussian_filter(filled * weight, sigma) / np.maximum(ndimage.gaussian_filter(weight, sigma), 1e-9)
            todo = inside & (weight == 0) & (ndimage.gaussian_filter(weight, sigma) > 0.05)
            filled = np.where(todo, spread, filled)
            weight = np.where(todo, 1.0, weight)
        grids.append(np.where(inside & (weight > 0), filled, grid))
    return ground.Ground(*grids)
