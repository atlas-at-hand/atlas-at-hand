"""The ground of Pergamon: the contour lines of the excavators' map, the terraces that people cut into the hill, and the valley
of the Ketios before its dam.

The German Archaeological Institute's map draws every metre of height, but says none. It keeps the lines in four layers: those of
every ten metres, of the fives between them, of the other even metres and of the odd ones. So a line's layer says its last digit, and
the satellites' model of the surface, wrong by a metre or two, says the rest: first for the tens and fives, and then the ground that
these give says it for the lines between them. Around the map lies the satellites' ground.

content/pergamon/geography.yaml has the terraces, each with one height, the banks of the theatres as funnels, and the walls that hold
the terraces up. The ground is today's in every age but for the valley of the Ketios, where a lake lies since the dam.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.interpolate import LinearNDInterpolator
from shapely.geometry.base import BaseGeometry

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.derivations.delphi.relief import Terrace, cut, seated
from atlas.fetch import raw_path
from atlas.importers import pergamon_map

Heights = Callable[[np.ndarray], np.ndarray]

# The last digits of the heights that each layer of lines has, by the end of the layer's name.
DIGITS = {"10m": (0,), "05m": (5,), "02m": (2, 4, 6, 8), "01m": (1, 3, 7, 9)}
# The layers in the order in which they get their heights, and how many times each group is worked out.
ORDER = ((("10m", "05m"), 3), (("02m",), 1), (("01m",), 1))
LEVELS = {name: np.array([ten + digit for ten in range(0, 600, 10) for digit in digits], float) for name, digits in DIGITS.items()}
# Lines shorter than this say little. Corners closer than THIN to a line are left out of it, and it has a point every STEP metres.
SHORTEST, THIN, STEP = 15.0, 0.4, 22.0
# The survey passes into the satellites' ground over this many metres inside its frame.
SEAM = 260.0
# The survey's lines were drawn from a grid of about 30 metres, whose steps show as ripples on every slope. A blur of this many metres
# takes them out.
RIPPLES = 15.0
# The sides of the old valley meet its floor and each other without creases, over about this many metres.
SOFT = 25.0
# How far around today's lake the lines are not used, since the satellites saw the water and not the valley under it.
SHORE = 60.0
# The slope under the edge of a terrace that a wall holds is this many metres wide, and hidden in the wall.
THICK = 5.0


def surveyed(data_dir: Path, surface: ground.Ground, lake: BaseGeometry) -> tuple[Heights, BaseGeometry]:
    """The heights between the contour lines, and the frame of the survey."""
    file = raw_path(data_dir, city.lock(pergamon_map.SOURCE_ID).get(pergamon_map.FILE).sha256)
    lines: dict[str, list[np.ndarray]] = {name: [] for name in DIGITS}
    wet = lake.buffer(SHORE)
    shapely.prepare(wet)
    for feature in pergamon_map.read(file, pergamon_map.CONTOURS):
        shape = place.plane(feature.shape)
        for line in shapely.get_parts(shape.difference(wet) if wet.intersects(shape) else shape):
            if line.length >= SHORTEST:
                lines[feature.tags["layer"][-3:]].append(shapely.get_coordinates(shapely.segmentize(line.simplify(THIN), STEP)))
    return risen(lines, lambda points: surface.at(points[:, 0], points[:, 1]))


def risen(lines: dict[str, list[np.ndarray]], known: Heights) -> tuple[Heights, BaseGeometry]:
    """The heights between lines that say only their last digit. `known` is roughly right, and off from the lines by the same everywhere."""
    off, points, heights = 0.0, [], []
    for layers, rounds in ORDER:
        shapes = [(line, LEVELS[name]) for name in layers for line in lines[name]]
        # A line outside all those with heights stays out.
        some = [known(line[:: max(1, len(line) // 40)]) for line, _ in shapes]
        shapes, some = zip(*((shape, z) for shape, z in zip(shapes, some, strict=True) if not np.isnan(z).all()), strict=True)
        middle = np.array([np.nanmedian(z) for z in some])
        for _ in range(rounds):
            level = np.array([levels[np.argmin(np.abs(levels + off - z))] for z, (_, levels) in zip(middle, shapes, strict=True)])
            if rounds > 1:
                # The two measure from different seas, and the satellites saw the tops of bushes and houses.
                off = float(np.average(middle - level, weights=[len(line) for line, _ in shapes]))
        points += [line for line, _ in shapes]
        heights += [np.full(len(line), z + off) for (line, _), z in zip(shapes, level, strict=True)]
        known = LinearNDInterpolator(np.concatenate(points), np.concatenate(heights))
    return known, shapely.box(*shapely.MultiPoint(np.concatenate(points)).bounds)


def laid(heights: ground.Ground, survey: Heights, frame: BaseGeometry, lake: BaseGeometry) -> ground.Ground:
    """The satellites' ground with the survey's inside its frame, but for the lake and its shores, without the ripples of either."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        near = shapely.contains_xy(frame, x, y)
        points = np.column_stack([x[near], y[near]])
        spots = shapely.points(points)
        inside = np.minimum(shapely.distance(spots, frame.exterior) / SEAM, np.clip(shapely.distance(spots, lake) / SHORE - 1, 0, 1)).clip(0, 1)
        inside = inside * inside * (3 - 2 * inside)
        found = survey(points)
        inside[np.isnan(found)] = 0
        out = grid.copy()
        out[near] = grid[near] * (1 - inside) + np.nan_to_num(found) * inside
        grids.append(ndimage.gaussian_filter(out, RIPPLES * grid.shape[0] / (2 * half), mode="nearest"))
    return ground.Ground(*grids)


