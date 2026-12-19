"""Trees of Los Angeles: the willows and sycamores along the river and the oaks of the hills before the city, today's
parks, the palms planted along avenues from the 1900s, and the shade trees of the yards and streets of each block from
some years after the city reached it. Their places are drawn by chance and are estimates."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Sycamores, oaks, pepper and eucalyptus trees are drawn round, and the pines and cypresses of the parks narrow.
PARKS = {"round": 0.7, "palm": 0.12, "pine": 0.13, "cypress": 0.05}
# Square metres of a block per yard tree, within 6 km of the middle, within 9 km and further out.
YARDS = (900, 2400, 4000)


def plant(green: list, geography: dict, water: shapely.Geometry, buildings: list[Building], blocks: list[shapely.Polygon], reached: np.ndarray,
          avenues: list[tuple[shapely.LineString, int]], river: list[tuple[int, int, shapely.Geometry]]) -> np.ndarray:
    trees = Planting(water, buildings, seed=1769)
    rng, add = trees.rng, trees.add
    trees.parks(green, PARKS)
    # Willows, cottonwoods and sycamores in thickets along each course of the river while it ran there, and a row of
    # them along the ditch of the Zanja Madre.
    for first, last, bed in river:
        banks = bed.buffer(90 if bed.area > 100_000 else 10).difference(bed.buffer(4))
        for x, y in scatter(banks, int(banks.area / 700), rng):
            add(x, y, rng.uniform(7, 16), "round", first, last + int(rng.integers(-5, 10)))
    for wood in geography["woods"]:
        shape, first, last = place.area(wood["area"]), place.year(wood["from"]), place.year(wood["to"])
        for x, y in scatter(shape, int(shape.area / wood.get("spread", 2500)), rng):
            add(x, y, rng.uniform(5, 12), "round", first + int(rng.integers(0, 30)), last + int(rng.integers(-20, 30)))
    # Palms along the avenues, planted from the year given.
    for line, start in avenues:
        for at in np.arange(5, line.length, 16.0):
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                add(p.x - dy * 10 * side, p.y + dx * 10 * side, rng.uniform(14, 24), "palm", start + int(rng.integers(0, 6)), place.NOW)
    # Shade trees and some palms in the yards and along the streets of each block the city reached.
    for block, year in zip(blocks, reached.tolist(), strict=True):
        if not year:
            continue
        middle = block.representative_point()
        far = max(abs(middle.x), abs(middle.y))
        spread = YARDS[0] if far < 6000 else YARDS[1] if far < 9000 else YARDS[2]
        for x, y in scatter(block, max(1, round(block.area / spread)), rng):
            add(x, y, rng.uniform(6, 14), "palm" if rng.random() < 0.08 else "round", year + int(rng.integers(8, 30)), place.NOW)
    return trees.all()
