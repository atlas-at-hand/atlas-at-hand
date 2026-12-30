"""Trees of Meroë: thorn trees on the plain and along the dry stream beds, more of them in ancient times, and groves by the Nile.

Where each stood is drawn by chance. The nomination of the site to UNESCO sums up what is known: the plain was a savanna with acacias, greener than
today's, and Pliny wrote of forest near the city about 60 CE. Strabo has only a few date palms in the royal gardens. The
furnaces and kitchens of the city burned much wood, so trees are thinner around it while it was large. All years are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.delhi.trees import dry

# Thorn trees in a square kilometre of the plain by the metres from its middle, since people look there most.
DENSITY = ((0, 210), (3500, 190), (6000, 80), (13_000, 45))
# The share that still stands today, and when the others went.
LEFT, GONE = 0.3, (250, 1950)
# How far from the city's middle its people cut wood, and between which years.
CITY, CUT = (-1850.0, -100.0), (-450, 60)
# Groups of trees near the Nile, and how many metres from it hardly any stand.
GROUPS, FAR = 3000, 900
# Date palms were rare in ancient times and are common by the river today.
PALMS = ((-10_000, 0.12), (1200, 0.35), (1850, 0.55))


def plant(geography: dict, valley: BaseGeometry, waters: Waters, buildings: list[Building], bare: BaseGeometry) -> np.ndarray:
    """`bare` is the ground of ruins and of the pyramids' ridges, where nothing grows."""
    trees = Planting(shapely.Polygon(), buildings, seed=350)
    rng = trees.rng
    now, first = place.NOW, place.here().first
    for garden in geography["gardens"]:
        shape, start, end = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 160)), rng):
            trees.add(x, y, rng.uniform(5, 11), "palm" if rng.random() < garden.get("palms", 0.4) else "round", start + int(rng.integers(0, 12)), end)
    _savanna(trees, valley, bare, first, now)
    # Lines of trees along the dry stream beds.
    for bed in geography["wadis"]:
        line = place.line(bed["points"])
        for at in np.arange(0, line.length, 13):
            p = line.interpolate(at)
            if rng.random() < 0.8 and not bare.contains(p):
                end = now if rng.random() < 0.55 else int(rng.integers(600, 1960))
                trees.add(p.x + rng.normal(0, bed["spread"]), p.y + rng.normal(0, bed["spread"]), rng.uniform(3.5, 8), "round", first, end)
    before, today = waters.before(1000), waters.today
    shapely.prepare([valley, before, today])
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (GROUPS * 3, 2))):
        old, at = i % 2 == 0, shapely.Point(x, y)
        if not valley.contains(at) or rng.random() < min(0.97, 0.25 + (before if old else today).distance(at) / FAR):
            continue
        start, end = (int(rng.integers(first, first + 300)), int(rng.integers(250, 1500))) if old else (int(rng.integers(1100, 1900)), now)
        _group(trees, x, y, 30, int(rng.integers(5, 14)), start, end)
    for village in geography["villages"]:
        x, y = place.spot(village["at"])
        years = [place.year(year) for year, share in village["levels"] if share > 0]
        start, end = years[0], now if years[-1] > 1900 else years[-1] + 60
        for _ in range(int(village["radius"] / 14)):
            turn, reach = rng.uniform(0, 2 * np.pi), village["radius"] * rng.uniform(0.8, 1.5)
            _group(trees, x + np.cos(turn) * reach, y + np.sin(turn) * reach, 16, 4, start, end)
    # Trees that give shade by the houses of today.
    for b in buildings:
        if b.end == now and b.start > 1930 and 30 < b.shape.area < 300 and rng.random() < 0.16:
            cx, cy = b.shape.centroid.coords[0]
            turn, reach = rng.uniform(0, 2 * np.pi), rng.uniform(9, 17)
            trees.add(cx + np.cos(turn) * reach, cy + np.sin(turn) * reach, rng.uniform(4, 8), "palm" if rng.random() < 0.2 else "round", b.start, now)
    return dry(trees.all(), waters)


def _savanna(trees: Planting, valley: BaseGeometry, bare: BaseGeometry, first: int, now: int) -> None:
    rng = trees.rng
    most = max(d for _, d in DENSITY)
    x, y = rng.uniform(-place.HALF, place.HALF, (2, int(most * (place.HALF / 500) ** 2)))
    keep = rng.random(len(x)) < np.interp(np.hypot(x, y), *zip(*DENSITY, strict=True)) / most
    keep &= ~shapely.contains_xy(bare, x, y)
    # Fields and people keep the flood plain clear.
    keep &= ~shapely.contains_xy(valley, x, y) | (rng.random(len(x)) < 0.25)
    for px, py in zip(x[keep], y[keep], strict=True):
        spans = [(first, now if rng.random() < LEFT else int(rng.integers(*GONE)))]
        if rng.random() < 0.85 - np.hypot(px - CITY[0], py - CITY[1]) / 3800:
            cut = int(rng.integers(*CUT))
            spans = [(first, cut)] + ([(int(rng.integers(420, 640)), spans[0][1])] if spans[0][1] > 700 else [])
        tall = rng.uniform(2.8, 6.5)
        for start, end in spans:
            trees.add(px, py, tall, "round", start, end)


def _group(trees: Planting, x: float, y: float, wide: float, count: int, start: int, end: int) -> None:
    rng = trees.rng
    palms = next(share for since, share in reversed(PALMS) if start >= since)
    for dx, dy in rng.normal(0, wide, (count, 2)):
        kind = "palm" if rng.random() < palms else "round"
        trees.add(x + dx, y + dy, rng.uniform(7, 14) if kind == "palm" else rng.uniform(4, 9), kind, start, end)
