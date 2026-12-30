"""The tents of the crowd at the games. Tens of thousands camped around the holy place for a week in every fourth summer.

content/olympia/geography.yaml has the fields where they may have stood (`camps`), and each phase of the landmark `camp` the `share` of the tents
that stood in its time. Where each tent stands is chance. The map draws them only in years of games (`every` in landmarks.yaml).
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import ground, place

# Metres between two tents, and how far each may stand from its place in the rows.
APART, SHIFT = 8.6, 2.4
TENT, BOOTH, BOUGHS = range(3)


def tents(geography: dict, heights: ground.Ground, shut: shapely.Geometry, seed: int = 776) -> np.ndarray:
    """All the tents, in an order by chance, as x, y, height of the ground, size, turn and kind."""
    rng = np.random.default_rng(seed)
    found = []
    for area in geography["camps"]:
        shape = place.area(area).difference(shut)
        x0, y0, x1, y1 = shape.bounds
        xs, ys = np.meshgrid(np.arange(x0, x1, APART), np.arange(y0, y1, APART))
        spots = np.column_stack([xs.ravel(), ys.ravel()]) + rng.uniform(-SHIFT, SHIFT, (xs.size, 2))
        found.append(spots[shapely.contains_xy(shape, spots[:, 0], spots[:, 1])])
    spots = rng.permutation(np.concatenate(found))
    kinds = rng.choice([TENT, BOOTH, BOUGHS], len(spots), p=[0.62, 0.1, 0.28])
    return np.column_stack([spots, heights.at(spots[:, 0], spots[:, 1]), rng.uniform(2.6, 5.4, len(spots)), rng.uniform(0, 180, len(spots)), kinds])


def pitched(mark: dict, rows: np.ndarray) -> None:
    """Gives each phase of the camp its tents, counted from the landmark's own place."""
    rows = rows - np.array([*mark["at"], 0, 0, 0])
    for shape in (mark["shape"], *(p["shape"] for p in mark["phases"])):
        some = rows[: int(len(rows) * shape.pop("share"))]
        shape["tents"] = [[round(x, 1), round(y, 1), round(z, 1), round(size, 1), round(turn), int(kind)] for x, y, z, size, turn, kind in some.tolist()]
