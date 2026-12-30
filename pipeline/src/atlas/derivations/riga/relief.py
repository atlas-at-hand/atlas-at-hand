"""The ground of Riga: Latvia's model of the bare ground every 20 metres (importers/lgia_dtm.py), with Copernicus where it has gaps."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.warp import transform

from atlas.derivations.city import ground, lock, place, terrain
from atlas.fetch import raw_path
from atlas.importers import lgia_dtm

# How far beyond the city's square the heights are read, in metres, since the model's grid is turned against it.
MARGIN = 900


def bare(data_dir: Path) -> ground.Ground:
    middle = place.here()
    (east,), (north,) = transform("EPSG:4326", lgia_dtm.CRS, [middle.lon], [middle.lat])
    reach, step = place.HALF + MARGIN, lgia_dtm.STEP
    west, south = ((round((v - reach) / step) * step) for v in (east, north))
    side = round(2 * reach / step) * step
    file = lock(lgia_dtm.SOURCE_ID).get(lgia_dtm.FILE)
    kept = data_dir / "derived" / f"riga-dtm-{file.sha256[:12]}-{west}-{south}-{side}.npy"
    if not kept.exists():
        grid, _, _ = lgia_dtm.read(raw_path(data_dir, file.sha256), west, south, west + side, south + side)
        kept.parent.mkdir(parents=True, exist_ok=True)
        np.save(kept, grid.astype("float32"))
    grid = np.load(kept).astype(float)
    raster = ground.Raster(grid, Affine(step, 0, west, 0, -step, south + side), lgia_dtm.CRS, step)
    return terrain.with_copernicus(ground.heights([raster], gaps=True), data_dir)
