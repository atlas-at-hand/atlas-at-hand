"""The bare ground of Warsaw from GUGiK's terrain model NMT, as sheets of 1 metre that are kept at 5 metres.

The sheets of the 1:5000 grid of the PL-1992 system, scanned with lasers in 2019, 2020 and 2025, that cover the city's
plane but its north-east corner. GUGiK's sheet index (the WFS NumerycznyModelTerenuEVRF2007/WFS/Skorowidze, layers
SkorowidzNMT2018 to 2026) lists them; the newest laser sheet of each place was taken. Each sheet is an ARC/INFO ASCII grid
of about 37 MB. A metre is far finer than the city's ground needs, so each is averaged to 5 metres while it is fetched
and kept as a GeoTIFF.
"""

from __future__ import annotations

import urllib.request
from functools import partial
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from atlas.fetch import USER_AGENT, Download

SOURCE_ID = "gugik-nmt-warsaw"
CRS = "EPSG:2180"
STEP = 5
_ROOT = "https://opendata.geoportal.gov.pl/NumDaneWys/NMT/"
SHEETS = (
    "73580/73580_1005269_7.171.21.3.asc",
    "72824/72824_860798_N-34-126-D-c-4-1.asc",
    "72824/72824_860800_N-34-126-D-c-4-2.asc",
    "72824/72824_860802_N-34-126-D-c-4-3.asc",
    "72824/72824_860804_N-34-126-D-c-4-4.asc",
    "72824/72824_860807_N-34-126-D-d-3-1.asc",
    "83233/83233_1744614_N-34-126-D-d-3-2.asc",
    "72824/72824_860809_N-34-126-D-d-3-3.asc",
    "83233/83233_1744615_N-34-126-D-d-3-4.asc",
    "83233/83233_1744616_N-34-126-D-d-4-1.asc",
    "83233/83233_1744617_N-34-126-D-d-4-2.asc",
    "83233/83233_1744618_N-34-126-D-d-4-3.asc",
    "83233/83233_1744619_N-34-126-D-d-4-4.asc",
    "83233/83233_1744620_N-34-127-C-c-3-1.asc",
    "83233/83233_1744621_N-34-127-C-c-3-2.asc",
    "83233/83233_1744622_N-34-127-C-c-3-3.asc",
    "83233/83233_1744623_N-34-127-C-c-3-4.asc",
    "83233/83233_1744624_N-34-127-C-c-4-1.asc",
    "83233/83233_1744625_N-34-127-C-c-4-3.asc",
    "82448/82448_1702799_N-34-127-C-d-4-1.asc",
    "82448/82448_1702800_N-34-127-C-d-4-2.asc",
    "82448/82448_1702801_N-34-127-C-d-4-3.asc",
    "82448/82448_1702802_N-34-127-C-d-4-4.asc",
    "72824/72824_860749_N-34-138-B-a-1-2.asc",
    "72824/72824_860751_N-34-138-B-a-1-4.asc",
    "72824/72824_860752_N-34-138-B-a-2-1.asc",
    "72824/72824_860753_N-34-138-B-a-2-2.asc",
    "72824/72824_860754_N-34-138-B-a-2-3.asc",
    "72824/72824_860755_N-34-138-B-a-2-4.asc",
    "72824/72824_860757_N-34-138-B-a-3-2.asc",
    "72824/72824_860759_N-34-138-B-a-3-4.asc",
    "72824/72824_860760_N-34-138-B-a-4-1.asc",
    "72824/72824_860761_N-34-138-B-a-4-2.asc",
    "72824/72824_860762_N-34-138-B-a-4-3.asc",
    "83233/83233_1744626_N-34-138-B-a-4-4.asc",
    "83233/83233_1744627_N-34-138-B-b-1-1.asc",
    "83233/83233_1744628_N-34-138-B-b-1-2.asc",
    "83233/83233_1744629_N-34-138-B-b-1-3.asc",
    "83233/83233_1744630_N-34-138-B-b-1-4.asc",
    "83233/83233_1744631_N-34-138-B-b-2-1.asc",
    "83233/83233_1744632_N-34-138-B-b-2-2.asc",
    "83233/83233_1744633_N-34-138-B-b-2-3.asc",
    "83233/83233_1744634_N-34-138-B-b-2-4.asc",
    "83233/83233_1744776_N-34-138-B-b-3-1.asc",
    "83233/83233_1744777_N-34-138-B-b-3-2.asc",
    "83233/83233_1744778_N-34-138-B-b-3-3.asc",
    "83233/83233_1744779_N-34-138-B-b-3-4.asc",
    "83233/83233_1744635_N-34-138-B-b-4-1.asc",
    "83233/83233_1744636_N-34-138-B-b-4-2.asc",
    "83233/83233_1744637_N-34-138-B-b-4-3.asc",
    "83233/83233_1744638_N-34-138-B-b-4-4.asc",
    "72824/72824_860764_N-34-138-B-c-1-2.asc",
    "83233/83233_1744640_N-34-138-B-c-1-4.asc",
    "72824/72824_860767_N-34-138-B-c-2-1.asc",
    "83233/83233_1744641_N-34-138-B-c-2-2.asc",
    "83233/83233_1744642_N-34-138-B-c-2-3.asc",
    "83233/83233_1744643_N-34-138-B-c-2-4.asc",
    "83233/83233_1744645_N-34-138-B-c-3-2.asc",
    "83233/83233_1744647_N-34-138-B-c-3-4.asc",
    "83233/83233_1744648_N-34-138-B-c-4-1.asc",
    "83233/83233_1744649_N-34-138-B-c-4-2.asc",
    "83233/83233_1744650_N-34-138-B-c-4-3.asc",
    "83233/83233_1744651_N-34-138-B-c-4-4.asc",
    "83233/83233_1744652_N-34-138-B-d-1-1.asc",
    "83233/83233_1744653_N-34-138-B-d-1-2.asc",
    "83233/83233_1744654_N-34-138-B-d-1-3.asc",
    "83233/83233_1744655_N-34-138-B-d-1-4.asc",
    "83233/83233_1744656_N-34-138-B-d-2-1.asc",
    "83233/83233_1744657_N-34-138-B-d-2-2.asc",
    "83233/83233_1744658_N-34-138-B-d-2-3.asc",
    "83233/83233_1744659_N-34-138-B-d-2-4.asc",
    "83233/83233_1744660_N-34-138-B-d-3-1.asc",
    "83233/83233_1744661_N-34-138-B-d-3-2.asc",
    "83233/83233_1744662_N-34-138-B-d-3-3.asc",
    "83233/83233_1744663_N-34-138-B-d-3-4.asc",
    "83233/83233_1744664_N-34-138-B-d-4-1.asc",
    "83233/83233_1744665_N-34-138-B-d-4-2.asc",
    "83233/83233_1744780_N-34-138-B-d-4-3.asc",
    "83233/83233_1744781_N-34-138-B-d-4-4.asc",
    "83233/83233_1744667_N-34-138-D-a-1-2.asc",
    "73113/73113_937628_N-34-138-D-a-1-4.asc",
    "83233/83233_1744668_N-34-138-D-a-2-1.asc",
    "73113/73113_937629_N-34-138-D-a-2-2.asc",
    "73113/73113_937630_N-34-138-D-a-2-3.asc",
    "73113/73113_937631_N-34-138-D-a-2-4.asc",
    "73113/73113_937633_N-34-138-D-a-3-2.asc",
    "73113/73113_937636_N-34-138-D-a-4-1.asc",
    "73113/73113_937637_N-34-138-D-a-4-2.asc",
    "73113/73113_937640_N-34-138-D-b-1-1.asc",
    "83233/83233_1744669_N-34-138-D-b-1-2.asc",
    "73113/73113_937641_N-34-138-D-b-1-3.asc",
    "73113/73113_937642_N-34-138-D-b-1-4.asc",
    "83233/83233_1744782_N-34-138-D-b-2-1.asc",
    "83233/83233_1744783_N-34-138-D-b-2-2.asc",
    "83233/83233_1744670_N-34-138-D-b-2-3.asc",
    "83233/83233_1744784_N-34-138-D-b-2-4.asc",
    "73113/73113_937643_N-34-138-D-b-3-1.asc",
    "73113/73113_937644_N-34-138-D-b-3-2.asc",
    "73113/73113_937647_N-34-138-D-b-4-1.asc",
    "83233/83233_1744671_N-34-138-D-b-4-2.asc",
    "83233/83233_1744675_N-34-139-A-a-1-1.asc",
    "83233/83233_1744676_N-34-139-A-a-1-2.asc",
    "83233/83233_1744677_N-34-139-A-a-1-3.asc",
    "83233/83233_1744678_N-34-139-A-a-1-4.asc",
    "83233/83233_1744679_N-34-139-A-a-2-1.asc",
    "83233/83233_1744680_N-34-139-A-a-2-3.asc",
    "83233/83233_1744681_N-34-139-A-a-3-1.asc",
    "83233/83233_1744682_N-34-139-A-a-3-2.asc",
    "83233/83233_1744683_N-34-139-A-a-3-3.asc",
    "83233/83233_1744684_N-34-139-A-a-3-4.asc",
    "83233/83233_1744685_N-34-139-A-a-4-1.asc",
    "83233/83233_1744686_N-34-139-A-a-4-2.asc",
    "83233/83233_1744687_N-34-139-A-a-4-3.asc",
    "83233/83233_1744688_N-34-139-A-a-4-4.asc",
    "82448/82448_1702806_N-34-139-A-b-2-2.asc",
    "83233/83233_1744689_N-34-139-A-b-3-1.asc",
    "83233/83233_1744690_N-34-139-A-b-3-2.asc",
    "83233/83233_1744691_N-34-139-A-b-3-3.asc",
    "83233/83233_1744692_N-34-139-A-b-3-4.asc",
    "83233/83233_1744693_N-34-139-A-b-4-3.asc",
    "83233/83233_1744694_N-34-139-A-b-4-4.asc",
    "83233/83233_1744695_N-34-139-A-c-1-1.asc",
    "83233/83233_1744696_N-34-139-A-c-1-2.asc",
    "83233/83233_1744697_N-34-139-A-c-1-3.asc",
    "83233/83233_1744698_N-34-139-A-c-1-4.asc",
    "83233/83233_1744699_N-34-139-A-c-2-1.asc",
    "83233/83233_1744700_N-34-139-A-c-2-2.asc",
    "83233/83233_1744701_N-34-139-A-c-2-3.asc",
    "83233/83233_1744702_N-34-139-A-c-2-4.asc",
    "83233/83233_1744703_N-34-139-A-c-3-1.asc",
    "83233/83233_1744704_N-34-139-A-c-3-2.asc",
    "83233/83233_1744785_N-34-139-A-c-3-3.asc",
    "83233/83233_1744705_N-34-139-A-c-3-4.asc",
    "83233/83233_1744706_N-34-139-A-c-4-1.asc",
    "83233/83233_1744707_N-34-139-A-c-4-2.asc",
    "83233/83233_1744708_N-34-139-A-c-4-3.asc",
    "83233/83233_1744709_N-34-139-A-c-4-4.asc",
    "83233/83233_1744786_N-34-139-A-d-1-1.asc",
    "83233/83233_1744710_N-34-139-A-d-1-2.asc",
    "83233/83233_1744711_N-34-139-A-d-1-3.asc",
    "83233/83233_1744712_N-34-139-A-d-1-4.asc",
    "83233/83233_1744713_N-34-139-A-d-2-1.asc",
    "83233/83233_1744714_N-34-139-A-d-2-2.asc",
    "83233/83233_1744715_N-34-139-A-d-2-3.asc",
    "83233/83233_1744716_N-34-139-A-d-2-4.asc",
    "83233/83233_1744717_N-34-139-A-d-3-1.asc",
    "83233/83233_1744718_N-34-139-A-d-3-2.asc",
    "83233/83233_1744719_N-34-139-A-d-3-3.asc",
    "83233/83233_1744720_N-34-139-A-d-3-4.asc",
    "83233/83233_1744721_N-34-139-A-d-4-1.asc",
    "83233/83233_1744723_N-34-139-A-d-4-3.asc",
    "83233/83233_1744730_N-34-139-C-a-1-1.asc",
    "83233/83233_1744731_N-34-139-C-a-1-2.asc",
    "83233/83233_1744787_N-34-139-C-a-1-3.asc",
    "83233/83233_1744788_N-34-139-C-a-1-4.asc",
    "83233/83233_1744732_N-34-139-C-a-2-1.asc",
    "83233/83233_1744733_N-34-139-C-a-2-2.asc",
    "83233/83233_1744734_N-34-139-C-a-2-3.asc",
    "83233/83233_1744735_N-34-139-C-a-2-4.asc",
    "83233/83233_1744736_N-34-139-C-a-3-1.asc",
    "83233/83233_1744737_N-34-139-C-a-3-2.asc",
    "83233/83233_1744740_N-34-139-C-a-4-1.asc",
    "83233/83233_1744741_N-34-139-C-a-4-2.asc",
    "83233/83233_1744744_N-34-139-C-b-1-1.asc",
    "83233/83233_1744745_N-34-139-C-b-1-2.asc",
    "83233/83233_1744746_N-34-139-C-b-1-3.asc",
    "83233/83233_1744747_N-34-139-C-b-1-4.asc",
    "83233/83233_1744748_N-34-139-C-b-2-1.asc",
    "73104/73104_935123_N-34-139-C-b-2-3.asc",
    "83233/83233_1744751_N-34-139-C-b-3-1.asc",
    "73104/73104_935125_N-34-139-C-b-3-2.asc",
    "73104/73104_935128_N-34-139-C-b-4-1.asc",
)


