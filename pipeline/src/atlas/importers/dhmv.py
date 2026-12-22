"""The ground and the roofs of Bruges from the air: the second height model of Flanders (Digitaal Hoogtemodel
Vlaanderen II), measured by laser between 2013 and 2015.

Digitaal Vlaanderen serves it through a coverage service. Version 1.0.0 of its protocol answers with a plain GeoTIFF,
where version 2.0.1 wraps one in a MIME message, and squares of more than a few kilometres at 1 metre time out. The
atlas asks for the bare ground every 5 metres in 16 squares of 7 kilometres, for the surface with its roofs and trees in
the same squares, and for that surface every 2 metres over the old town. The service picks one of its 1-metre cells for
each, without averaging.

Heights count from the Belgian datum (TAW), the low water at Ostend, which lies about 2.33 metres below the mean sea.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "dhmv-2-bruges"
CRS = "EPSG:31370"
# Metres from the Belgian datum up to the mean sea.
SEA = 2.33
_URL = ("https://geo.api.vlaanderen.be/DHMV/wcs?SERVICE=WCS&VERSION=1.0.0&REQUEST=GetCoverage&COVERAGE={layer}"
        "&CRS=EPSG:31370&RESPONSE_CRS=EPSG:31370&BBOX={w},{s},{e},{n}&RESX={step}&RESY={step}&FORMAT=GEOTIFF")


@dataclass(frozen=True)
class Squares:
    """`count` by `count` squares of `side` metres from the corner at `west` and `south`, in Belgian Lambert 72."""

    name: str
    layer: str
    west: int
    south: int
    side: int
    count: int
    step: int

    @property
    def downloads(self) -> list[Download]:
        return [Download(f"{self.name}-{column}-{row}.tif",
                         _URL.format(layer=self.layer, step=self.step, w=self.west + column * self.side, e=self.west + (column + 1) * self.side,
                                     s=self.south + row * self.side, n=self.south + (row + 1) * self.side), None)
                for row in range(self.count) for column in range(self.count)]

    def read(self, find) -> tuple[np.ndarray, Affine]:
        """All squares as one grid from the north-west, in metres above the mean sea, NaN where nothing was measured.
        `find` gives the path of a file by its name."""
        cells = self.side // self.step
        whole = np.full((cells * self.count,) * 2, np.nan, dtype=np.float32)
        north = self.south + self.side * self.count
        for download in self.downloads:
            with rasterio.open(find(download.name)) as file:
                grid = file.read(1).astype(np.float32)
                if grid.shape != (cells, cells):
                    raise ValueError(f"{download.name}: {grid.shape} heights, expected {cells} by {cells}")
                grid[(grid == file.nodata) | (grid < -50) | (grid > 1000)] = np.nan
                row, column = round((north - file.transform.f) / self.step), round((file.transform.c - self.west) / self.step)
            whole[row:row + cells, column:column + cells] = grid - SEA
        return whole, Affine(self.step, 0, self.west, 0, -self.step, north)


GROUND = Squares("ground", "DHMVII_DTM_1m", 56_500, 203_300, 7_000, 4, 5)
SURFACE = Squares("surface", "DHMVII_DSM_1m", 56_500, 203_300, 7_000, 4, 5)
OLD_TOWN = Squares("old-town-surface", "DHMVII_DSM_1m", 66_200, 207_500, 4_000, 2, 2)
DOWNLOADS = [*GROUND.downloads, *SURFACE.downloads, *OLD_TOWN.downloads]


def paths(lock, data_dir: Path):
    """What `Squares.read` finds its files with."""
    from atlas.fetch import raw_path
    return lambda name: raw_path(data_dir, lock.get(name).sha256)
