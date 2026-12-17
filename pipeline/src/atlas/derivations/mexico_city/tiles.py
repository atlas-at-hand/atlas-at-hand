"""The city's tiles, written as city/buildings.py writes them, but in many processes at once.

Each process writes the tiles of some columns of the grid into a folder of its own, so the files are the same as
those that one process would write.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

from atlas.derivations.city.buildings import Building, tile_of, write
from atlas.derivations.mexico_city.work import spread

PARTS = 32


def write_tiles(folder: Path, buildings: list[Building], trees: np.ndarray, ground) -> list[dict]:
    shutil.rmtree(folder, ignore_errors=True)
    columns = [tile_of(b.shape.centroid.x, b.shape.centroid.y)[0] % PARTS for b in buildings]
    tree_columns = np.array([tile_of(x, y)[0] % PARTS for x, y in trees[:, :2]]) if len(trees) else np.empty(0, int)

    def part(n: int) -> list[dict]:
        mine = [b for b, column in zip(buildings, columns, strict=True) if column == n]
        return write(folder.with_name(f"{folder.name}-{n}"), mine, trees[tree_columns == n], ground)

    entries = []
    for n, found in enumerate(spread(part, PARTS)):
        piece = folder.with_name(f"{folder.name}-{n}")
        folder.mkdir(parents=True, exist_ok=True)
        for file in piece.glob("*.bin"):
            file.rename(folder / file.name)
        piece.rmdir()
        entries += found
    return sorted(entries, key=lambda e: tuple(int(v) for v in e["path"].removesuffix(".bin").split("-")))