def _average(text: bytes) -> tuple[np.ndarray, Affine]:
    """A sheet's heights averaged over cells of STEP metres, on a grid shared by all sheets, NaN where it has none."""
    lines = text.split(b"\n", 6)
    head = {k.decode().lower(): float(v) for k, v in (line.split() for line in lines[:6])}
    cols, rows = int(head["ncols"]), int(head["nrows"])
    data = np.array(lines[6].split(), np.float32).reshape(rows, cols)
    data[data <= head["nodata_value"] + 1] = np.nan
    cell = head.get("cellsize", 1.0)
    west = head["xllcenter"] - cell / 2 if "xllcenter" in head else head["xllcorner"]
    south = head["yllcenter"] - cell / 2 if "yllcenter" in head else head["yllcorner"]
    north = south + rows * cell
    # Cut to cells whose corners lie at a multiple of STEP, the same in every sheet.
    left, top = int(round((-west) % STEP)), int(round(north % STEP))
    data = data[top:, left:]
    rows, cols = (data.shape[0] // STEP) * STEP, (data.shape[1] // STEP) * STEP
    blocks = data[:rows, :cols].reshape(rows // STEP, STEP, cols // STEP, STEP)
    filled = np.isfinite(blocks).sum(axis=(1, 3))
    with np.errstate(invalid="ignore"):
        mean = np.where(filled > STEP * STEP // 2, np.nansum(blocks, axis=(1, 3)) / np.maximum(filled, 1), np.nan)
    return mean.astype(np.float32), Affine(STEP, 0, west + left, 0, -STEP, north - top)


def crs(west: float) -> str:
    """A sheet's coordinate system: PL-1992, or a zone of PL-2000 where its eastings start with the zone's number, as
    some sheets of 2025 do."""
    return CRS if west < 1_000_000 else f"EPSG:{2171 + int(west // 1_000_000)}"


def _fetch(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        text = response.read()
    heights, transform = _average(text)
    with rasterio.open(target, "w", driver="GTiff", width=heights.shape[1], height=heights.shape[0], count=1, dtype="float32",
                       crs=crs(transform.c), transform=transform, nodata=np.nan, compress="deflate", predictor=3) as out:
        out.write(heights, 1)


DOWNLOADS = [Download(sheet.split("_")[-1].replace(".asc", f"-{STEP}m.tif"), _ROOT + sheet, None, write=partial(_fetch, _ROOT + sheet))
             for sheet in SHEETS]
