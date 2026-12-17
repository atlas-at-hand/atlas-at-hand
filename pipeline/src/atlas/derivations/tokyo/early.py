"""What stood before Edo and is known only from finds and chronicles, shaped by the ground it stood on.

The banks of earth of the Edo clan's house and of Ōta Dōkan's castle follow the edge of the hill under the later castle,
as such banks followed the edge of the ground they guarded. The rice fields of the Yayoi period lie on the floor of the
valley below the bluff where their makers lived, in small fields between low banks, stepping down along the stream.
"""

from __future__ import annotations

import numpy as np
import shapely
from affine import Affine
from rasterio import features as raster_features
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place

STEP = 5.0  # Metres between the heights looked at.


def _area(ground, at: list[float], level: float, reach: float, above: bool) -> BaseGeometry | None:
    """The ground above or below a height that holds a place, within a reach of it, with the ground smoothed a little."""
    cx, cy = place.spot(at)
    n = int(2 * reach / STEP)
    xs, ys = cx - reach + (np.arange(n) + 0.5) * STEP, cy + reach - (np.arange(n) + 0.5) * STEP
    x, y = np.meshgrid(xs, ys)
    heights = ndimage.gaussian_filter(ground.at(x.ravel(), y.ravel()).reshape(x.shape), 12 / STEP)
    mask = heights > level if above else heights < level
    labels, _ = ndimage.label(mask)
    if not labels[n // 2, n // 2]:
        raise ValueError(f"No ground {'above' if above else 'below'} {level} m at {at}")
    mask = labels == labels[n // 2, n // 2]
    corner = Affine(STEP, 0, cx - reach, 0, -STEP, cy + reach)
    parts = [shapely.geometry.shape(s) for s, v in raster_features.shapes(mask.astype(np.uint8), mask=mask, transform=corner) if v]
    found = shapely.Polygon(max(parts, key=lambda p: p.area).exterior)
    return found.intersection(shapely.Point(cx, cy).buffer(reach * 0.95))


def banks(walls: list[dict], ground, water) -> None:
    """The line of each bank that follows the edge of a hill (`bluff`), a little inside it and away from the water of its
    time. `water` gives the water until a year."""
    for entry in walls:
        if not (bluff := entry.get("bluff")):
            continue
        hill = _area(ground, bluff["at"], bluff["level"], bluff["reach"], above=True)
        hill = hill.difference(water(place.year(entry["from"])).buffer(entry["width"] + 15))
        if "round" in bluff:
            hill = hill.intersection(shapely.Point(place.spot(bluff["at"])).buffer(bluff["round"]))
        hill = hill.buffer(-entry["width"] / 2).buffer(25).buffer(-25)
        hill = max(shapely.get_parts(hill), key=lambda p: p.area)
        entry["lines"] = [shapely.LineString(shapely.geometry.polygon.orient(hill.simplify(1.0)).exterior.coords)]


def paddies(entries: list[dict], ground, water: BaseGeometry) -> None:
    """Fields for each landmark of rice fields with a `valley`: its floor below a height, cut into small fields.

    The fields are longer along the valley than across it. Each lies level at the height of its highest corner, so they
    step down the valley as terraces do. Those at the edge of the floor follow it, and some there are left out, so that
    the fields end raggedly.
    """
    rng = np.random.default_rng(100)
    for entry in entries:
        valley = entry["shape"].get("valley")
        if not valley:
            continue
        x0, y0 = place.spot(entry["at"])
        turn = np.radians(valley["along"])
        along, across = np.array([np.sin(turn), np.cos(turn)]), np.array([np.cos(turn), -np.sin(turn)])
        # The fields reach farther along the valley than across it, and not evenly.
        angles = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        spread = valley["reach"] * (1 + 0.18 * np.sin(3 * angles + 1) + 0.1 * np.sin(5 * angles + 2))
        limit = shapely.Polygon(np.array([x0, y0]) + (spread * np.cos(angles))[:, None] * along + (spread * 0.65 * np.sin(angles))[:, None] * across)
        floor = _area(ground, entry["at"], valley["level"], valley["reach"] * 1.4, above=False).buffer(8).buffer(-8)
        floor = floor.intersection(limit).difference(water.buffer(4))
        stream = _stream(ground, (x0, y0), along, across, valley["reach"], floor)
        dry = floor.difference(stream.buffer(3)) if stream is not None else floor
        length, breadth = valley.get("field", [26, 12])
        reach = valley["reach"]
        u, v = np.meshgrid(np.arange(-reach, reach, length), np.arange(-reach, reach, breadth))
        u = u + (np.arange(u.shape[0])[:, None] % 2) * length / 2 + rng.uniform(-0.45, 0.45, u.shape) * length
        v = v + rng.uniform(-0.4, 0.4, v.shape) * breadth
        seeds = np.array([x0, y0]) + u.ravel()[:, None] * along + v.ravel()[:, None] * across
        cells = shapely.get_parts(shapely.voronoi_polygons(shapely.MultiPoint(seeds), extend_to=floor.envelope.buffer(50)))
        edge = floor.boundary
        fields = []
        for cell in cells:
            part = max(shapely.get_parts(cell.intersection(dry)), key=lambda p: p.area, default=None)
            if part is None or part.geom_type != "Polygon" or part.area < 0.4 * cell.area or (edge.distance(cell) < 20 and rng.random() < 0.4):
                continue
            ring = np.array(shapely.geometry.polygon.orient(part.simplify(0.5)).exterior.coords)[:-1]
            corners = ground.at(ring[:, 0], ring[:, 1])
            fields.append([round(float(corners.max()) + 0.1, 2), np.round(ring - [x0, y0], 1).tolist()])
        if not fields:
            raise ValueError(f"{entry['id']}: no rice fields fit on the valley floor")
        shape = {k: value for k, value in entry["shape"].items() if k != "valley"}
        minx, miny, maxx, maxy = dry.bounds
        shape.update(width=round(2 * max(abs(minx - x0), abs(maxx - x0)), 1), depth=round(2 * max(abs(miny - y0), abs(maxy - y0)), 1), fields=fields)
        if stream is not None:
            points = np.array(stream.coords)
            shape["stream"] = np.round(np.column_stack([points - [x0, y0], ground.at(points[:, 0], points[:, 1]) + 0.15]), 1).tolist()
        entry["shape"] = shape


def _stream(ground, middle: tuple[float, float], along: np.ndarray, across: np.ndarray, reach: float, floor: BaseGeometry) -> shapely.LineString | None:
    """The lowest line along a valley floor, smoothed: where its stream ran."""
    points = []
    for t in np.arange(-reach, reach, 15.0):
        offsets = np.arange(-150, 150, 5.0)
        xy = np.array(middle) + t * along + offsets[:, None] * across
        heights = ndimage.gaussian_filter1d(ground.at(xy[:, 0], xy[:, 1]), 2)
        points.append(xy[int(np.argmin(heights))])
    points = np.array(points)
    points = np.column_stack([ndimage.gaussian_filter1d(points[:, k], 2, mode="nearest") for k in (0, 1)])
    line = shapely.LineString(points).intersection(floor)
    parts = [p for p in shapely.get_parts(line) if p.geom_type == "LineString"]
    return max(parts, key=lambda p: p.length) if parts else None
