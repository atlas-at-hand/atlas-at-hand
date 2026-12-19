"""The sea, the harbours and Lake Mareotis at Alexandria in every age.

Today's coast and lakes are OpenStreetMap's. content/alexandria/geography.yaml has the changes drawn by hand: areas
that were water in some years (`water`) and land in others (`land`), and canals as lines with widths. Starting from
today's water, each change in its order adds its area while it is water and takes it away while it is land, so a later
one wins over an earlier one. Outside its years a change does nothing. That gives the isthmus that silted up around
the causeway, the royal quarter that sank into the Eastern Harbour, the quays and the Corniche won back from the sea,
the lake that dried out and was flooded again, and the canals.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.place import HALF, INNER
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water is a pool or a basin, not a lake.
SMALLEST = 8000
# Land that sank into the sea is drawn this many metres above the sea of its time while it is land. Its remains lie 5 to
# 7 metres under today's sea, which rose while the coast subsided, so the ground of those years is an assumption.
SUNK_GROUND = 2.0


def spans(entry: dict, key: str) -> list[tuple[int, int]]:
    return [(place.year(a), place.year(b)) for a, b in entry.get(key, [])]


def shape(entry: dict) -> BaseGeometry:
    """An area, or a canal of which every point has its own width."""
    if "area" in entry:
        # A shore drawn from a few points gets edges as uneven as a real one.
        return rough(place.area(entry["area"]), *entry["rough"]) if "rough" in entry else place.area(entry["area"])
    return channel(entry["points"])


class Changes:
    """Today's water and the changes of the geography, from which the water of any year follows."""

    def __init__(self, today: BaseGeometry, entries: list[dict]):
        self.today = today
        self.entries = [(shape(e), spans(e, "water"), spans(e, "land")) for e in entries]

    def water(self, year: int) -> BaseGeometry:
        out = self.today
        for area, wet, dry in self.entries:
            if any(a <= year < b for a, b in wet):
                out = out.union(area)
            elif any(a <= year < b for a, b in dry):
                out = out.difference(area)
        return out.buffer(3).buffer(-3)

    @property
    def years(self) -> list[int]:
        """The years in which something changes, before today."""
        found = {y for _, wet, dry in self.entries for span in (*wet, *dry) for y in span}
        return sorted(y for y in found if place.year("now") > y > place.here().first)

    def waters(self) -> Waters:
        """The whole water until each year in which it changes, each in a process of its own."""
        with ProcessPoolExecutor(len(self.years), mp_context=multiprocessing.get_context("fork")) as pool:
            return Waters(self.today, list(zip(self.years, pool.map(self.water, [until - 1 for until in self.years]), strict=True)))

    def sunk(self) -> BaseGeometry:
        """What is sea today and was land in some years."""
        return shapely.union_all([area.intersection(self.today) for area, _, dry in self.entries if dry]).buffer(0)


def write(folder: Path, waters: Waters, land: tuple) -> list[dict]:
    """As shores.write, with each picture in a process of its own, and land.webp beside them (ground.write_land's arguments)."""
    years = waters.years
    groups = [years[i:i + 3] for i in range(0, len(years), 3)]
    with ProcessPoolExecutor(len(groups) + 1, mp_context=multiprocessing.get_context("fork")) as pool:
        done = [pool.submit(ground.write_land, folder / "land.webp", *land)]
        done += [pool.submit(ground.write_shores, folder / f"shores-{i}.webp", [waters.before(y) for y in group]) for i, group in enumerate(groups)]
        for future in done:
            future.result()
    return [{"until": year, "path": f"{folder.name}/shores-{i}.webp", "channel": channel} for i, group in enumerate(groups) for channel, year in enumerate(group)]


def today(features: list[Feature], inland: list, sea: BaseGeometry) -> tuple[list, BaseGeometry]:
    """The lakes, and all water of today: the sea, and the lakes large enough to read as water."""
    lakes = [p for p in inland if p.area > SMALLEST and not p.within(sea.buffer(5))]
    return lakes, shapely.union_all([sea, *lakes]).buffer(2).buffer(-2)


def filled(surface: ground.Ground) -> ground.Ground:
    """Heights where the source has none, from the nearest cell that has one. Copernicus's tile east of 30 E is not in
    the shared source, and that strip lies where the ground fades into the map."""
    grids = []
    for grid in (surface.all, surface.inner):
        missing = np.isnan(grid)
        if missing.any():
            _, (rows, columns) = ndimage.distance_transform_edt(missing, return_indices=True)
            grid = grid[rows, columns]
        grids.append(grid)
    return ground.Ground(*grids)


def raised(heights: ground.Ground, sunk: BaseGeometry) -> ground.Ground:
    """The same ground with the land that sank at SUNK_GROUND, which the map draws at the sea's height while it is water."""
    grids = []
    for grid, half in ((heights.all, HALF), (heights.inner, INNER)):
        x, y = ground.centres(half, grid.shape[0])
        inside = shapely.contains_xy(sunk, x.ravel(), y.ravel()).reshape(x.shape)
        soft = ndimage.gaussian_filter(inside.astype(float), 1.0)
        grids.append(np.maximum(grid, SUNK_GROUND * np.clip(soft * 1.6, 0, 1)))
    return ground.Ground(*grids)


class Wet:
    """In which years a place was water, from the ages of a Waters and today's water after the last one."""

    def __init__(self, waters: Waters):
        self.spans, start = [], place.here().first
        for until, water in [*waters.ages, (place.NOW + 1, waters.today)]:
            shapely.prepare(water)
            self.spans.append((start, until, water))
            start = until

    def at(self, points: np.ndarray) -> list[list[tuple[int, int]]]:
        """The wet years of each point, in order."""
        out: list[list[tuple[int, int]]] = [[] for _ in points]
        for a, b, water in self.spans:
            for i in np.flatnonzero(shapely.contains_xy(water, points[:, 0], points[:, 1])).tolist():
                if out[i] and out[i][-1][1] == a:
                    out[i][-1] = (out[i][-1][0], b)
                else:
                    out[i].append((a, b))
        return out

    def since(self, x: float, y: float) -> int | None:
        """The year from which a place has been land, if it was water before."""
        wet = self.at(np.array([[x, y]]))[0]
        return wet[-1][1] if wet and wet[-1][1] <= place.NOW else None

    def dry(self, x: float, y: float, start: int, end: int) -> tuple[int, int] | None:
        """The longest part of some years in which a place was land."""
        best, at = None, start
        for a, b in [*self.at(np.array([[x, y]]))[0], (end, end)]:
            if min(a, end) - at > (best[1] - best[0] if best else 0):
                best = (at, min(a, end))
            at = max(at, b)
        return best


def on_land(buildings: list, wet: Wet) -> list:
    """Buildings without the years in which their ground was water: one that stood before ends when the water comes,
    and one that would stand in it begins when the land is back."""
    if not buildings:
        return buildings
    at = np.array([b.shape.centroid.coords[0] for b in buildings])
    out = []
    for b, spans_ in zip(buildings, wet.at(at), strict=True):
        for a, z in spans_:
            if b.start < a:
                b.end = min(b.end, a)
            elif b.start < z:
                b.start = z + b.seed % 12
        if b.end - b.start >= 4:
            out.append(b)
    return out
