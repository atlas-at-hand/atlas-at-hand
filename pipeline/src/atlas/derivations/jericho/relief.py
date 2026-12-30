"""The ground of Jericho, deep below the sea, and its mounds, which grew as houses fell and new ones rose on them.

The satellites know only today's surface, in cells of 30 metres that wear a mound down. Under each mound of content/jericho/geography.yaml
(`mounds`) the old floor of the plain is joined from the ground around it. The mound itself is a steep-sided table, `crown` metres high at its
fullest, of which each age has a share (`shares`, one for each of `ages`). Today's is what the satellites saw, but at least the share `today`. The
trenches of the diggers (`pits`) are cut into today's ground only. All of it lies inside the finer middle, so an age is stored as a small piece of that.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.mycenae.relief import bare

# The shared code takes land for something that lies above the sea, so the ground is lifted by so many metres while it works on it.
LIFT = 1000.0
# Cells around a mound that belong to its piece, so that nothing changes at the piece's edge.
MARGIN = 6
# How far the edge of a trench slopes, in metres.
EDGE = 5.0


def today(surface: ground.Ground, towns: BaseGeometry) -> ground.Ground:
    """The ground under today's houses and orchards."""
    lifted = bare(ground.Ground(surface.all + LIFT, surface.inner + LIFT, surface.fine), shapely.Polygon(), towns)
    return ground.Ground(lifted.all - LIFT, lifted.inner - LIFT, surface.fine)


class Ages:
    """The ground until each year of `years`, in order, and `now`, the ground after the last of them."""

    def __init__(self, heights: ground.Ground, geography: dict):
        entry = geography["ground"]
        self.years = [place.year(y) for y in entry["ages"]]
        shapes = [place.area(m["area"]) for m in entry["mounds"]]
        self.land = shapely.union_all(shapes)
        x, y = ground.centres(place.INNER, heights.inner.shape[0])
        spots = shapely.points(x, y)
        inside = [shapely.contains_xy(m, x.ravel(), y.ravel()).reshape(x.shape) for m in shapes]
        floor = plain(heights.inner, np.any(inside, axis=0))
        self.before, last = [ground.Ground(heights.all, heights.inner.copy(), heights.fine) for _ in self.years], heights.inner.copy()
        for cells, shape, mound in zip(inside, shapes, entry["mounds"], strict=True):
            deep = shapely.distance(shape.exterior, spots[cells]) / mound["slope"]
            table = mound["crown"] * np.clip(deep, 0, 1) ** 0.8 * (1 + 0.07 * np.sin(x[cells] / 23) * np.sin(y[cells] / 31))
            for grid, share in zip(self.before, mound["shares"], strict=True):
                grid.inner[cells] = floor[cells] + table * share
            last[cells] = np.maximum(last[cells], floor[cells] + table * mound["today"])
        self.now = ground.Ground(heights.all, dug(last, x, y, entry["pits"], floor), heights.fine)

    def of(self, year: int) -> ground.Ground:
        return next((g for until, g in zip(self.years, self.before, strict=True) if year < until), self.now)

    def spans(self) -> list[tuple[int, int, ground.Ground]]:
        starts = [place.here().first, *self.years]
        return list(zip(starts, [*self.years, place.NOW + 1], [*self.before, self.now], strict=True))

    def level(self, floors: list[list[tuple]]) -> None:
        """Make the ground of each age flat under its own buildings."""
        done = [ground.levelled(g, own, margin=8.0) for g, own in zip([*self.before, self.now], floors, strict=True)]
        self.before, self.now = done[:-1], done[-1]

    def write(self, folder: Path) -> list[dict]:
        """The pieces of the finer middle that differ from today's, for the index."""
        out = []
        for i, (until, age) in enumerate(zip(self.years, self.before, strict=True)):
            rows, columns = np.nonzero(np.abs(age.inner - self.now.inner) > place.here().step / 2)
            top, left = max(0, rows.min() - MARGIN), max(0, columns.min() - MARGIN)
            piece = age.inner[top:rows.max() + MARGIN + 1, left:columns.max() + MARGIN + 1]
            ground.write_heights(folder / f"mounds-{i}.webp", piece)
            out.append({"until": until, "patch": {"path": f"{folder.name}/mounds-{i}.webp", "at": [int(left), int(top)]}})
        return out


def plain(grid: np.ndarray, under: np.ndarray, rounds: int = 1500) -> np.ndarray:
    """The ground without what stands `under` its mounds: as smooth a surface as the ground around them allows."""
    out = grid.copy()
    for found in ndimage.find_objects(ndimage.label(under)[0]):
        window = tuple(slice(max(0, s.start - 1), s.stop + 1) for s in found)
        cells, inside = out[window].copy(), under[window]
        cells[inside] = cells[~inside].mean()
        for _ in range(rounds):
            mean = (np.roll(cells, 1, 0) + np.roll(cells, -1, 0) + np.roll(cells, 1, 1) + np.roll(cells, -1, 1)) / 4
            cells[inside] = mean[inside]
        out[window] = cells
    return out


def dug(grid: np.ndarray, x: np.ndarray, y: np.ndarray, pits: list[dict], floor: np.ndarray) -> np.ndarray:
    """The ground with the diggers' trenches cut into it, each down to so many metres over the old `floor` of the plain."""
    out = grid.copy()
    for pit in pits:
        shape = place.rectangle(*place.spot(pit["at"]), pit["width"], pit["depth"], pit["turn"])
        share = np.clip(1 - shapely.distance(shape, shapely.points(x, y)) / EDGE, 0, 1)
        out = np.where(share > 0, out * (1 - share) + np.minimum(out, floor + pit["over"]) * share, out)
    return out
