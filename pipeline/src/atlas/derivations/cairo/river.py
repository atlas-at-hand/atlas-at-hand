"""The Nile at Cairo in every age, and the valley that it waters between the deserts.

Its banks moved west by up to a kilometre and a half since the Arab conquest. content/cairo/geography.yaml has the
channels of each age as lines with widths, drawn by hand, and today's river is OpenStreetMap's.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Water that was not there before our time, and basins of plants.
SMALLEST = 4000


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river with its arms, and all water of today that is large enough to read as water."""
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    river = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def channel(points: list[list[float]]) -> BaseGeometry:
    """A course of which every point has its own width."""
    spots = [(place.spot(p[:2]), p[2] / 2) for p in points]
    line = shapely.LineString([s for s, _ in spots])
    at = [line.project(shapely.Point(s)) for s, _ in spots]
    reach = np.arange(0, line.length + 40, 40)
    # Rounder than straight pieces from one point to the next.
    x, y, wide = (np.interp(reach, at, values) for values in ([s[0] for s, _ in spots], [s[1] for s, _ in spots], [w for _, w in spots]))
    x, y, wide = (_soft(v) for v in (x, y, wide))
    rounds = [shapely.Point(a, b).buffer(w, 12) for a, b, w in zip(x, y, wide, strict=True)]
    return shapely.union_all([shapely.convex_hull(shapely.union_all([p, q])) for p, q in zip(rounds, rounds[1:], strict=False)])


def _soft(values: np.ndarray, over: int = 15) -> np.ndarray:
    padded = np.pad(values, over, mode="edge")
    return np.convolve(padded, np.ones(2 * over + 1) / (2 * over + 1), mode="valid")


def moved(points: np.ndarray, reach: float, wave: float) -> np.ndarray:
    """Points moved a little, the same place always the same way, with waves of about so many metres."""
    x, y = points.T / wave
    return points + reach * np.column_stack([np.sin(2.3 * y + 1.7 * np.sin(1.9 * x)) + 0.5 * np.sin(5.1 * y - 2.2 * x), np.sin(2.1 * x + 1.5 * np.sin(2.6 * y)) + 0.5 * np.sin(4.7 * x + 2.9 * y)]) / 1.5


def rough(shape: BaseGeometry, reach: float, wave: float) -> BaseGeometry:
    """An outline drawn by hand with edges as uneven as real ones. The same place always moves the same way, so neighbours still meet."""
    return shapely.make_valid(shapely.transform(shapely.segmentize(shape, wave / 6), lambda points: moved(points, reach, wave)))


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and all water until each year of the geography."""
    entry = geography["river"]
    south, north = (place.spot([lat, place.here().lon])[1] for lat in entry["between"])
    half = place.HALF
    beyond = river.intersection(shapely.union_all([shapely.box(-half, -half, half, south), shapely.box(-half, north, half, half)]))
    islands = shapely.union_all([place.area(points).buffer(-70).buffer(70) for points in entry["islands"]])
    canal = place.line(entry["canal"]["points"]).buffer(entry["canal"]["width"] / 2)
    ponds = {name: place.area(points).buffer(-60).buffer(60) for name, points in entry["ponds"].items()}
    window, ages = shapely.box(-half, -half, half, half), []
    for age in entry["ages"]:
        course = river if age.get("today") else shapely.union_all([beyond, *(channel(entry["channels"][name]) for name in age["channels"])]).difference(islands)
        parts = [course, *(ponds[name] for name in age.get("ponds", []))]
        if age.get("canal"):
            parts.append(canal)
        if wide := age.get("giza"):
            parts.append(channel([[*p, wide] for p in entry["giza"]]))
        if age.get("harbour"):
            parts.append(place.area(entry["harbour"]))
        ages.append((place.year(age["until"]), shapely.union_all(parts).intersection(window)))
    return Waters(whole, ages)


def valley(geography: dict) -> BaseGeometry:
    """The land that the river waters."""
    west, east = geography["valley"]["west"], geography["valley"]["east"]
    return rough(place.area([*west, *east[::-1]]).buffer(400).buffer(-800).buffer(400), 110, 700)


@dataclass
class Dry:
    """Tells from when on a place is land."""

    waters: Waters

    def __post_init__(self) -> None:
        for _, shape in self.waters.ages:
            shapely.prepare(shape)

    def since(self, at: shapely.Point) -> int | None:
        return max((until for until, shape in self.waters.ages if shape.contains(at)), default=None)


def relief(surface: ground.Ground, bare: ground.Ground, water: BaseGeometry, mounds: BaseGeometry) -> ground.Ground:
    """The bare ground with the river at its own level, and without the `mounds`, which are drawn as landmarks.

    The model of heights holds the pyramids as hills. What lies around them says how high the ground is under them.
    """
    grids = []
    for raw, grid, half, middle in ((surface.all, bare.all, place.HALF, (0.0, 0.0)), (surface.inner, bare.inner, place.INNER, surface.fine)):
        x, y = ground.centres(half, grid.shape[0], middle)
        wet = shapely.contains_xy(water, x.ravel(), y.ravel()).reshape(x.shape)
        out = grid.copy()
        if wet.any():
            # The river falls evenly towards the sea.
            slope, level = np.polyfit(y[wet], raw[wet], 1)
            out[wet] = slope * y[wet] + level
        hidden = shapely.contains_xy(mounds, x.ravel(), y.ravel()).reshape(x.shape) if mounds.area else np.zeros_like(wet)
        for mound in place.polygons(mounds):
            inside = hidden & shapely.contains_xy(mound, x, y)
            if not inside.any():
                continue
            ring = shapely.get_coordinates(mound.buffer(25).exterior.segmentize(25))
            cell = 2 * half / grid.shape[0]
            column, row = (np.clip(((v + half) / cell).astype(int), 0, grid.shape[0] - 1) for v in (ring[:, 0] - middle[0], middle[1] - ring[:, 1]))
            # A sloping plane through the ground around the mound.
            rows = np.column_stack([ring, np.ones(len(ring))])
            plane, *_ = np.linalg.lstsq(rows, out[row, column], rcond=None)
            out[inside] = plane[0] * x[inside] + plane[1] * y[inside] + plane[2]
        grids.append(out)
    return ground.Ground(*grids, surface.fine)
