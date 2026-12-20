"""The bare ground of Kraków from GUGiK's terrain model NMT, as sheets of 1 metre that are kept at 5 metres.

The sheets of the 1:5000 grid of the PL-1992 system, scanned with lasers in 2023 and 2025, that cover the city's plane.
GUGiK's sheet index (the WFS NumerycznyModelTerenuEVRF2007/WFS/Skorowidze, layers SkorowidzNMT2023 and 2025) lists
them; the newest laser sheet of each place was taken. Each sheet is an ARC/INFO ASCII grid of about 37 MB. A metre is
far finer than the city's ground needs, so each is averaged to 5 metres while it is fetched and kept as a GeoTIFF.
"""

from __future__ import annotations

import io
import urllib.request
from functools import partial
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from atlas.fetch import USER_AGENT, Download

SOURCE_ID = "gugik-nmt-krakow"
CRS = "EPSG:2180"
STEP = 5
_ROOT = "https://opendata.geoportal.gov.pl/NumDaneWys/NMT/"
SHEETS = (
    "77532/77532_1356698_M-34-64-A-d-4-4.asc",
    "77532/77532_1356741_M-34-64-B-c-3-3.asc",
    "77532/77532_1356742_M-34-64-B-c-3-4.asc",
    "77532/77532_1356745_M-34-64-B-c-4-3.asc",
    "77532/77532_1356746_M-34-64-B-c-4-4.asc",
    "77532/77532_1356757_M-34-64-B-d-3-3.asc",
    "77532/77532_1356758_M-34-64-B-d-3-4.asc",
    "77532/77532_1356761_M-34-64-B-d-4-3.asc",
    "77532/77532_1356336_M-34-64-B-d-4-4.asc",
    "77532/77532_1356762_M-34-64-C-b-2-2.asc",
    "77532/77532_1356764_M-34-64-C-b-2-4.asc",
    "77520/77520_1352754_M-34-64-C-b-4-2.asc",
    "77520/77520_1352756_M-34-64-C-b-4-4.asc",
    "77520/77520_1352778_M-34-64-C-d-2-2.asc",
    "77520/77520_1352780_M-34-64-C-d-2-4.asc",
    "77520/77520_1352786_M-34-64-C-d-4-2.asc",
    "77520/77520_1352788_M-34-64-C-d-4-4.asc",
    "77532/77532_1356765_M-34-64-D-a-1-1.asc",
    "77532/77532_1356766_M-34-64-D-a-1-2.asc",
    "77532/77532_1356767_M-34-64-D-a-1-3.asc",
    "77532/77532_1356768_M-34-64-D-a-1-4.asc",
    "77532/77532_1356769_M-34-64-D-a-2-1.asc",
    "77532/77532_1356770_M-34-64-D-a-2-2.asc",
    "77532/77532_1356771_M-34-64-D-a-2-3.asc",
    "77532/77532_1356772_M-34-64-D-a-2-4.asc",
    "77520/77520_1352789_M-34-64-D-a-3-1.asc",
    "77520/77520_1352790_M-34-64-D-a-3-2.asc",
    "78992/78992_1476902_M-34-64-D-a-3-3.asc",
    "78992/78992_1476903_M-34-64-D-a-3-4.asc",
    "77520/77520_1352791_M-34-64-D-a-4-1.asc",
    "83137/83137_1729527_M-34-64-D-a-4-2.asc",
    "83137/83137_1729528_M-34-64-D-a-4-3.asc",
    "83137/83137_1729529_M-34-64-D-a-4-4.asc",
    "77532/77532_1356773_M-34-64-D-b-1-1.asc",
    "77532/77532_1356774_M-34-64-D-b-1-2.asc",
    "83137/83137_1729530_M-34-64-D-b-1-3.asc",
    "77532/77532_1356775_M-34-64-D-b-1-4.asc",
    "77532/77532_1356776_M-34-64-D-b-2-1.asc",
    "77532/77532_1356777_M-34-64-D-b-2-2.asc",
    "77532/77532_1356778_M-34-64-D-b-2-3.asc",
    "77532/77532_1356779_M-34-64-D-b-2-4.asc",
    "83137/83137_1729531_M-34-64-D-b-3-1.asc",
    "83137/83137_1729532_M-34-64-D-b-3-2.asc",
    "83137/83137_1729533_M-34-64-D-b-3-3.asc",
    "83137/83137_1729534_M-34-64-D-b-3-4.asc",
    "83137/83137_1729535_M-34-64-D-b-4-1.asc",
    "83137/83137_1729536_M-34-64-D-b-4-2.asc",
    "83137/83137_1729537_M-34-64-D-b-4-3.asc",
    "83137/83137_1729538_M-34-64-D-b-4-4.asc",
    "78992/78992_1476916_M-34-64-D-c-1-1.asc",
    "83137/83137_1729539_M-34-64-D-c-1-2.asc",
    "78992/78992_1476918_M-34-64-D-c-1-3.asc",
    "83137/83137_1729540_M-34-64-D-c-1-4.asc",
    "83137/83137_1729541_M-34-64-D-c-2-1.asc",
    "83137/83137_1729542_M-34-64-D-c-2-2.asc",
    "83137/83137_1729543_M-34-64-D-c-2-3.asc",
    "83137/83137_1729544_M-34-64-D-c-2-4.asc",
    "77520/77520_1352792_M-34-64-D-c-3-1.asc",
    "83137/83137_1729545_M-34-64-D-c-3-2.asc",
    "77520/77520_1352793_M-34-64-D-c-3-3.asc",
    "83137/83137_1729546_M-34-64-D-c-3-4.asc",
    "83137/83137_1729547_M-34-64-D-c-4-1.asc",
    "83137/83137_1729548_M-34-64-D-c-4-2.asc",
    "83137/83137_1729549_M-34-64-D-c-4-3.asc",
    "83137/83137_1729550_M-34-64-D-c-4-4.asc",
    "83137/83137_1729551_M-34-64-D-d-1-1.asc",
    "83137/83137_1729552_M-34-64-D-d-1-2.asc",
    "83137/83137_1729553_M-34-64-D-d-1-3.asc",
    "83137/83137_1729554_M-34-64-D-d-1-4.asc",
    "83137/83137_1729555_M-34-64-D-d-2-1.asc",
    "83137/83137_1729556_M-34-64-D-d-2-2.asc",
    "83137/83137_1729557_M-34-64-D-d-2-3.asc",
    "83137/83137_1729558_M-34-64-D-d-2-4.asc",
    "83137/83137_1729559_M-34-64-D-d-3-1.asc",
    "83137/83137_1729560_M-34-64-D-d-3-2.asc",
    "83137/83137_1729561_M-34-64-D-d-3-3.asc",
    "83137/83137_1729562_M-34-64-D-d-3-4.asc",
    "83137/83137_1729563_M-34-64-D-d-4-1.asc",
    "83137/83137_1729564_M-34-64-D-d-4-2.asc",
    "83137/83137_1729565_M-34-64-D-d-4-3.asc",
    "83137/83137_1729566_M-34-64-D-d-4-4.asc",
    "77524/77524_1354046_M-34-65-A-c-3-3.asc",
    "77524/77524_1354047_M-34-65-A-c-3-4.asc",
    "77524/77524_1354048_M-34-65-A-c-4-3.asc",
    "77524/77524_1354049_M-34-65-A-c-4-4.asc",
    "77524/77524_1354060_M-34-65-A-d-3-3.asc",
    "77524/77524_1354102_M-34-65-C-a-1-1.asc",
    "77524/77524_1354103_M-34-65-C-a-1-2.asc",
    "77524/77524_1354104_M-34-65-C-a-1-3.asc",
    "77524/77524_1354105_M-34-65-C-a-1-4.asc",
    "77524/77524_1354106_M-34-65-C-a-2-1.asc",
    "77524/77524_1354107_M-34-65-C-a-2-2.asc",
    "77524/77524_1354108_M-34-65-C-a-2-3.asc",
    "77524/77524_1354109_M-34-65-C-a-2-4.asc",
    "83137/83137_1729567_M-34-65-C-a-3-1.asc",
    "83137/83137_1729568_M-34-65-C-a-3-2.asc",
    "83137/83137_1729569_M-34-65-C-a-3-3.asc",
    "83137/83137_1729570_M-34-65-C-a-3-4.asc",
    "83137/83137_1729571_M-34-65-C-a-4-1.asc",
    "83137/83137_1729572_M-34-65-C-a-4-2.asc",
    "83137/83137_1729573_M-34-65-C-a-4-3.asc",
    "83137/83137_1729574_M-34-65-C-a-4-4.asc",
    "77524/77524_1354110_M-34-65-C-b-1-1.asc",
    "77524/77524_1354112_M-34-65-C-b-1-3.asc",
    "83137/83137_1729575_M-34-65-C-b-3-1.asc",
    "83137/83137_1729577_M-34-65-C-b-3-3.asc",
    "83137/83137_1729581_M-34-65-C-c-1-1.asc",
    "83137/83137_1729582_M-34-65-C-c-1-2.asc",
    "83137/83137_1729583_M-34-65-C-c-1-3.asc",
    "83137/83137_1729584_M-34-65-C-c-1-4.asc",
    "83137/83137_1729585_M-34-65-C-c-2-1.asc",
    "83137/83137_1729586_M-34-65-C-c-2-2.asc",
    "83137/83137_1729587_M-34-65-C-c-2-3.asc",
    "83137/83137_1729588_M-34-65-C-c-2-4.asc",
    "83137/83137_1729589_M-34-65-C-c-3-1.asc",
    "83137/83137_1729590_M-34-65-C-c-3-2.asc",
    "83137/83137_1729591_M-34-65-C-c-3-3.asc",
    "83137/83137_1729592_M-34-65-C-c-3-4.asc",
    "83137/83137_1729593_M-34-65-C-c-4-1.asc",
    "83137/83137_1729594_M-34-65-C-c-4-2.asc",
    "83137/83137_1729595_M-34-65-C-c-4-3.asc",
    "78128/78128_1406437_M-34-65-C-c-4-4.asc",
    "83137/83137_1729596_M-34-65-C-d-1-1.asc",
    "83137/83137_1729598_M-34-65-C-d-1-3.asc",
    "83137/83137_1729602_M-34-65-C-d-3-1.asc",
    "78128/78128_1406441_M-34-65-C-d-3-3.asc",
    "77520/77520_1352831_M-34-76-A-b-2-2.asc",
    "77520/77520_1352833_M-34-76-A-b-2-4.asc",
    "77536/77536_1356858_M-34-76-A-b-4-2.asc",
    "77536/77536_1356860_M-34-76-A-b-4-4.asc",
    "77520/77520_1352834_M-34-76-B-a-1-1.asc",
    "83137/83137_1729603_M-34-76-B-a-1-2.asc",
    "77520/77520_1352835_M-34-76-B-a-1-3.asc",
    "77520/77520_1352836_M-34-76-B-a-1-4.asc",
    "83137/83137_1729604_M-34-76-B-a-2-1.asc",
    "83137/83137_1729605_M-34-76-B-a-2-2.asc",
    "77520/77520_1352837_M-34-76-B-a-2-3.asc",
    "83137/83137_1729606_M-34-76-B-a-2-4.asc",
    "77536/77536_1356890_M-34-76-B-a-3-1.asc",
    "77536/77536_1356891_M-34-76-B-a-3-2.asc",
    "77536/77536_1356892_M-34-76-B-a-3-3.asc",
    "77536/77536_1356893_M-34-76-B-a-3-4.asc",
    "77536/77536_1356894_M-34-76-B-a-4-1.asc",
    "77536/77536_1356895_M-34-76-B-a-4-2.asc",
    "77536/77536_1356896_M-34-76-B-a-4-3.asc",
    "77536/77536_1356897_M-34-76-B-a-4-4.asc",
    "83137/83137_1729607_M-34-76-B-b-1-1.asc",
    "83137/83137_1729608_M-34-76-B-b-1-2.asc",
    "83137/83137_1729609_M-34-76-B-b-1-3.asc",
    "83137/83137_1729610_M-34-76-B-b-1-4.asc",
    "83137/83137_1729611_M-34-76-B-b-2-1.asc",
    "83137/83137_1729612_M-34-76-B-b-2-2.asc",
    "83137/83137_1729613_M-34-76-B-b-2-3.asc",
    "83137/83137_1729614_M-34-76-B-b-2-4.asc",
    "77536/77536_1356898_M-34-76-B-b-3-1.asc",
    "77536/77536_1356899_M-34-76-B-b-3-2.asc",
    "77536/77536_1356900_M-34-76-B-b-3-3.asc",
    "77536/77536_1356901_M-34-76-B-b-3-4.asc",
    "77536/77536_1356902_M-34-76-B-b-4-1.asc",
    "77536/77536_1356903_M-34-76-B-b-4-2.asc",
    "77536/77536_1356904_M-34-76-B-b-4-3.asc",
    "77536/77536_1356905_M-34-76-B-b-4-4.asc",
    "83137/83137_1729615_M-34-77-A-a-1-1.asc",
    "83137/83137_1729616_M-34-77-A-a-1-2.asc",
    "83137/83137_1729617_M-34-77-A-a-1-3.asc",
    "83137/83137_1729618_M-34-77-A-a-1-4.asc",
    "83137/83137_1729619_M-34-77-A-a-2-1.asc",
    "78128/78128_1406532_M-34-77-A-a-2-2.asc",
    "83137/83137_1729620_M-34-77-A-a-2-3.asc",
    "78128/78128_1406533_M-34-77-A-a-2-4.asc",
    "78128/78128_1406534_M-34-77-A-a-3-1.asc",
    "78128/78128_1406535_M-34-77-A-a-3-2.asc",
    "78132/78132_1408565_M-34-77-A-a-3-3.asc",
    "78132/78132_1408566_M-34-77-A-a-3-4.asc",
    "78128/78128_1406536_M-34-77-A-a-4-1.asc",
    "78128/78128_1406537_M-34-77-A-a-4-2.asc",
    "78132/78132_1408567_M-34-77-A-a-4-3.asc",
    "78132/78132_1408568_M-34-77-A-a-4-4.asc",
    "78128/78128_1406538_M-34-77-A-b-1-1.asc",
    "78128/78128_1406540_M-34-77-A-b-1-3.asc",
    "78128/78128_1406546_M-34-77-A-b-3-1.asc",
    "78132/78132_1408569_M-34-77-A-b-3-3.asc",
)


