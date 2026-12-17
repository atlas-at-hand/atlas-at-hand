"""The bare ground of Prague from the Czech terrain model DMR 5G (ČÚZK), as its image service gives it: the whole
plane every 10 metres and its middle every 5 metres."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from atlas.fetch import Download

SOURCE_ID = "cuzk-dmr5g-prague"
# S-JTSK / Krovak East North. The files call it a local system, so the reader names it.
CRS = "EPSG:5514"
NODATA = -9999.0
_SERVICE = "https://ags.cuzk.gov.cz/arcgis2/rest/services/dmr5g/ImageServer/exportImage"
# West, south, east and north, with a margin around the city's plane, and metres per cell. The service fails on a
# picture of more than about ten million cells, so the whole plane comes in a southern and a northern half.
SOUTH, NORTH = (-760_000, -1_059_500, -727_000, -1_043_000), (-760_000, -1_043_000, -727_000, -1_026_500)
INNER = (-747_300, -1_047_100, -738_700, -1_038_500)
FILES = {"prague-middle-5m.tif": (INNER, 5), "prague-south-10m.tif": (SOUTH, 10), "prague-north-10m.tif": (NORTH, 10)}


def _url(box: tuple[int, int, int, int], step: int) -> str:
    size = f"{(box[2] - box[0]) // step},{(box[3] - box[1]) // step}"
    return (f"{_SERVICE}?bbox={','.join(map(str, box))}&bboxSR=5514&imageSR=5514&size={size}&format=tiff&pixelType=F32"
            f"&noData={NODATA:.0f}&interpolation=RSP_BilinearInterpolation&f=image")


DOWNLOADS = [Download(name, _url(box, step), None) for name, (box, step) in FILES.items()]


def read(path: Path) -> tuple[np.ndarray, Affine, float]:
    """Heights north-up with NaN where the file has none, the file's transform and its metres per cell."""
    with rasterio.open(path) as source:
        data = source.read(1).astype(float)
        data[(data <= NODATA + 1) | (data > 9000)] = np.nan
        return data, source.transform, abs(source.transform.a)
