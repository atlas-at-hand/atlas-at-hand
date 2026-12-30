"""The water of the Mississippi delta as the USGS mapped it from 1932 on, for the shores of content/shores/mississippi-delta.yaml.

A map says which 15 to 30 metres are land. The finer cells of a region take the water where it covers more than half of them. What lies
outside a survey is as OpenStreetMap has it today.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

import numpy as np
import rasterio
import rasterio.features
import rasterio.transform
import rasterio.warp
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.fetch import load_lock, raw_path
from atlas.importers import usgs_louisiana_land as source
from atlas.paths import SOURCES_DIR, data_dir

if TYPE_CHECKING:
    from atlas.derivations.shores import Grid

FINER = 3
# These rivers are lines on the map, so their water is left out within so many degrees of their course, down to this latitude, where the
# Mississippi parts between narrow banks in the sea.
RIVERS, WIDE, MOUTH = ("Mississippi River", "Atchafalaya River"), 0.0065, 29.29


def courses() -> BaseGeometry:
    """The two rivers as the step `today` of atlas.derivations.shores keeps them."""
    drawn = json.loads((data_dir() / "derived" / "shores" / "mississippi-delta.json").read_text())["rivers"]
    return shapely.union_all([shapely.from_wkt(drawn[name]) for name in RIVERS]).intersection(shapely.box(-180, MOUTH, 180, 90)).buffer(WIDE)


def read(year: int, grid: Grid, today_water: BaseGeometry) -> np.ndarray:
    """All water of a year on the finer cells of a region's grid."""
    shape = (grid.shape[0] * FINER, grid.shape[1] * FINER)
    place = rasterio.transform.from_bounds(*grid.box, shape[1], shape[0])
    with rasterio.open(raw_path(data_dir(), load_lock(SOURCES_DIR, source.SOURCE_ID).get(f"land-water-{year}.tif").sha256)) as file:
        if file.crs.to_string() != source.CRS:
            raise ValueError(f"the map of {year} is not in {source.CRS}")
        found = file.read(1)
        part = np.full(shape, -1, np.float32)
        rasterio.warp.reproject(np.where(found == source.OUTSIDE, -1, found == source.WATER).astype(np.float32), part, src_transform=file.transform, src_crs=file.crs, src_nodata=-1,
                                dst_transform=place, dst_crs="EPSG:4326", dst_nodata=-1, resampling=rasterio.warp.Resampling.average)

    def drawn(what: BaseGeometry) -> np.ndarray:
        return rasterio.features.rasterize([what], shape, transform=place).astype(bool)

    return np.where(part < 0, drawn(today_water), part > 0.5) & ~drawn(courses())


MAPS: dict[str, Callable[[Grid, BaseGeometry], np.ndarray]] = {f"louisiana-{year}": partial(read, year) for year in source.FILES}
