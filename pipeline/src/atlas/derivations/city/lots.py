"""Outlines of a growing city, and the rules that cut its land into blocks and lots."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, inset, roofed
from atlas.derivations.city.place import polygons


def outlines(entries: list[dict]) -> list[tuple[int, BaseGeometry]]:
    """The ground built on by each year, every one holding those before it."""
    out: list[tuple[int, BaseGeometry]] = []
    whole: BaseGeometry = shapely.Polygon()
    for entry in entries:
        shapes = [place.area(points) for points in entry.get("areas", [])]
        shapes += [shapely.Point(place.spot(c["at"])).buffer(c["radius"], 8) for c in entry.get("circles", [])]
        whole = shapely.union_all([whole, *shapes])
        out.append((place.year(entry["year"]), whole))
    return out


class Growth:
    """When the city reached a place: some time between the last outline that leaves it out and the first that holds it."""

    def __init__(self, entries: list[dict], rng: np.random.Generator, before: int = 150):
        self.steps = [(year, prep(shape)) for year, shape in outlines(entries)]
        self.rng, self.before = rng, before

    def year(self, at: shapely.Point, rng: np.random.Generator | None = None) -> int | None:
        """Houses made in several processes each bring their own `rng`: a shared one would give each house a year that depends
        on which process happened to make it."""
        last = self.steps[0][0] - self.before
        for year, shape in self.steps:
            if shape.contains(at):
                return int((rng or self.rng).integers(last, year))
            last = year
        return None


def box_around(shape: shapely.Polygon) -> np.ndarray:
    """The four corners of the smallest rectangle around a shape, turned as it fits best.

    Shapely's own (2.2, GEOS 3.14) gives a rectangle without area for a few shapes in a hundred thousand, and a whole
    quarter of the city was lost with one of them.
    """
    ring = np.array(shape.convex_hull.exterior.coords)
    sides = np.diff(ring, axis=0)
    along = sides[np.hypot(*sides.T) > 1e-6]
    along = along / np.hypot(*along.T)[:, None]
    across = np.column_stack([-along[:, 1], along[:, 0]])
    u, v = ring @ along.T, ring @ across.T
    best = int(np.argmin(np.ptp(u, axis=0) * np.ptp(v, axis=0)))
    (u0, u1), (v0, v1) = ((w[:, best].min(), w[:, best].max()) for w in (u, v))
    return np.array([a * along[best] + b * across[best] for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])


def halves(shape: shapely.Polygon, target: float, gap: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """Cut across the longer side until the pieces are smaller than `target`, leaving `gap` metres between them."""
    waiting = [shape]
    while waiting:
        piece = waiting.pop()
        if piece.area < target * rng.uniform(0.75, 1.35):
            yield piece
            continue
        box = box_around(piece)
        a, b = box[1] - box[0], box[2] - box[1]
        long, wide = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
        corner = box[0]
        if np.hypot(*wide) < 1:
            continue
        cut = rng.uniform(0.4, 0.6)
        part = gap / 2 / np.hypot(*long)
        over = wide * 0.05
        kept = 0.0
        for start, end in ((-0.05, cut - part), (cut + part, 1.05)):
            p, q = corner + long * start, corner + long * end
            side = shapely.Polygon([p - over, q - over, q + wide + over, p + wide + over])
            for rest in polygons(piece.intersection(side)):
                kept += rest.area
                if rest.area > 25:
                    waiting.append(rest)
        # The gap takes a strip across the piece, and nothing else may go.
        if kept < piece.area - gap * np.hypot(*wide) * 1.01 - 1:
            raise ValueError(f"{piece.area - kept:.0f} square metres got lost between the lots")


def lots(area: BaseGeometry, *, block: float, lot: float, gap: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    for piece in polygons(area):
        for square in halves(piece, block, gap, rng):
            for plot in halves(square, lot, 0.0, rng):
                shape = clean(plot, 0.6)
                if shape is not None and shape.area > lot * 0.2 and 4 * np.pi * shape.area / shape.length**2 > 0.3:
                    yield shape


def courtyard(shape: shapely.Polygon, wing: float) -> shapely.Polygon:
    """The same house around a court, if it has four corners and room for one."""
    ring = np.array(shape.exterior.coords)[:-1]
    if len(ring) != 4:
        return shape
    inner = shapely.Polygon(inset(ring, wing))
    if not inner.is_valid or not inner.exterior.is_ccw or inner.area < 30 or not shape.contains(inner):
        return shape
    return shapely.Polygon(shape.exterior, [inner.exterior.coords[::-1]])


def lost_quarters(geography: dict, river: BaseGeometry, seed: int = 1870) -> list[Building]:
    """Quarters taken down since 1870, with small lots and narrow streets."""
    rng = np.random.default_rng(seed)
    out = []
    for quarter in geography["lost"]:
        start, end = place.year(quarter["from"]), place.year(quarter["to"])
        land = place.area(quarter["area"]).difference(river.buffer(5))
        for shape in lots(land, block=1700, lot=190, gap=5, rng=rng):
            building = Building(shape, "palazzo", rng.uniform(11, 18), start + int(rng.integers(-40, 40)), end - int(rng.integers(0, 4)), seed=int(rng.integers(1, 32000)))
            out.append(roofed(building, 0.36))
    return out
