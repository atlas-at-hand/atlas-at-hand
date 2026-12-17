"""Trees of Delhi: neem, pipal and banyan by the villages and wells, the Mughal gardens, the avenues of New Delhi, today's parks,
and thorny scrub on the Ridge."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Most are round: neem, pipal, banyan, jamun, mango. The palms are date palms by the river and in gardens.
GARDEN = {"round": 0.85, "cypress": 0.15}


def plant(green: list, avenues: list, geography: dict, ridge: BaseGeometry, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1911)
    rng = trees.rng
    trees.parks(green, {"round": 0.94, "palm": 0.06})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 260)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(6, 10) if kind == "cypress" else rng.uniform(7, 14), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    roadside(trees, geography)
    scrub(trees, ridge, waters)
    country(trees, ridge, waters)
    return dry(trees.all(), waters)


def dry(rows: np.ndarray, waters, shortest: int = 10) -> np.ndarray:
    """Each tree in the longest part of its years in which neither the river nor a tank of that age covers it.

    The water of an age lasts from the end of the age before it until its own end. Today's water is the planting's.
    """
    x, y, start, end = rows[:, 0], rows[:, 1], rows[:, 4].astype(int), rows[:, 5].astype(int)
    spans, before = [], -10_000
    for until, shape in waters.ages:
        wet = shapely.contains_xy(shape.buffer(3), x, y)
        # The map shows an age's water in the years after the age before it, up to and with its own last year.
        spans.append((before + 1, until + 1, wet))
        before = until
    keep = np.ones(len(rows), bool)
    for i in np.flatnonzero(np.any([wet for _, _, wet in spans], axis=0)):
        cuts = sorted((lo, hi) for lo, hi, wet in spans if wet[i])
        free, at = [], int(start[i])
        for lo, hi in cuts:
            if lo > at:
                free.append((at, min(lo, int(end[i]))))
            at = max(at, hi)
        free.append((at, int(end[i])))
        first, last = max(free, key=lambda f: f[1] - f[0])
        if last - first < shortest:
            keep[i] = False
        else:
            rows[i, 4], rows[i, 5] = first, last
    return rows[keep]


def roadside(trees: Planting, geography: dict) -> None:
    """Shade trees along the old high roads, as the sultans and the Mughals had them planted, with gaps where they died."""
    rng = trees.rng
    for street in geography["streets"]:
        if not street.get("trees"):
            continue
        line, first, last = place.line(street["points"]), place.year(street["from"]), place.year(street["to"])
        at = float(rng.uniform(0, 20))
        while at < line.length:
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                if rng.random() < 0.75:
                    off = street["width"] / 2 + rng.uniform(3, 6)
                    trees.add(p.x - dy * off * side, p.y + dx * off * side, rng.uniform(8, 14), "round", first + int(rng.integers(5, 40)), last)
            at += float(rng.uniform(16, 30))


def scrub(trees: Planting, ridge: BaseGeometry, waters, count: int = 2400) -> None:
    """Low thorny trees on the rock of the Ridge, thicker since it was planted and kept as forest after 1913."""
    rng = trees.rng
    shapely.prepare(ridge)
    (x0, y0, x1, y1) = ridge.bounds
    for x, y in rng.uniform((x0, y0), (x1, y1), (count * 3, 2)):
        if not ridge.contains(shapely.Point(x, y)):
            continue
        late = rng.random() < 0.55
        start, end = (int(rng.integers(1915, 1960)), place.NOW) if late else (-999, place.NOW if rng.random() < 0.6 else int(rng.integers(1000, 1900)))
        trees.add(x, y, rng.uniform(3.5, 7.5), "round", start, end)


def country(trees: Planting, ridge: BaseGeometry, waters, count: int = 2200) -> None:
    """Groups of trees by wells, shrines and villages among the fields, and palms by the river."""
    rng = trees.rng
    shapely.prepare(ridge)
    ages = waters.ages
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
        if ridge.contains(shapely.Point(x, y)):
            continue
        for dx, dy in rng.normal(0, 30, (int(rng.integers(3, 11)), 2)):
            at = shapely.Point(x + dx, y + dy)
            start, end = (-999, int(rng.integers(-500, 1300))) if i % 4 == 0 else (int(rng.integers(-900, 1700)), int(rng.integers(1940, 2400)))
            # What was river grows no trees until it is land.
            if since := max((until for until, shape in ages if until > start and shape.contains(at)), default=None):
                start = since + int(rng.integers(5, 60))
            if end - start > 30:
                kind = "palm" if rng.random() < 0.08 else "round"
                trees.add(at.x, at.y, rng.uniform(7, 16), kind, start, min(end, place.NOW) if end < 2030 else place.NOW)
