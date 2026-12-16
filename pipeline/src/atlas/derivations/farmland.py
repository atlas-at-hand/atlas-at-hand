"""Farmland and towns, which the satellite picture of today holds and earlier dates did not.

HYDE (atlas.importers.hyde) says how much of each place was farmed or built on in a year. Where that was
less than when the picture was taken, what would grow there without people takes the place of the
picture, fields and all. Where it was more, it moves towards the colour of farmland.

Colours without people come from today's places with hardly any farmland (atlas.derivations.landscape).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from atlas.fetch import load_lock, raw_path
from atlas.grids import mean_blocks
from atlas.importers import beyer, hyde
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

# The year of the satellite picture.
PICTURE_YEAR = 2004
# Years to show besides those of the climate model, which stands still for 1,000 years at a time while farmland does not.
YEARS = (500, 1300, 1500, 1700, 1800, 1850, 1900, PICTURE_YEAR)
# The share of a place in use up to which its colours count as natural, and from which they count as farmland's.
NATURAL, FARMED = 0.1, 0.7
# The share of a place in use today from which all of its ground counts as changed by farming. The woods left between
# fields look like what replaces them, so they lose nothing.
MIXED = 0.5
# In a desert, farmland lies mostly on river plains that were green before it, such as Egypt's. So it keeps its colour
# where it rains less than the first number in millimetres a year, and changes in full from the second.
DESERT, NO_DESERT = 200, 350
# The classes that a click on the map names, after those of atlas.derivations.green_sahara.
FARMLAND, TOWN = 40, 41
CLASSES = {FARMLAND: "Farmland", TOWN: "Town"}
EARTH_RADIUS_KM = 6371.0


def cell_areas() -> np.ndarray:
    """Square kilometres of a half-degree cell, per row."""
    edges = np.radians(np.linspace(90, -90, beyer.SHAPE[0] + 1))
    return EARTH_RADIUS_KM**2 * np.radians(0.5) * (np.sin(edges[:-1]) - np.sin(edges[1:]))


@dataclass(frozen=True)
class Farmland:
    files: dict[str, Path]
    # The share of each half-degree cell that is land.
    land: np.ndarray

    def share(self, year: float, *names: str) -> np.ndarray:
        """The share of each half-degree cell's land in use, for all uses or for some."""
        used = sum(mean_blocks(hyde.read(self.files[name], name, year), 6) * 36 for name in names or self.files)
        return np.clip(used / (cell_areas()[:, None] * np.maximum(self.land, 0.05)), 0, 1).astype(np.float32)

    def since(self, year: float, rain: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """How much of what farming changed in each cell came after a year, and the share of the cell that fell out of use.
        `rain` is today's, in millimetres a year."""
        today = self.share(PICTURE_YEAR)
        more = today - self.share(year)
        wet = np.clip((np.nan_to_num(rain, nan=NO_DESERT) - DESERT) / (NO_DESERT - DESERT), 0, 1)
        changed = np.clip((today - NATURAL) / (MIXED - NATURAL), 0, 1)
        return np.maximum(more, 0) / np.maximum(today, NATURAL) * changed * wet, np.maximum(-more, 0)

    def classes(self, year: float, biome: np.ndarray) -> np.ndarray:
        """The model's classes, with farmland or a town where that takes up most of the land."""
        dry = (biome != beyer.WATER) & (biome != beyer.ICE)
        out = np.where(dry & (self.share(year) > 0.5), FARMLAND, biome)
        return np.where(dry & (self.share(year, hyde.URBAN) > 0.5), TOWN, out).astype(np.uint8)


def record() -> SourceRecord:
    return get_source(hyde.SOURCE_ID)


def load(data_dir: Path, land: np.ndarray) -> Farmland:
    lock = load_lock(SOURCES_DIR, hyde.SOURCE_ID)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {hyde.SOURCE_ID} first")
    return Farmland({d.name: raw_path(data_dir, lock.get(d.name).sha256) for d in hyde.DOWNLOADS}, land)
