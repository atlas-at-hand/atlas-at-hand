"""Trees of Palmyra: the date palms of the oasis with olives and pomegranates in the gardens beside them, and today's parks.

The groves and gardens follow a French map of 1939 (`oasis` in content/palmyra/geography.yaml). How large they were in
other centuries is an estimate: they grew with the city, shrank with it, and are smaller since the spring ran dry in 1994.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter

# Square metres per tree, and the kinds of trees.
KINDS = {"palms": (175, {"palm": 0.82, "olive": 0.1, "round": 0.08}), "gardens": (230, {"palm": 0.2, "olive": 0.5, "round": 0.3})}


def plant(green: list, avenues: list, geography: dict, water: BaseGeometry, buildings: list[Building]) -> np.ndarray:
    trees = Planting(water, buildings, seed=751)
    rng = trees.rng
    trees.parks(green, {"palm": 0.3, "olive": 0.4, "round": 0.3})
    trees.avenues(avenues)
    years, shares = zip(*((place.year(y), s) for y, s in geography["oasis"]["levels"]), strict=True)
    every = np.arange(years[0], place.NOW + 1)
    on = np.interp(every, years, shares)
    spring = place.spot(geography["oasis"]["spring"])
    for grove in geography["oasis"]["groves"]:
        shape = place.area(grove["area"])
        spread, kinds = KINDS[grove["kind"]]
        first, last = place.year(grove.get("from", years[0])), place.year(grove.get("to", place.NOW))
        for x, y in scatter(shape, int(shape.area / spread), rng):
            # The land near the spring was watered first and longest.
            rank = min(0.98, 0.75 * rng.random() + 0.25 * min(1.0, np.hypot(x - spring[0], y - spring[1]) / 2600))
            kind = str(rng.choice(list(kinds), p=list(kinds.values())))
            height = rng.uniform(8, 16) if kind == "palm" else rng.uniform(3.5, 6) if kind == "olive" else rng.uniform(4, 8)
            for start, end in _spans(every, on > rank, rng):
                start, end = max(start, first), min(end, last)
                if end - start >= 20 or end == place.NOW and start < end:
                    trees.add(x, y, height, kind, start, end)
    return trees.all()


def _spans(every: np.ndarray, on: np.ndarray, rng: np.random.Generator) -> list[tuple[int, int]]:
    """The years in which the grove holds this tree, or one like it."""
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    out = []
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        end = place.NOW if b == len(every) else int(every[b]) + int(rng.integers(0, 12))
        out.append((int(every[a]) + int(rng.integers(0, 12)), end))
    return out
