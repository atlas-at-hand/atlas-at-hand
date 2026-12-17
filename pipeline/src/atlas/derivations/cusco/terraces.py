"""The Inca's terraces (andenes) on the slopes: walls of stone along the lines of equal height, with fields behind them.

content/cusco/geography.yaml draws where terraces lie, with how high each step is and the years they were kept. Their
walls follow today's ground, so each terrace is as wide as the slope makes it, and that is an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.importers.osm import Feature

CELL = 3.0


def _smooth(line: np.ndarray, rounds: int = 2) -> np.ndarray:
    """Chaikin's corner cutting, which turns the steps of the grid into curves."""
    for _ in range(rounds):
        a, b = line[:-1], line[1:]
        line = np.vstack([line[:1], np.column_stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]).reshape(-1, 2), line[-1:]])
    return line


def contours(area: BaseGeometry, heights: ground.Ground, step: float) -> list[shapely.LineString]:
    """Lines of equal height every `step` metres inside an area."""
    west, south, east, north = area.bounds
    columns, rows = int((east - west) / CELL) + 2, int((north - south) / CELL) + 2
    x, y = np.meshgrid(west + (np.arange(columns) + 0.5) * CELL, north - (np.arange(rows) + 0.5) * CELL)
    z = heights.at(x.ravel(), y.ravel()).reshape(x.shape)
    bands = np.floor(z / step).astype(np.int32)
    transform = Affine(CELL, 0, west, 0, -CELL, north)
    edges = [shapely.geometry.shape(s).boundary for s, _ in shapes(bands, transform=transform)]
    inside = area.buffer(-2)
    out = []
    for edge in shapely.get_parts(shapely.line_merge(shapely.union_all(edges).intersection(inside))):
        if edge.geom_type != "LineString" or edge.length < 30:
            continue
        line = _smooth(np.array(edge.simplify(CELL * 0.7).coords))
        out.append(shapely.LineString(line).simplify(0.8))
    return out


def walls(geography: dict, heights: ground.Ground, features: list[Feature]) -> tuple[list[dict], list[tuple[BaseGeometry, int, int]]]:
    """The terraces' walls for the index, and their land with its years.

    An entry gives its area by hand, or as an archaeological zone of OpenStreetMap (`osm`), which around Cusco are
    mostly terraces.
    """
    zones = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    lines, land = [], []
    for entry in geography["terraces"]:
        area = shapely.make_valid(zones[entry["osm"]]) if "osm" in entry else place.area(entry["area"])
        start, end = place.year(entry["from"]), place.year(entry["to"])
        tall = entry.get("height", entry["step"] * 0.8)
        for line in contours(area, heights, entry["step"]):
            points = np.array(line.segmentize(16).coords)
            base = heights.at(points[:, 0], points[:, 1])
            lines.append({"kind": "wall", "name": entry["name"], "from": start, "to": end, "width": entry.get("width", 1.2), "height": round(tall, 1),
                          "surface": entry.get("surface", "quartzite"), "points": np.round(np.column_stack([points, base - 1.2, base + tall]), 1).tolist()})
        land.append((area, start, end))
    return lines, land
