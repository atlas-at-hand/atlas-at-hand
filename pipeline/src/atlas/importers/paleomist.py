"""PaleoMIST 1.0 (Gowan et al. 2021): ice sheets, paleo-topography and sea level for the past 80,000 years.

PANGAEA serves everything as one zip of 3.7 GB. The atlas needs one netCDF-4 file
of 554 MB from it, deflated inside the zip, so `extract` asks for that entry's
bytes alone, inflates them, and checks the zip's own CRC-32 and size. Quirks are
in the source-import skill.
"""

from __future__ import annotations

import struct
import urllib.request
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import rasterio

from atlas.fetch import CHUNK, USER_AGENT, Download

SOURCE_ID = "paleomist-1.0"
ZIP_URL = "https://hs.pangaea.de/Maps/Global_Ice_Sheets/Gowan_ice_reconstruction.zip"


@dataclass(frozen=True)
class Entry:
    """A file in the zip, as its central directory gives it."""

    name: str
    offset: int  # of the local header
    compressed: int
    size: int
    crc32: int


GRID = Entry("ice_reconstruction/global_grid/reconstruction_0.25_degree.nc",
             654279053, 342350476, 554267505, 0x94A7900B)
README = Entry("ice_reconstruction/readme.txt", 3706035128, 2936, 7904, 0x3BD52981)
GRID_FILE, README_FILE = "reconstruction_0.25_degree.nc", "readme.txt"

# Slices the atlas takes, in ka before 1950. The file has 0 to 80 ka every 2.5 ka. The atlas starts
# 21,950 years before 1950, and 27.5 ka lets GAPSLIP records up to 26 ka, where ICE-7G_NA ends, have a value.
AGES_KA = tuple(i * 2.5 for i in range(12))
VARIABLES = ("paleo_topography", "base_topography", "ice_thickness", "sea_level")
# Densities for the flotation rule. The readme gives 910 kg/m3 for ice and none for sea water.
ICE_DENSITY, SEA_WATER_DENSITY = 910.0, 1028.0

Ranged = Callable[[int, int], bytes]


def http_range(url: str, start: int, end: int) -> bytes:
    """Bytes start to end, both included."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status != 206:
            raise RuntimeError(f"{url}: the server does not give parts of a file")
        return response.read()


def extract(entry: Entry, target: Path, read: Ranged, piece: int = 64 * CHUNK) -> None:
    """Write one deflated entry of a remote zip to `target`, from its bytes alone."""
    header = read(entry.offset, entry.offset + 29)
    signature, *_, name_length, extra_length = struct.unpack("<IHHHHHIIIHH", header)
    if signature != 0x04034B50:
        raise ValueError(f"{entry.name}: no zip header at {entry.offset}")
    start = entry.offset + 30 + name_length + extra_length
    name = read(entry.offset + 30, entry.offset + 29 + name_length).decode()
    if name != entry.name:
        raise ValueError(f"expected {entry.name} at {entry.offset}, found {name}")
    inflate, crc, size = zlib.decompressobj(-zlib.MAX_WBITS), 0, 0
    with target.open("wb") as out:
        for at in range(start, start + entry.compressed, piece):
            data = inflate.decompress(read(at, min(at + piece, start + entry.compressed) - 1))
            crc, size = zlib.crc32(data, crc), size + len(data)
            out.write(data)
        rest = inflate.flush()
        crc, size = zlib.crc32(rest, crc), size + len(rest)
        out.write(rest)
    if (crc, size) != (entry.crc32, entry.size):
        raise ValueError(f"{entry.name}: CRC-32 {crc:08x} and {size} bytes, the zip says {entry.crc32:08x} and {entry.size}")


def _download(file: str, entry: Entry) -> Download:
    return Download(file, f"{ZIP_URL}#{entry.name}", None, write=partial(extract, entry, read=partial(http_range, ZIP_URL)))


DOWNLOADS = [_download(GRID_FILE, GRID), _download(README_FILE, README)]


@dataclass(frozen=True)
class Slice:
    """One time step on the file's nodes: north to south from 90 to -90, west to east from -180 to 179.75.

    The file repeats -180 at 180. That column is dropped.
    """

    age_ka: float
    paleo_topography: np.ndarray  # metres above the slice's own sea level, ice included
    base_topography: np.ndarray  # the solid surface, metres above the slice's own sea level
    ice_thickness: np.ndarray  # grounded ice, metres
    sea_level: np.ndarray  # sea level of the slice minus today's, metres

    @property
    def lat(self) -> np.ndarray:
        rows = self.paleo_topography.shape[0]
        return np.linspace(90, -90, rows)

    @property
    def lon(self) -> np.ndarray:
        cols = self.paleo_topography.shape[1]
        return -180 + np.arange(cols) * 360 / cols


def ages(path: Path) -> list[float]:
    """Ages in ka before 1950 of each band, in band order. The file counts years since 1950."""
    with rasterio.open(f"netcdf:{path}:paleo_topography") as dataset:
        values = dataset.tags()["NETCDF_DIM_time_VALUES"].strip("{}").split(",")
    return [-float(v) / 1000 + 0.0 for v in values]


def read_slice(path: Path, age_ka: float) -> Slice:
    band = ages(path).index(age_ka) + 1
    grids = {}
    for name in VARIABLES:
        with rasterio.open(f"netcdf:{path}:{name}") as dataset:
            step = dataset.transform.a
            if dataset.transform.e != -step or abs(dataset.transform.c + 180 + step / 2) > 1e-9 \
                    or dataset.width != round(360 / step) + 1:
                raise ValueError(f"unexpected {name} grid {dataset.transform} {dataset.shape}")
            grid = dataset.read(band).astype("float32")
        if np.isnan(grid).any():
            raise ValueError(f"{name} has missing values at {age_ka} ka")
        grids[name] = grid[:, :-1]
    return Slice(age_ka=age_ka, **grids)