def _average(text: bytes) -> tuple[np.ndarray, Affine]:
    """A sheet's heights averaged over cells of STEP metres, on a grid shared by all sheets, NaN where it has none."""
    lines = text.split(b"\n", 6)
    head = {k.decode().lower(): float(v) for k, v in (line.split() for line in lines[:6])}
    cols, rows = int(head["ncols"]), int(head["nrows"])
    data = np.array(lines[6].split(), np.float32).reshape(rows, cols)
    data[data <= head["nodata_value"] + 1] = np.nan
    west, north = head["xllcenter"] - 0.5, head["yllcenter"] - 0.5 + rows
    # The metres' corners lie half a metre off whole numbers. Cut to cells whose corners lie at a multiple of STEP plus
    # that half metre, the same in every sheet.
    left, top = int(round((0.5 - west) % STEP)), int(round((north - 0.5) % STEP))
    data = data[top:, left:]
    rows, cols = (data.shape[0] // STEP) * STEP, (data.shape[1] // STEP) * STEP
    blocks = data[:rows, :cols].reshape(rows // STEP, STEP, cols // STEP, STEP)
    filled = np.isfinite(blocks).sum(axis=(1, 3))
    with np.errstate(invalid="ignore"):
        mean = np.where(filled > STEP * STEP // 2, np.nansum(blocks, axis=(1, 3)) / np.maximum(filled, 1), np.nan)
    return mean.astype(np.float32), Affine(STEP, 0, west + left, 0, -STEP, north - top)


def _fetch(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        text = response.read()
    heights, transform = _average(text)
    with rasterio.open(target, "w", driver="GTiff", width=heights.shape[1], height=heights.shape[0], count=1, dtype="float32",
                       crs=CRS, transform=transform, nodata=np.nan, compress="deflate", predictor=3) as out:
        out.write(heights, 1)


DOWNLOADS = [Download(sheet.split("_")[-1].replace(".asc", f"-{STEP}m.tif"), _ROOT + sheet, None, write=partial(_fetch, _ROOT + sheet))
             for sheet in SHEETS]


def read(path: Path) -> tuple[np.ndarray, Affine]:
    with rasterio.open(path) as source:
        return source.read(1).astype(float), source.transform
