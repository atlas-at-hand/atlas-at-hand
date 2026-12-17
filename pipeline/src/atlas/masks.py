"""Masks on global grids, north up, whose columns wrap at 180 degrees."""

from __future__ import annotations

import numpy as np
from scipy import ndimage


def wrapped_labels(mask: np.ndarray, corners: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Connected patches, joined across 180 degrees, numbered from 1, and the number of cells in each.

    With `corners`, cells that touch only at a corner join too.
    """
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)) if corners else None)
    parent = np.arange(count + 1)

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    west, east, rows = labels[:, 0], labels[:, -1], labels.shape[0]
    for step in (-1, 0, 1) if corners else (0,):
        a = west[max(0, -step):rows - max(0, step)]
        b = east[max(0, step):rows - max(0, -step)]
        both = (a > 0) & (b > 0)
        for x, y in set(zip(a[both].tolist(), b[both].tolist())):
            parent[root(x)] = root(y)
    roots = np.array([root(i) for i in range(count + 1)])
    labels = np.unique(roots, return_inverse=True)[1].reshape(roots.shape)[labels]
    return labels, np.bincount(labels.ravel())


def despeckle(ice: np.ndarray, cells: int, holes: int) -> np.ndarray:
    """Take away patches of ice smaller than `cells` cells, and fill holes in it smaller than `holes`."""
    labels, sizes = wrapped_labels(ice)
    ice = ice & (sizes[labels] >= cells)
    labels, sizes = wrapped_labels(~ice)
    return ice | (sizes[labels] < holes)