def dammed(heights: ground.Ground, geography: dict, lake: BaseGeometry, dam: BaseGeometry) -> tuple[ground.Ground, ground.Ground]:
    """The ground before the dam, and today's with the lake level. The old valley falls from its banks to the river, whose heights are estimates."""
    entry = geography["valley"]
    river = Terrace({"points": entry["river"], "width": entry["width"]})
    gone = shapely.union_all([lake, dam.buffer(entry["beside"])]).buffer(120).buffer(-90)
    edge = gone.boundary
    inland = float(np.median(heights.at(*shapely.get_coordinates(lake.buffer(-60).segmentize(50)).T)))
    before, after = [], []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        near = shapely.contains_xy(gone, x, y)
        points = shapely.points(x[near], y[near])
        bank = shapely.get_coordinates(shapely.line_interpolate_point(edge, shapely.line_locate_point(edge, points))) if edge.geom_type == "LineString" else _nearest(edge, points)
        high, low = heights.at(bank[:, 0], bank[:, 1]), river.height(points)
        to_river, to_bank = shapely.distance(river.shape, points), shapely.distance(edge, points)
        part = to_river / np.maximum(to_river + to_bank, 1e-6)
        old = grid.copy()
        old[near] = np.maximum(low, 0) * (1 - part) + np.maximum(high, low) * part
        old[near] = ndimage.gaussian_filter(old, SOFT * grid.shape[0] / (2 * half), mode="nearest")[near]
        before.append(old)
        wet = shapely.contains_xy(lake, x, y)
        new = grid.copy()
        new[wet] = inland
        after.append(new)
    return ground.Ground(*before), ground.Ground(*after)


def _nearest(edge: BaseGeometry, points: np.ndarray) -> np.ndarray:
    return shapely.get_coordinates(shapely.get_point(shapely.shortest_line(points, edge), 1))


def flattened(heights: ground.Ground, mounds: list[dict]) -> ground.Ground:
    """The ground without the tombs' mounds: inside each circle a plane through the ground along its edge."""
    grids = [heights.all.copy(), heights.inner.copy()]
    for entry in mounds:
        (east, north), reach = place.spot(entry["at"]), entry["radius"]
        around = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        ring = np.column_stack([np.cos(around), np.sin(around)]) * (reach + 6)
        plane, *_ = np.linalg.lstsq(np.column_stack([ring, np.ones(len(ring))]), heights.at(east + ring[:, 0], north + ring[:, 1]), rcond=None)
        for grid, half in zip(grids, (place.HALF, place.INNER), strict=True):
            x, y = ground.centres(half, grid.shape[0])
            dx, dy = x - east, y - north
            share = np.clip((reach + 14 - np.hypot(dx, dy)) / 14, 0, 1)
            grid[:] = grid * (1 - share) + (plane[0] * dx + plane[1] * dy + plane[2]) * share
    return ground.Ground(*grids)


def terraced(heights: ground.Ground, geography: dict) -> ground.Ground:
    """The ground with its terraces, level to the inner side of the walls that hold them, and with the banks of the theatres."""
    walls = shapely.union_all([place.line(w["points"]).buffer(THICK, cap_style="flat") for w in geography["retaining"]])
    shapes = []
    for entry in geography["terraces"]:
        terrace = Terrace(entry)
        terrace.shape = terrace.shape.difference(walls)
        shapes.append(terrace)
    heights = cut(heights, shapes, 0.0)
    for bank in geography["banks"]:
        heights = funnel(heights, **{**bank, "at": place.spot(bank["at"])})
    return heights


def funnel(heights: ground.Ground, name: str, at: tuple[float, float], inner: float, outer: float, low: float, high: float, facing: float, angle: float) -> ground.Ground:
    """The slope cut to the seats of a theatre: from `low` around the floor to `high` at the top row, over an angle on the far side from where it
    faces. Seats all around, as in an amphitheatre, stand free where the ground is lower."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        dx, dy = x - at[0], y - at[1]
        away = np.hypot(dx, dy)
        near = away < outer + 30
        behind = np.abs((np.degrees(np.arctan2(dx, dy)) - facing - 180 + 180) % 360 - 180)
        seat = low + (high - low) * np.clip((away - inner) / (outer - inner), 0, 1)
        # Its edges pass into the slope beside it.
        share = np.clip((outer + 14 - away) / 14, 0, 1) * np.where(away < inner, 1, np.clip((angle / 2 + 12 - behind) / 12, 0, 1))
        out = grid.copy()
        seat = np.minimum(seat - 0.6, grid) if angle >= 360 else seat - 0.6
        out[near] = (grid * (1 - share) + seat * share)[near]
        grids.append(out)
    return ground.Ground(*grids)


def levelled(heights: ground.Ground, floors: list[tuple], site: BaseGeometry) -> ground.Ground:
    """The ground made level under the landmarks, on the steep hill only a few metres beyond each."""
    near = [site.contains(shape.centroid) for shape, _ in floors]
    heights = ground.levelled(heights, [f for f, steep in zip(floors, near, strict=True) if not steep])
    return seated(heights, [f for f, steep in zip(floors, near, strict=True) if steep])
