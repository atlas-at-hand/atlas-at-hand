"""The homes of El Tajín and of the land around it, of which nobody knows each here, so they are estimates.

What is known is where they stood and what they were like: groups of up to three houses around a yard, of cane and mud
under roofs of palm, on terraces and low hills beyond the streams, since the low ground floods (Jiménez Lara 2003, and the laser
survey of 2013). So each entry of `hills` in content/el_tajin/geography.yaml is a hill with a largest number of homes,
and the homes are put on its slopes by rule, facing down them, the nearest to the middle first. Around the city lay fields and hamlets
(`rural`), and after it the scattered hamlets of the Totonacs. Papantla, Coatzintla and Poza Rica are laid out by lots
(city/quarters.py) until today's outlines take over.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.monte_alban.fabric import _bearing, slopes
from atlas.derivations.tikal import fabric as tikal

# Metres between two homes, and the steepest ground that carried them.
SPACING, STEEPEST = 27.0, 0.5
# Metres of height between two rows of homes, which stood on terraces along the slope.
TERRACE = 7.0
# The length and the width of a house of one room, in metres.
LONG, WIDE = (5.5, 8.5), (3.6, 4.8)
# How far the houses stand from the middle of their yard, in metres.
YARD = (6.0, 8.0)
# From when houses near the church of Papantla had walls of stone and red tiles, how near, and from when others had roofs of iron.
STONE, NEAR, IRON = 1750, 260.0, 1930


def home(x: float, y: float, turn: float, times: list[tuple[int, int]], rng: np.random.Generator) -> list[Building]:
    """One to three houses around a yard. The later ones came as the family grew."""
    out = []
    count = int(rng.choice([1, 2, 3], p=[0.25, 0.45, 0.3]))
    for k, side in enumerate(rng.permutation(4)[:count].tolist()):
        a, gap = np.radians(turn + 90 * side), rng.uniform(*YARD) if count > 1 else 0.0
        shape = shapely.geometry.polygon.orient(place.rectangle(x + np.sin(a) * gap, y + np.cos(a) * gap, rng.uniform(*LONG), rng.uniform(*WIDE), turn + 90 * side + 180))
        for first, last in times:
            start = first + (int(rng.integers(15, 60)) if k else 0)
            while last - start >= 10:
                until = last if last - start < tikal.LASTS[1] else start + int(rng.integers(*tikal.LASTS))
                out.append(tikal.house(shape, start, min(until, last), False, rng))
                start = until
    return out


def _times(entry: dict, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
    years, shares = np.array([place.year(a) for a, _ in entry["levels"]]), np.array([s for _, s in entry["levels"]], float)
    first = place.here().first
    # The map raises a house over its first years, so those of the first year stand already.
    return [(start - 40 if start <= first + 25 else start, end) for start, end in tikal.spans(years, shares, rank, rng) if end - start >= 10]


def hills(entries: list[dict], heights: ground.Ground, closed: BaseGeometry, seed: int = 1300) -> tuple[list[Building], list[tuple[float, float, int, int]]]:
    """The homes of the city with their years, and the middle of each yard with its first year and its last."""
    rng = np.random.default_rng(seed)
    shapely.prepare(closed)
    out, lived, before = [], [], np.empty((0, 2))
    for hill in entries:
        (mx, my), reach = place.spot(hill["at"]), hill["reach"]
        n = int(reach // SPACING) + 1
        i, j = (v.ravel() for v in np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1)))
        x = mx + (i + (j % 2) * 0.5) * SPACING + rng.uniform(-8, 8, len(i))
        y = my + j * SPACING * 0.9 + rng.uniform(-8, 8, len(i))
        steep, turn = slopes(heights, x, y)
        # Up or down the slope to the nearest terrace.
        shift = np.clip((TERRACE / 2 - heights.at(x, y) % TERRACE) / np.maximum(steep, 0.12), -9, 9)
        x, y = x - np.sin(np.radians(turn)) * shift, y - np.cos(np.radians(turn)) * shift
        away = np.hypot(x - mx, y - my)
        keep = (away < reach) & (heights.at(x, y) > hill["above"]) & (steep < STEEPEST) & ~shapely.dwithin(closed, shapely.points(x, y), 13)
        x, y, away, turn = x[keep], y[keep], away[keep], turn[keep]
        taken, chosen = before.tolist(), []
        for at in np.argsort(away / reach + rng.uniform(0, 0.8, len(x))).tolist():
            if len(chosen) == hill["homes"]:
                break
            if all(np.hypot(x[at] - a, y[at] - b) > SPACING * 0.85 for a, b in taken):
                chosen.append(at)
                taken.append([x[at], y[at]])
        before = np.array(taken)
        for rank, at in enumerate(chosen):
            if times := _times(hill, (rank + 0.5) / len(chosen), rng):
                lived.append((float(x[at]), float(y[at]), times[0][0], times[-1][1]))
                out += home(float(x[at]), float(y[at]), float(turn[at]) + rng.uniform(-14, 14), times, rng)
    return out, lived


def rural(geography: dict, heights: ground.Ground, closed: BaseGeometry, city: list[tuple], seed: int = 1200) -> tuple[list[Building], list[tuple[float, float, int, int]]]:
    """Hamlets and single homes by chance on ground that is not steep, as many as each ring says."""
    rng = np.random.default_rng(seed)
    shut, homes = prep(closed), cKDTree(np.array([row[:2] for row in city]))
    out, lived = [], []
    for ring in geography["rural"]:
        inner, outer = ring["from"], min(ring["until"], place.HALF * 1.4)
        middle, edge = place.spot(ring["at"]), place.HALF * 0.97
        count = int(rng.poisson(ring["groups"] * (2 * edge) ** 2 / 1e6))
        x, y = rng.uniform(-edge, edge, (2, count))
        away = np.hypot(x - middle[0], y - middle[1])
        steep, turn = slopes(heights, x, y)
        good = (away >= inner) & (away < outer) & (steep < STEEPEST * 0.6) & (homes.query(np.column_stack([x, y]))[0] > 70)
        for at in np.flatnonzero(good).tolist():
            if shut.intersects(shapely.Point(x[at], y[at]).buffer(16)):
                continue
            if times := _times(ring, rng.random(), rng):
                # A family's houses, and now and then those of its kin beside them.
                for k in range(1 + int(rng.random() < 0.35)):
                    px, py = float(x[at]) + 32 * k, float(y[at]) + float(rng.uniform(-12, 12)) * k
                    if k and shut.intersects(shapely.Point(px, py).buffer(16)):
                        continue
                    lived.append((px, py, times[0][0], times[-1][1]))
                    out += home(px, py, float(turn[at]) + rng.uniform(-20, 20), times, rng)
    return out, lived


def towns(geography: dict, closed: BaseGeometry, seed: int = 1570) -> list[Building]:
    """One house on each lot of the towns: cane and palm leaves, later stone and tiles around the church, and at last blocks and iron."""
    church = np.array(place.spot(geography["towns"][0]["middle"]))

    def build(_: Quarter, lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        at, turn = lot.representative_point(), _bearing(lot)

        def walls(long: tuple[float, float], wide: tuple[float, float]) -> shapely.Polygon:
            return shapely.geometry.polygon.orient(place.rectangle(at.x, at.y, rng.uniform(*wide), rng.uniform(*long), turn))

        seed = int(rng.integers(1, 32000))
        if start >= STONE and start < IRON and np.hypot(*(np.array(at.coords[0]) - church)) < NEAR:
            return roofed(Building(walls((13, 19), (8, 11)), "courtyard", float(rng.uniform(3.6, 4.6)), start, end, seed=seed), 0.42)
        if start < IRON:
            return tikal.house(walls(tikal.LONG, tikal.WIDE), start, end, False, rng)
        return roofed(Building(walls((8, 13), (6, 9)), "jutaku", float(rng.uniform(2.7, 3.4)), start, end, seed=seed), 0.45)

    return laid_out(quarters(geography["towns"]), closed, [], build, turns=(STONE, IRON), rng=np.random.default_rng(seed), lot=600, block=5200, lasts=(45, 110), gap=8)
