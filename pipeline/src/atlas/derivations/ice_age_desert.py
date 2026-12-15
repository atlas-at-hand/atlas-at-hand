"""The larger Sahara of the ice age, which the climate model behind the landscape misses.

Until about 15,000 years ago the Sahara reached further south than today. Mud from the sea floor
off West Africa says how far (atlas.importers.sahara_edge): the share of desert dust in it moved 4
degrees south at the height of the ice age, and up to 6 degrees afterwards. So here the rain and the
plants of the model move south by as much, and each place takes the colours of what moved there.

Old dunes agree. Moving sand ends near 17 N in the west and 15 N in Chad and Sudan today. Dunes that
plants now hold lie 3 to 4 degrees further south, from the Atlantic to the Nile, and hardly any south
of 12 N (GSDS30, doi:10.5281/zenodo.10441041, checked but not used).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, sahara_edge
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

# The slices that move. From 14,000 years ago on, dated lakes in the Sahara show more water than today, and
# atlas.derivations.green_sahara takes over, although the dust still has the edge a little south of today's.
AGES_KA = range(15, 23)
# Years on both sides of a slice, in thousands.
WINDOW = 0.5
# The shift is whole between two latitudes, and fades to none at the Gulf of Guinea and deep in the desert.
NONE_SOUTH, WHOLE_SOUTH, WHOLE_NORTH, NONE_NORTH = 5, 12, 19, 29
# The evidence covers the plains from the Atlantic to the Nile, so the shift fades out before the highlands of Ethiopia.
WEST, WHOLE_EAST, NONE_EAST = -19, 32, 36
# The ground south of this takes an even colour, since the fields and marshes of today were not there. Further north is desert today too.
SAND_NORTH, NO_SAND_NORTH = 17, 20
# How much of the difference between a place's own colour and the estimate stays, so that dark rock stays darker than sand.
KEPT = 0.35
# Columns of beyer.CLIMATE that move: the rain and the plants. The temperature stays.
MOVING = [beyer.CLIMATE.index(name) for name in ("BIO12", "BIO17", "lai", "npp")]


def shifts(edges: list[sahara_edge.Edge]) -> dict[int, float]:
    """How many degrees further south than today the edge was in each slice that moves."""
    return {age: float(sahara_edge.TODAY - np.mean([e.latitude for e in edges if abs(e.age_ka - age) <= WINDOW])) for age in AGES_KA}


def within(whole_north: float, none_north: float) -> np.ndarray:
    """1 on the plains that the desert reached, fading to 0 around them, on the half-degree grid."""
    rows, columns = beyer.SHAPE
    latitude = 90 - (np.arange(rows) + 0.5) / 2
    longitude = (np.arange(columns) + 0.5) / 2 - 180
    return (np.interp(latitude, [NONE_SOUTH, WHOLE_SOUTH, whole_north, none_north], [0, 1, 1, 0])[:, None]
            * np.interp(longitude, [WHOLE_EAST, NONE_EAST], [1, 0]) * (longitude > WEST))


def evened(change: np.ndarray, present: np.ndarray, seen: np.ndarray) -> np.ndarray:
    """The change in colour with most of what sets a place apart from its surroundings today taken out, such as fields and
    the marshes of Lake Chad. `present` is the estimate for today, and `seen` today's picture."""
    return change + (present - seen) * (1 - KEPT) * within(SAND_NORTH, NO_SAND_NORTH)[..., None].astype(np.float32)


def moved(slice_: beyer.Slice, shift: float) -> beyer.Slice:
    """The slice with its rain and plants moved south by `shift` degrees of latitude."""
    share = within(WHOLE_NORTH, NONE_NORTH)
    known = np.isfinite(slice_.climate).all(axis=-1) & (slice_.biome != beyer.WATER) & (slice_.biome != beyer.ICE)
    i, j = np.nonzero((share > 0) & known)
    # What moves from beyond the coast or from a lake is what the nearest land has.
    near = distance_transform_edt(~known, return_distances=False, return_indices=True)
    source = i - 2 * shift * share[i, j]
    above = np.floor(source).astype(int)
    part = (source - above)[:, None]
    climate, biome = slice_.climate.copy(), slice_.biome.copy()
    filled = slice_.climate[tuple(near)][..., MOVING]
    climate[i[:, None], j[:, None], MOVING] = filled[above, j] * (1 - part) + filled[above + 1, j] * part
    biome[i, j] = slice_.biome[tuple(near)][np.rint(source).astype(int), j]
    return replace(slice_, climate=climate, biome=biome)


def record() -> SourceRecord:
    return get_source(sahara_edge.SOURCE_ID)


def load(data_dir: Path) -> dict[int, float]:
    lock = load_lock(SOURCES_DIR, sahara_edge.SOURCE_ID)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {sahara_edge.SOURCE_ID} first")
    return shifts(sahara_edge.read(raw_path(data_dir, lock.get(sahara_edge.FILE).sha256)))
