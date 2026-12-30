"""The sea around a city, today and before land was won from it.

Today's coastline is OpenStreetMap's. The earlier ones are today's without the land inside the areas drawn by hand in
content/<city>/geography.yaml, each of which was water until a year.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place
from atlas.derivations.common import worker_count
from atlas.importers.osm import Feature

# Smaller specks of land in the sea, in square metres, are rocks, piers or scraps of a lost quay. The islet of Maiden's Tower is larger.
SPECK = 800


def without_specks(water: BaseGeometry) -> BaseGeometry:
    specks = [shapely.Polygon(hole) for part in shapely.get_parts(water) for hole in part.interiors]
    return shapely.union_all([water, *(s.buffer(0.1) for s in specks if s.area < SPECK)])


def sea(features: list[Feature], inland: list, heights: ground.Ground) -> BaseGeometry:
    """The water beside the coastline, which the map draws with the land on its left, and the river mouths level with it."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    coast = [place.plane(f.shape) for f in features if f.tags.get("natural") == "coastline" and f.shape.geom_type == "LineString"]
    inside = [c for c in coast if c.intersects(window)]
    if not inside:
        return shapely.Polygon()
    areas = shapely.get_parts(shapely.polygonize([shapely.node(shapely.union_all([window.exterior, *(c.intersection(window) for c in inside)]))])).tolist()
    tree = shapely.STRtree(areas)
    votes = np.zeros(len(areas))
    for line in inside:
        corners = np.array(line.coords)
        middles, ahead = (corners[1:] + corners[:-1]) / 2, np.diff(corners, axis=0)
        long = np.hypot(*ahead.T)
        right = np.column_stack([ahead[:, 1], -ahead[:, 0]]) / np.maximum(long, 1e-9)[:, None]
        for side in (1, -1):
            spot, area = tree.query(shapely.points(middles + right * side * 0.5), predicate="within")
            np.add.at(votes, area, long[spot] * side)
    water = [a for a, vote in zip(areas, votes.tolist(), strict=True) if vote > 0]
    whole = shapely.union_all(water)
    for pond in inland:
        x, y = pond.representative_point().coords[0]
        if pond.distance(whole) < 30 and heights.at(x, y)[0] < 2.5:
            water.append(pond.buffer(1))
    return without_specks(shapely.union_all(water).buffer(3).buffer(-3))


@dataclass
class Shores:
    """Today's sea, and the land that was won from it with the year by which each piece was land."""

    today: BaseGeometry
    fills: list[tuple[int, BaseGeometry]]

    def before(self, year: int) -> BaseGeometry:
        """The water until a year."""
        won = [shape for made, shape in self.fills if made >= year]
        # Round the corners of the hand-drawn areas a little.
        return without_specks(shapely.union_all([self.today, *won]).buffer(5).buffer(-12).buffer(7))

    @property
    def years(self) -> list[int]:
        return sorted({made for made, _ in self.fills})

    def land_since(self, at: shapely.Point) -> int | None:
        """The year by which a place was land, if it was once water."""
        return max((made for made, shape in self.fills if shape.contains(at)), default=None)


@dataclass
class Waters:
    """A river of which old maps show the banks: today's water, and the whole water until each of some years."""

    today: BaseGeometry
    ages: list[tuple[int, BaseGeometry]]

    def before(self, year: int) -> BaseGeometry:
        return next(shape for until, shape in self.ages if year <= until)

    @property
    def years(self) -> list[int]:
        return [until for until, _ in self.ages]


def shores(water: BaseGeometry, entries: list[dict]) -> Shores:
    fills = []
    for entry in entries:
        shape = place.area(entry["area"]).difference(water)
        shapely.prepare(shape)
        fills.append((place.year(entry["year"]), shape))
    return Shores(water, fills)


def pictures(folder: Path, sea_: Shores | Waters) -> list[tuple[Path, list[BaseGeometry], list[dict]]]:
    """The pictures of the earlier shores, three to a file: each file, its waters and their entries for the index."""
    out, years = [], sea_.years
    for first in range(0, len(years), 3):
        group = years[first:first + 3]
        name = f"shores-{first // 3}.webp"
        entries = [{"until": year, "path": f"{folder.name}/{name}", "channel": i} for i, year in enumerate(group)]
        out.append((folder / name, [sea_.before(year) for year in group], entries))
    return out


def write(folder: Path, sea_: Shores | Waters) -> list[dict]:
    """Writes the pictures of the earlier shores and gives their entries for the index."""
    jobs = pictures(folder, sea_)
    paths, waters = [path for path, _, _ in jobs], [water for _, water, _ in jobs]
    # A city with many shores waits for them most of all, and a picture needs only its own water.
    if (workers := min(worker_count(), len(jobs))) > 1:
        with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("fork")) as pool:
            list(pool.map(ground.write_shores, paths, waters))
    else:
        for path, water in zip(paths, waters, strict=True):
            ground.write_shores(path, water)
    return [entry for _, _, entries in jobs for entry in entries]
