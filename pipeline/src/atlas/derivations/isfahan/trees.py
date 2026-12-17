"""Trees of Isfahan: plane trees, poplars and cypresses in the gardens and along the Chahar Bagh, rows of trees along the
canals that water the plain, orchards by the villages, and today's parks. None stands in the river's bed or in the desert.
Their places are drawn by chance, so they are an estimate."""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Plane trees and fruit trees are round, poplars and cypresses narrow.
GARDEN = {"round": 0.7, "cypress": 0.3}


def plant(green: list, avenues: list, geography: dict, valley: BaseGeometry, bed: BaseGeometry, canals: list, buildings: list[Building]) -> np.ndarray:
    trees = Planting(bed.buffer(6), buildings, seed=1596)
    rng = trees.rng
    trees.parks(green, {"round": 0.8, "cypress": 0.15, "pine": 0.05})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 220)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(9, 16) if kind == "cypress" else rng.uniform(8, 18), kind, first + int(rng.integers(0, 25)), min(last + int(rng.integers(0, 30)), place.NOW))
    rows(trees, geography, canals)
    orchards(trees, geography, valley)
    return trees.all()


def rows(trees: Planting, geography: dict, canals: list) -> None:
    """Plane trees along the Chahar Bagh and the other avenues of the gardens, and poplars and willows along the canals."""
    rng = trees.rng
    for street in geography["streets"]:
        if not street.get("trees"):
            continue
        # The trees may outlive the street of their time, as on the Chahar Bagh, which is paved today.
        line, first, last = place.line(street["points"]), place.year(street["from"]), place.year(street.get("trees_until", street["to"]))
        for offset in street["trees"]:
            at = float(rng.uniform(0, 8))
            while at < line.length:
                p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
                dx, dy = q.x - p.x, q.y - p.y
                trees.add(p.x - dy * offset, p.y + dx * offset, rng.uniform(10, 17), "round", first + int(rng.integers(3, 15)), last)
                at += float(rng.uniform(11, 16))
    # Poplars and willows close together on both banks of a canal, so that it reads as a line of trees and not as dots.
    for line, first, last in canals:
        at = float(rng.uniform(0, 8))
        while at < line.length:
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                if rng.random() < 0.8:
                    kind = "cypress" if rng.random() < 0.6 else "round"
                    trees.add(p.x - dy * 3.5 * side, p.y + dx * 3.5 * side, rng.uniform(7, 13), kind, first + int(rng.integers(0, 60)), last)
            at += float(rng.uniform(5, 9))


def orchards(trees: Planting, geography: dict, valley: BaseGeometry) -> None:
    """Orchards and groves near the villages, thinner far from them, and none outside the watered plain."""
    rng = trees.rng
    shapely.prepare(valley)
    for entry in geography["villages"]:
        x0, y0 = place.spot(entry["at"])
        begun = place.year(entry["levels"][0][0])
        for _ in range(int(rng.integers(3, 8))):
            turn, away = rng.uniform(0, 2 * np.pi), rng.uniform(150, 600)
            cx, cy = x0 + np.cos(turn) * away, y0 + np.sin(turn) * away
            start, end = begun + int(rng.integers(0, 120)), int(rng.integers(1950, 2400))
            for dx, dy in rng.normal(0, 40, (int(rng.integers(8, 30)), 2)):
                if valley.contains(shapely.Point(cx + dx, cy + dy)):
                    trees.add(cx + dx, cy + dy, rng.uniform(6, 11), "round", start, place.NOW if end > 2030 else end)
