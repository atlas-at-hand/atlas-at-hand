"""Polygons from ESRI shapefiles, read without GDAL's vector drivers, as atlas.importers.dams does."""

from __future__ import annotations

import io
import struct

import numpy as np

POLYGON = 5


def polygons(raw: bytes) -> list[tuple[np.ndarray, ...]]:
    """The rings of every polygon record, as arrays of x and y. Outer rings run clockwise, holes the other way."""
    out, file = [], io.BytesIO(raw)
    if struct.unpack("<i", raw[32:36])[0] != POLYGON:
        raise ValueError("not a shapefile of polygons")
    file.seek(100)
    while head := file.read(8):
        body = file.read(struct.unpack(">2i", head)[1] * 2)
        kind = struct.unpack("<i", body[:4])[0]
        if kind == 0:  # a record with no shape
            continue
        if kind != POLYGON:
            raise ValueError(f"a record of shape type {kind} among polygons")
        parts, points = struct.unpack("<2i", body[36:44])
        starts = [*struct.unpack(f"<{parts}i", body[44 : 44 + 4 * parts]), points]
        xy = np.frombuffer(body, "<f8", points * 2, 44 + 4 * parts).reshape(-1, 2)
        out.append(tuple(xy[a:b] for a, b in zip(starts, starts[1:], strict=False)))
    return out
