"""The ground of Olympia in three ages: the floor that people of antiquity walked on, the metres of mud that covered it, and the dig of today.

The satellites know only today's surface, in cells of 30 metres, too coarse to show the hollow of the dig. content/olympia/geography.yaml gives the
old floor as points with heights, which a smooth surface joins. Inside the dig that floor is the ground of antiquity and of today, and in between
the mud lies on it. In the valley around the dig the mud is still there, so there only antiquity lies lower. All depths are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.interpolate import RBFInterpolator

from atlas.derivations.city import ground, place
from atlas.derivations.delphi.relief import Terrace, cut

# How far the edge of the dig, and that of the mud in the valley, pass into the ground beside them, in metres.
EDGE, VALLEY = 14.0, 45.0
# Ground that lies this many metres above the old floor is a hill and not mud, wholly from the second figure on.
HILL = (6.0, 11.0)


class Floor:
    """The floor of antiquity between the points of the geography."""

    def __init__(self, entry: dict):
        self.dug, self.silted = place.area(entry["dug"]), place.area(entry["silted"])
        self.silt = float(entry["silt"])
        points = np.array([[*place.spot(p[:2]), p[2]] for p in entry["points"]])
        self.surface = RBFInterpolator(points[:, :2] / 100, points[:, 2], kernel="thin_plate_spline", smoothing=0.02)

    def at(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return self.surface(np.column_stack([x, y]) / 100)


def ages(today: ground.Ground, geography: dict) -> tuple[ground.Ground, ground.Ground, ground.Ground]:
    """The ground of antiquity, that under the mud, and today's, each with the terrace below the hill and the bed of the Kladeos of its time."""
    floor = Floor(geography["floor"])
    old, buried, now = [], [], []
    for grid, half in ((today.all, place.HALF), (today.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        west, south, east, north = floor.silted.union(floor.dug).buffer(120).bounds
        near = (x >= west) & (x <= east) & (y >= south) & (y <= north)
        points = shapely.points(x[near], y[near])
        level, here = floor.at(x[near], y[near]), grid[near]
        inside = _soft(floor.dug, points, EDGE)
        mud = np.clip((HILL[1] - (here - level)) / (HILL[1] - HILL[0]), 0, 1)
        valley = np.maximum(_soft(floor.silted, points, VALLEY) * mud, inside)
        ancient = here * (1 - valley) + np.minimum(here, level) * valley
        ancient = ancient * (1 - inside) + level * inside
        for grids, change in ((old, ancient), (buried, here * (1 - inside) + np.maximum(here, level + floor.silt) * inside), (now, here * (1 - inside) + level * inside)):
            out = grid.copy()
            out[near] = change
            grids.append(out)
    terraces, beds, old_beds = ([Terrace(e) for e in geography[key]] for key in ("terraces", "beds", "old_beds"))
    # Under the mud nothing of the terrace shows.
    return (cut(cut(ground.Ground(*old), terraces, 0.0), old_beds, 0.0), cut(ground.Ground(*buried), beds, 0.0), cut(cut(ground.Ground(*now), terraces, 0.0), beds, 0.0))


def _soft(shape: shapely.Geometry, points: np.ndarray, edge: float) -> np.ndarray:
    """1 inside a shape, 0 from `edge` metres outside it on."""
    share = np.clip(1 - shapely.distance(shape, points) / edge, 0, 1)
    return share * share * (3 - 2 * share)
