"""The houses of Miami before today's.

The city's blocks, the year the town reached each, and the houses along their edges before today's come from the same
code as Los Angeles's (derivations/los_angeles/fabric.py), with the looks and the years of Miami here: houses of Dade
County pine, shops of brick and plaster downtown after the fires of the first years, the tiled and stuccoed houses of
the boom, and low houses of concrete blocks after the war. The Tequesta's villages, the plantation, the homesteads and
the railway workers' camp are laid out by rule at the places that history names. All of them are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.london.fabric import part
from atlas.derivations.moscow.waters import Dry


def looks(shape: shapely.Polygon, start: int, end: int, dense: bool, zones: dict, rng: np.random.Generator) -> Building:
    """A house of its time that is gone."""
    seed = int(rng.integers(1, 32000))
    middle = shape.centroid
    if dense:
        if start < 1903:
            return roofed(Building(shape, "wooden", rng.uniform(4.5, 8), start, end, seed=seed), 0.5)
        if start < 1922:
            return Building(shape, "plastered" if rng.random() < 0.55 else "redbrick", rng.uniform(6, 14), start, end, seed=seed)
        return Building(shape, "portland" if rng.random() < 0.5 else "plastered", rng.uniform(8, 26), start, end, seed=seed)
    if zones["overtown"].contains(middle) and start < 1940:
        # Rows of narrow wooden houses, rented out.
        return roofed(Building(part(shape, rng), "wooden", rng.uniform(3.2, 6), start, end, seed=seed), 0.6)
    if start < 1921:
        return roofed(Building(shape, "wooden", rng.uniform(3.4, 5.5), start, end, seed=seed), 0.55)
    if start < 1942:
        return roofed(Building(shape, "whitewashed", rng.uniform(3.6, 5.5), start, end, seed=seed), 0.4)
    return roofed(Building(shape, "whitewashed" if rng.random() < 0.5 else "jutaku", rng.uniform(3.2, 4.2), start, end, seed=seed), 0.28)


def on_land(houses: list[Building], dry: Dry) -> list[Building]:
    """Without houses in water, and with those on made land no older than the land."""
    out = []
    for b in houses:
        if won := dry.since(b.shape.centroid):
            b.start = max(b.start, won + 1)
        if b.end - b.start >= 3:
            out.append(b)
    return out


def villages(entries: list[dict], closed: BaseGeometry, seed: int = 499) -> list[Building]:
    """The Tequesta's villages: round and oval houses of posts under palm thatch, laid out by rule."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        years, shares = np.array([v for v, _ in entry["levels"]]), np.array([v for _, v in entry["levels"]], float)
        shape = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, y).buffer(entry["radius"], 12), 1.0, 0.7), rng.uniform(0, 180))
        found.append(Quarter(entry["name"], shape, years, shares, 420))
    return laid_out(found, closed, [], _hut, turns=(), rng=rng, lot=420, block=5000, lasts=(20, 50))


def _hut(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    ring = shape.representative_point().buffer(rng.uniform(3.0, 5.0), 3)
    hut = shapely.geometry.polygon.orient(shapely.affinity.scale(ring, 1.0, rng.uniform(0.7, 1.0)))
    return roofed(Building(hut, "hut", rng.uniform(1.8, 2.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)


def farms(entries: list[dict], closed: BaseGeometry, seed: int = 1870) -> list[Building]:
    """Houses outside the town before its streets, scattered around the places that history names."""
    rng = np.random.default_rng(seed)
    wet = shapely.prepared.prep(closed)
    out: list[Building] = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        first, last = place.year(entry["from"]), place.year(entry["to"])
        made: list[shapely.Polygon] = []
        for _ in range(entry["count"] * 20):
            if len(made) == entry["count"]:
                break
            px, py = rng.normal((x, y), entry["spread"] / 2)
            wide, deep = (4, 5) if entry.get("tents") else (5, 7) if entry.get("huts") else (rng.uniform(6, 11), rng.uniform(5, 9))
            shape = clean(place.rectangle(px, py, wide, deep, rng.uniform(0, 180)), 0.2)
            if shape is None or wet.intersects(shape.buffer(4)) or any(shape.distance(m) < 4 for m in made):
                continue
            made.append(shape)
            begun = first + (0 if last - first < 12 or 2 * len(made) <= entry["count"] else int(rng.integers(0, (last - first) // 3)))
            kind, height, pitch = ("plastered", 1.6, 1.0) if entry.get("tents") else ("hut", 2.0, 1.0) if entry.get("huts") else ("wooden", rng.uniform(2.8, 4), 0.7)
            out.append(roofed(Building(shape, kind, height, begun, last, seed=int(rng.integers(1, 32000)), paved=False), pitch))
    return out
