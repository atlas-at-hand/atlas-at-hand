"""The bare ground around New York from USGS 3DEP, a model of the ground under buildings and trees measured by laser from
the air. Its tiles cover the water too, flattened near the sea's height, and the map draws the water itself at 0."""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import rasterio
from rasterio.merge import merge

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.fetch import raw_path
from atlas.importers import usgs_3dep_new_york as usgs


def heights(data_dir: Path, usgs: ModuleType = usgs) -> ground.Ground:
    """The two tiles as one raster, of New York or of the importer of another city's tiles (`usgs`). The 1/3 arc-second
    cells are about 10 metres, so the finer ground in the middle comes out at its full detail."""
    lock = city.lock(usgs.SOURCE_ID)
    tiles = [rasterio.open(raw_path(data_dir, lock.get(f"USGS_13_{t}.tif").sha256)) for t in usgs.TILES]
    try:
        lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
        margin = city.MARGIN
        data, transform = merge(tiles, bounds=(lon[0] - margin, lat[0] - margin, lon[1] + margin, lat[1] + margin), nodata=tiles[0].nodata)
        nodata = tiles[0].nodata
    finally:
        for tile in tiles:
            tile.close()
    grid = data[0].astype(float)
    grid[grid == nodata] = float("nan")
    return ground.heights([ground.Raster(grid, transform, usgs.CRS, usgs.STEP)])
