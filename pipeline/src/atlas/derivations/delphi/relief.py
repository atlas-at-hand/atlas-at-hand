"""The ground of Delphi: the bare mountain as the satellites measured it, with the terraces that people cut into it.

The model of the surface has cells of 30 metres, so it knows the slope of the sanctuary but none of its steps. content/delphi/
geography.yaml gives each terrace as an area with one height, or as a strip along points that each have theirs, such as the Sacred
Way. The ground is level there and passes into the slope within MARGIN metres. Between two terraces it takes the height of the nearer one.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place

MARGIN = 8.0
# The cells of the finer ground are 6 metres wide, as wide as a treasury, so the level ground reaches this much farther than its floor.
EVEN = 4.0


def terraced(heights: ground.Ground, entries: list[dict]) -> ground.Ground:
    return cut(heights, [Terrace(e) for e in entries], 0.0)


def seated(heights: ground.Ground, floors: list[tuple]) -> ground.Ground:
    """The ground level under buildings that stand a few metres apart on a slope, each at its own height."""
    return cut(heights, [Terrace({"shape": shape, "z": z}) for shape, z in floors], EVEN)


def cut(heights: ground.Ground, shapes: list[Terrace], even: float) -> ground.Ground:
    margin = even + MARGIN
    grids = []
    for grid, half, middle in ((heights.all, place.HALF, (0.0, 0.0)), (heights.inner, place.INNER, heights.fine)):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        x, y = ground.centres(half, grid.shape[0], middle)
        near = np.zeros(grid.shape, bool)
        for t in shapes:
            west, south, east, north = t.shape.buffer(margin + step).bounds
            near |= (x >= west) & (x <= east) & (y >= south) & (y <= north)
        if not near.any():
            grids.append(out)
            continue
        points = shapely.points(x[near], y[near])
        away = np.array([shapely.distance(t.shape, points) for t in shapes])
        high = np.array([t.height(points) for t in shapes])
        weight = 1 / (away + 0.5) ** 4
        level = (weight * high).sum(axis=0) / weight.sum(axis=0)
        beside = np.clip((away.min(axis=0) - even) / max(MARGIN, step - even), 0, 1)
        beside = beside * beside * (3 - 2 * beside)
        out[near] = grid[near] * beside + level * (1 - beside)
        grids.append(out)
    return ground.Ground(*grids, heights.fine)


class Terrace:
    """A terrace with one height, or a strip that rises along a line."""

    def __init__(self, entry: dict):
        if "z" in entry:
            self.shape, self.line, self.z = entry.get("shape") or place.area(entry["area"]), None, float(entry["z"])
            return
        points = [p[:2] for p in entry["points"]]
        self.line = place.line(points)
        self.shape = self.line.buffer(entry["width"] / 2)
        self.at = np.array([self.line.project(shapely.Point(place.spot(p))) for p in points])
        self.heights = np.array([p[2] for p in entry["points"]], float)

    def height(self, points: np.ndarray) -> np.ndarray:
        if self.line is None:
            return np.full(len(points), self.z)
        return np.interp(shapely.line_locate_point(self.line, points), self.at, self.heights)


def retaining(entries: list[dict], heights: ground.Ground) -> list[dict]:
    """The walls that hold up a terrace, as landmarks.lines gives its walls: an even top, and a foot below the lowest ground beside them."""
    out = []
    for entry in entries:
        points = np.array(place.line(entry["points"]).segmentize(8).coords)
        around = [heights.at(points[:, 0] + dx, points[:, 1] + dy) for dx in (-6, 0, 6) for dy in (-6, 0, 6)]
        low = np.minimum(np.min(around, axis=0), entry["top"]) - 1.5
        high = np.full(len(points), float(entry["top"]))
        out.append({"kind": "wall", "name": entry["name"], "from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": entry["width"],
                    "height": round(float((high - low).max() - 1.5), 1), "surface": "travertine", "points": np.round(np.column_stack([points, low, high]), 1).tolist()})
    return out
