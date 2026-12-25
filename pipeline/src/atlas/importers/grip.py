"""GRIP4, the roads of today in one harmonised set (Meijer et al. 2018), for the whole world.

One zipped shapefile per region. `read_roads` reads the lines and their type as delivered. Quirks are in
.claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import struct
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from atlas.fetch import Download

SOURCE_ID = "grip4-2018"

_ZENODO = "https://zenodo.org/api/records/6420961/files/{}/content"
# North America, Central and South America, Africa, Europe, the Middle East with Central Asia, South and East Asia, and Oceania.
FILES = {
    "GRIP4_Region1_vector_shp.zip": "24680b88e7f58b973b267ecbc8a02618",
    "GRIP4_Region2_vector_shp.zip": "02b7eab418d81c141c37d7d619c58b51",
    "GRIP4_Region3_vector_shp.zip": "7c0c8786a442d26c389865c17acf79b8",
    "GRIP4_Region4_vector_shp.zip": "b8789bef5948390fbc29f2865c3d3592",
    "GRIP4_Region5_vector_shp.zip": "b5b24101119a53d971835fcb87a79ae2",
    "GRIP4_Region6_vector_shp.zip": "e2f3ec7515284cdc8b812a6a7e76e089",
    "GRIP4_Region7_vector_shp.zip": "25e1603fbd505bc6eb06059b2237e670",
}
# Africa, Europe, and the Middle East with Central Asia, which hold the Roman Empire and northern Europe.
OLD_WORLD = ("Region3", "Region4", "Region5")
DOWNLOADS = [Download(name, _ZENODO.format(name), md5) for name, md5 in FILES.items()]

# GP_RTP: 1 highways, 2 primary, 3 secondary, 4 tertiary and 5 local roads.
TYPES = (1, 2, 3, 4, 5)
POLYLINE = 3
_RECORDS = 200_000


@dataclass(frozen=True)
class Roads:
    """Some roads as delivered: the points of all their lines in one array, and where each line starts and ends in it."""

    points: np.ndarray
    starts: np.ndarray
    ends: np.ndarray
    # Of each line.
    type: np.ndarray
    # The country's number in ISO 3166.
    country: np.ndarray


def read_roads(path: Path) -> Iterator[Roads]:
    """All roads of a region, in chunks, since Europe's do not fit in a small computer's memory at once."""
    with zipfile.ZipFile(path) as zipped, TemporaryDirectory() as folder:
        name = next(n for n in zipped.namelist() if n.endswith(".shp")).removesuffix(".shp")
        numbers = _numbers(zipped.read(f"{name}.dbf"), ("GP_RTP", "GP_RCY"))
        index = np.frombuffer(zipped.read(f"{name}.shx"), ">i4", offset=100).reshape(-1, 2).astype(np.int64) * 2
        shapes = np.memmap(zipped.extract(f"{name}.shp", folder), np.uint8, "r")
        if int(shapes[32:36].view("<i4")[0]) != POLYLINE:
            raise ValueError(f"{path.name} is not a shapefile of lines")
        if len(index) != len(numbers["GP_RTP"]):
            raise ValueError(f"{path.name}: {len(index)} lines and {len(numbers['GP_RTP'])} rows")
        for at in range(0, len(index), _RECORDS):
            part = slice(at, at + _RECORDS)
            yield _lines(shapes, index[part], numbers["GP_RTP"][part], numbers["GP_RCY"][part])


def _lines(shapes: np.ndarray, index: np.ndarray, kind: np.ndarray, country: np.ndarray) -> Roads:
    # A record has 8 bytes of its own, then its type, a box, the numbers of parts and points, the parts and the points.
    base = int(index[0, 0])
    raw = np.asarray(shapes[base : int(index[-1].sum()) + 8])
    at = index[:, 0] - base + 8

    def whole(offsets: np.ndarray) -> np.ndarray:
        return raw[offsets[:, None] + np.arange(4)].copy().view("<i4")[:, 0].astype(np.int64)

    there = whole(at) == POLYLINE
    at, kind, country = at[there], kind[there], country[there]
    parts, points = whole(at + 36), whole(at + 40)
    line = np.repeat(np.arange(len(at)), parts)
    inside = np.arange(len(line)) - np.repeat(np.cumsum(parts) - parts, parts)
    before = np.cumsum(points) - points
    starts = before[line] + whole(at[line] + 44 + 4 * inside)
    ends = np.append(starts[1:], points.sum())
    begin = np.repeat(at + 44 + 4 * parts, points) + 16 * (np.arange(points.sum()) - np.repeat(before, points))
    xy = raw[begin[:, None] + np.arange(16)].copy().view("<f8")
    return Roads(xy, starts, ends, kind[line], country[line])


def _numbers(table: bytes, wanted: tuple[str, ...]) -> dict[str, np.ndarray]:
    """Columns of whole numbers from a dBase table."""
    rows, head, width = struct.unpack("<IHH", table[4:12])
    cells = np.frombuffer(table, np.uint8, rows * width, head).reshape(rows, width)
    out, field, at = {}, 32, 1
    while table[field] != 0x0D:
        name, size = table[field : field + 11].split(b"\0")[0].decode(), table[field + 16]
        if name in wanted:
            out[name] = np.ascontiguousarray(cells[:, at : at + size]).view(f"S{size}")[:, 0].astype(np.int64)
        at, field = at + size, field + 32
    return out
