"""Reservoirs of the world with the year of their dams (Global Dam Watch, Lehner et al. 2024).

Quirks are in the source-import skill.
"""

from __future__ import annotations

import io
import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from atlas.fetch import Download

SOURCE_ID = "global-dam-watch-1.0"
FILE = "GDW_v1_0_shp.zip"
DOWNLOADS = [Download(FILE, "https://ndownloader.figshare.com/files/47913754", "5064cf2315ef6159d9133b03596e761a")]
LAYER = "GDW_v1_0_shp/GDW_reservoirs_v1_0"
COUNT = 35295
POLYGON = 5


@dataclass(frozen=True)
class Reservoir:
    name: str
    country: str
    # The year the dam was built, or one that it was built before. None where the source knows neither.
    year: int | None
    area_km2: float
    # In metres. None where the source does not know it.
    dam_height: float | None
    # A dam at the outlet of a natural lake.
    natural_lake: bool
    # Longitude and latitude. Holes are rings too.
    rings: tuple[np.ndarray, ...]


def table(raw: bytes) -> list[dict[str, str]]:
    """The rows of a dBASE file as text."""
    count, start, width = struct.unpack("<IHH", raw[4:12])
    fields, at = [], 1
    for i in range(32, start - 1, 32):
        size = raw[i + 16]
        fields.append((raw[i : i + 11].split(b"\0")[0].decode(), at, at + size))
        at += size
    rows = (raw[start + n * width : start + (n + 1) * width] for n in range(count))
    return [{name: row[a:b].decode("utf-8", "replace").strip() for name, a, b in fields} for row in rows]


def shapes(raw: bytes) -> list[tuple[np.ndarray, ...]]:
    """The rings of every polygon in a shapefile."""
    out, file = [], io.BytesIO(raw)
    file.seek(100)
    while head := file.read(8):
        body = file.read(struct.unpack(">2i", head)[1] * 2)
        if struct.unpack("<i", body[:4])[0] != POLYGON:
            raise ValueError("a reservoir is not a polygon")
        parts, points = struct.unpack("<2i", body[36:44])
        starts = [*struct.unpack(f"<{parts}i", body[44 : 44 + 4 * parts]), points]
        xy = np.frombuffer(body, "<f8", points * 2, 44 + 4 * parts).reshape(-1, 2)
        out.append(tuple(xy[a:b] for a, b in zip(starts, starts[1:])))
    return out


def read(path: Path) -> list[Reservoir]:
    with zipfile.ZipFile(path) as archive:
        rows, rings = table(archive.read(f"{LAYER}.dbf")), shapes(archive.read(f"{LAYER}.shp"))
    if not len(rows) == len(rings) == COUNT:
        raise ValueError(f"expected {COUNT} reservoirs, not {len(rows)} with {len(rings)} shapes")

    def known(text: str) -> float | None:
        return float(text) if text and float(text) > 0 else None

    return [Reservoir(row["RES_NAME"] or row["DAM_NAME"], row["COUNTRY"], int(year) if (year := known(row["YEAR_DAM"]) or known(row["PRE_YEAR"])) else None,
                      float(row["AREA_SKM"]), known(row["DAM_HGT_M"]), bool(row["LAKE_CTRL"]), shape) for row, shape in zip(rows, rings)]
