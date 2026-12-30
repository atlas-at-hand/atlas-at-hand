"""The bare ground of Latvia every 20 metres, from airborne laser scanning in 2013 to 2019 (Latvian Geospatial Information Agency).

The agency serves one text file of 4.7 GB for the whole country, packed with 7-Zip into 399 MB. The archive holds one file in one
LZMA2 stream straight after its header of 32 bytes, which Python reads without another package. Quirks are in the
source-import skill.
"""

from __future__ import annotations

import lzma
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from atlas.fetch import Download

SOURCE_ID = "lgia-dtm-20m"
FILE = "DTM_Latvija_20m.7z"
DOWNLOADS = [Download(FILE, f"https://s3.storage.pub.lvdc.gov.lv/lgia-opendata/citi/dtm/{FILE}", None)]
# LKS-2020 / Latvia TM, x to the east and y to the north. Heights are in LAS-2000,5.
CRS = "EPSG:10306"
STEP = 20
SIGNATURE, START = b"7z\xbc\xaf\x27\x1c", 32
# Of the LZMA2 stream, from the archive's own header.
DICTIONARY = 2 << 23
CHUNK = 1 << 22


def read(path: Path, west: float, south: float, east: float, north: float) -> tuple[np.ndarray, float, float]:
    """The heights inside a box as rows from the north, with NaN where there are none, and the box's own west and north edge.

    The file is a list of points from the west to the east, read as far as the box, which takes about 20 seconds.
    """
    columns, rows = round((east - west) / STEP), round((north - south) / STEP)
    grid = np.full((rows, columns), np.nan)
    for x, y, z in _points(path, west, east):
        column, row = ((x - west) // STEP).astype(int), ((north - y) // STEP).astype(int)
        inside = (column >= 0) & (column < columns) & (row >= 0) & (row < rows)
        grid[row[inside], column[inside]] = z[inside]
    return grid, west, north


def _points(path: Path, west: float, east: float) -> Iterator[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    for lines in _lines(path):
        # The points come in columns from the west, each from the north.
        if float(lines[lines.rindex(b"\n", 0, len(lines) - 1) + 1 :].split()[0]) < west:
            continue
        if float(lines[: lines.index(b" ")]) > east:
            return
        yield tuple(np.array(lines.split(), float).reshape(-1, 3).T)


def _lines(path: Path) -> Iterator[bytes]:
    """The text in pieces of whole lines."""
    unpack = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "dict_size": DICTIONARY}])
    with path.open("rb") as file:
        if file.read(len(SIGNATURE)) != SIGNATURE:
            raise ValueError(f"{path} is not a 7-Zip archive")
        file.seek(START)
        rest = b""
        while not unpack.eof:
            piece = rest + unpack.decompress(file.read(CHUNK) if unpack.needs_input else b"", max_length=CHUNK * 4)
            end = piece.rfind(b"\n") + 1
            rest = piece[end:]
            if end:
                yield piece[:end]
        if rest.strip():
            yield rest.strip() + b"\n"
