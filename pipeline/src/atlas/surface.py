"""Surface classes (ocean, ice-free land, grounded ice, floating ice) on a global grid.

The four classes are the ones the datum-harmonization skill defines. This module
builds them from provider masks, places them on a north-up global grid, and
writes them as a Cloud Optimized GeoTIFF plus display images.
"""

from __future__ import annotations

from enum import IntEnum
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from PIL import Image
from rasterio.io import MemoryFile
from rasterio.shutil import copy as rio_copy


class SurfaceClass(IntEnum):
    OCEAN = 0
    LAND = 1
    GROUNDED_ICE = 2
    FLOATING_ICE = 3


CLASS_TAG = "0=ocean,1=ice-free land,2=grounded ice,3=floating ice"

# Display colours. The web legend reads them from the catalogue.
LAND_COLOUR = "#c9b48a"
GROUNDED_ICE_COLOUR = "#f4f8fb"
FLOATING_ICE_COLOUR = "#8fcbe3"


def classify(land_percent: np.ndarray, ice_percent: np.ndarray) -> np.ndarray:
    """Combine a land mask that excludes floating ice with an ice mask that includes it."""
    for name, mask in (("land", land_percent), ("ice", ice_percent)):
        if not np.isin(mask, (0, 100)).all():
            raise ValueError(f"{name} mask must hold only 0 and 100")
    land = land_percent == 100
    ice = ice_percent == 100
    classes = np.full(land.shape, SurfaceClass.OCEAN, dtype=np.uint8)
    classes[land & ~ice] = SurfaceClass.LAND
    classes[land & ice] = SurfaceClass.GROUNDED_ICE
    classes[~land & ice] = SurfaceClass.FLOATING_ICE
    return classes


def to_north_up(grid: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, Affine]:
    """Turn a south-to-north, 0-to-360 grid into a north-up grid starting at -180.

    Placement follows the coordinate values as written: latitude values are cell
    centres, and longitude values are cell west edges. That matches ICE-6G_C's
    10-minute files, whose registration is undocumented.
    """
    # Steps come from the grid size. Coordinates stored as float32 drift from
    # them by a few millionths of a degree, so they are checked, not used.
    lon_step, lat_step = 360 / len(lon), 180 / len(lat)
    if abs(lon[0]) > 1e-4 or not np.allclose(lon, np.arange(len(lon)) * lon_step, atol=1e-3):
        raise ValueError("longitude must start at 0 and step evenly round the whole globe")
    if not np.allclose(lat, -90 + (np.arange(len(lat)) + 0.5) * lat_step, atol=1e-3):
        raise ValueError("latitude must ascend in even steps from pole to pole")
    north_up = np.roll(grid[::-1, :], -(len(lon) // 2), axis=1)
    return north_up, Affine(lon_step, 0, -180.0, 0, -lat_step, 90.0)


def write_cog(path: Path, classes: np.ndarray, transform: Affine, tags: dict[str, str]) -> None:
    profile = {
        "driver": "GTiff", "dtype": "uint8", "count": 1, "nodata": 255,
        "width": classes.shape[1], "height": classes.shape[0],
        # Atlas convention. The source states no datum and models a spherical Earth.
        "crs": "EPSG:4326", "transform": transform,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with MemoryFile() as memory:
        with memory.open(**profile) as dataset:
            dataset.write(classes, 1)
            dataset.update_tags(classes=CLASS_TAG, **tags)
        with memory.open() as dataset:
            rio_copy(dataset, path, driver="COG", compress="deflate")


def write_display_images(classes: np.ndarray, land_path: Path, ice_path: Path) -> None:
    """Write the coastline layer (land, including ice-covered land) and the ice layer."""
    land = np.isin(classes, (SurfaceClass.LAND, SurfaceClass.GROUNDED_ICE)).astype(np.uint8)
    ice = np.zeros_like(classes)
    ice[classes == SurfaceClass.GROUNDED_ICE] = 1
    ice[classes == SurfaceClass.FLOATING_ICE] = 2
    _palette_png(land, [None, (LAND_COLOUR, 255)], land_path)
    _palette_png(ice, [None, (GROUNDED_ICE_COLOUR, 235), (FLOATING_ICE_COLOUR, 220)], ice_path)


def _palette_png(indices: np.ndarray, entries: list[tuple[str, int] | None], path: Path) -> None:
    palette, alpha = [], []
    for entry in entries:
        colour, opacity = entry if entry else ("#000000", 0)
        palette += [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
        alpha.append(opacity)
    image = Image.fromarray(indices, mode="P")
    image.putpalette(palette)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True, transparency=bytes(alpha))


def read_classes(path: Path) -> tuple[np.ndarray, Affine]:
    with rasterio.open(path) as dataset:
        return dataset.read(1), dataset.transform
