"""The pastures of the cattle ranch in the forest of Chichen Itza.

The forest itself is cut and comes back as Tikal's does (tikal/trees.py). By 1588 the ruins were a cattle ranch, and in 1842
Stephens found them "partially wooded, but the greater part open", with the paths of the cattle between them. So within
the `pastures` of content/chichen_itza/geography.yaml a share of the stands is left out between two years.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place

# A stand's own columns (tikal.trees.forest): its first year and its last. Trees come back within so many years.
START, END, AFTER = 6, 7, 30


def grazed(stands: np.ndarray, pastures: list[dict], seed: int = 1842) -> np.ndarray:
    """The stands, with those that made room for the cattle split into the years before and after."""
    rng = np.random.default_rng(seed)
    out = stands
    for pasture in pastures:
        start, end = place.year(pasture["from"]), place.year(pasture["to"])
        inside = shapely.contains_xy(place.area(pasture["area"]), out[:, 0], out[:, 1])
        # The trees beside each other fall together, in patches of about 150 metres.
        patch = np.floor(out[:, 0] / 150) * 73_856_093 + np.floor(out[:, 1] / 150) * 19_349_663
        share = np.modf(np.abs(np.sin(patch * 1e-3)) * 43_758.5453)[0]
        gone = inside & (share < pasture["open"]) & (out[:, START] < end) & (out[:, END] > start)
        before, after = out[gone].copy(), out[gone].copy()
        before[:, END] = np.minimum(before[:, END], start - rng.integers(0, 12, len(before)))
        after[:, START] = np.maximum(after[:, START], end + rng.integers(0, AFTER, len(after)))
        pieces = [out[~gone], *(p[p[:, END] - p[:, START] >= 10] for p in (before, after))]
        out = np.concatenate(pieces)
    return out
