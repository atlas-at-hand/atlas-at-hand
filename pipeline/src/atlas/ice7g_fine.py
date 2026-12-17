"""ICE-7G_NA on a 10 arc-minute grid, so the map shows no 1-degree cells.

The model comes at 1 degree only. Its fields are interpolated bilinearly to 10
arc-minutes, as ICE-6G_C was published, and rounded with a Gaussian of ROUND_CELLS,
so no corners of model cells show. Then land and ice are told apart:

- the change in bedrock since present, and the ice thickness, directly;
- ice where the share of ice cells, shifted by the relief on land, reaches a part of the largest
  share within a model cell, so lone cells and narrow tongues keep about their area. The
  relief is how far GEBCO's ground lies below the model's own present-day bedrock: valleys
  and basins take the ice first, ridges and peaks lose it first, by no more than SHIFT_LIMIT
  of the share. A majority of each 3 x 3 block then decides, so no line one cell wide stays;
- the surface is the interpolated Topo on the ice and the model's bedrock beside it, and
  the change is taken against the present surface made the same way;
- grounded where that surface is above sea level, floating where it is not;
- patches of ice smaller than SPECK_CELLS cells are taken away, and holes in it smaller
  than HOLE_CELLS cells are filled.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from affine import Affine
from scipy import ndimage

from atlas.fetch import load_lock, raw_path
from atlas.grids import mean_blocks
from atlas.importers import ice7g_na
from atlas.paths import SOURCES_DIR
from atlas.surface import SurfaceClass, classify
from atlas.terrain import GEBCO_SOURCE_ID, gebco_bases, interpolate_to_grid

SHAPE = (1080, 2160)
TRANSFORM = Affine(360 / SHAPE[1], 0, -180, 0, -180 / SHAPE[0], 90)
CELLS_PER_DEGREE = SHAPE[0] // 180
# Metres of relief that move an ice edge by half a model cell.
RELIEF_SCALE = 300.0
# The Gaussian that rounds the corners of the model's cells, in 10 arc-minute cells.
ROUND_CELLS = 3.0
# The relief moves an edge no further than where the rounded share is this far from one half.
SHIFT_LIMIT = 0.35
# Metres above the sea over which the relief comes to count fully.
LAND_RAMP = 100.0
# Smaller patches of ice are taken away: about 1,300 km² at the equator.
SPECK_CELLS = 4
# Smaller holes in the ice are filled. The relief opens them on peaks such as Mount Erebus,
# where a few cells would show as a square of bare ground.
HOLE_CELLS = 16


@dataclass(frozen=True)
class Fine:
    """One slice on the 10 arc-minute grid, north up from 180 degrees west."""

    delta: np.ndarray  # surface(t) - surface(0): Topo on the ice, bedrock beside it
    classes: np.ndarray
    bedrock_delta: np.ndarray
    thickness: np.ndarray  # metres where there is ice, 0 elsewhere


def interpolate(field: np.ndarray, data: ice7g_na.Slice) -> np.ndarray:
    """Bilinear from the model's cell centres, then rounded with a Gaussian, across 180 degrees too."""
    fine = interpolate_to_grid(field, data.lat, data.lon, SHAPE)
    return ndimage.gaussian_filter(fine, ROUND_CELLS, mode=("nearest", "wrap"))


def relief(data_dir: Path, present: ice7g_na.Slice) -> np.ndarray:
    """How far GEBCO's sub-ice ground lies below the model's present-day bedrock, per 10 arc-minute cell.

    Only on ground above the sea: there the valleys are evidence of where ice ran. Below it, the
    break of the shelf would cut bands into the ice. The weight grows over the first LAND_RAMP metres.
    Where the model has ice today, high ground does not lose it: in Antarctica the coarse model's
    bedrock lies far below GEBCO's mountains, as on the King Edward VII Peninsula.
    """
    sub_ice, _ = gebco_bases(load_lock(SOURCES_DIR, GEBCO_SOURCE_ID), data_dir)["sub_ice"]
    ground = mean_blocks(sub_ice, sub_ice.shape[0] // SHAPE[0])
    below = interpolate(ice7g_na.model_bedrock(present), present) - ground
    iced_today = interpolate((present.stgit > 0).astype(np.float32), present) > 0.05
    below = np.where(iced_today, np.maximum(below, 0), below)
    return below * np.clip(ground / LAND_RAMP, 0, 1)


def _wrapped_labels(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Connected patches, joined across 180 degrees, and the number of cells in each."""
    labels, count = ndimage.label(mask)
    parent = np.arange(count + 1)

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    for a, b in zip(labels[:, 0], labels[:, -1]):
        if a and b:
            parent[root(int(a))] = root(int(b))
    roots = np.array([root(i) for i in range(count + 1)])
    labels = roots[labels]
    return labels, np.bincount(labels.ravel(), minlength=count + 1)


def despeckle(ice: np.ndarray, cells: int = SPECK_CELLS, holes: int = HOLE_CELLS) -> np.ndarray:
    """Take away patches of ice smaller than `cells` cells, and fill holes in it smaller than `holes`."""
    labels, sizes = _wrapped_labels(ice)
    ice = ice & (sizes[labels] >= cells)
    labels, sizes = _wrapped_labels(~ice)
    return ice | (sizes[labels] < holes)


def ice_mask(data: ice7g_na.Slice, ground_below: np.ndarray) -> np.ndarray:
    shift = np.clip(ground_below / RELIEF_SCALE, -SHIFT_LIMIT, SHIFT_LIMIT)
    share = interpolate((data.stgit > 0).astype(np.float32), data)
    # Rounding leaves a lone model cell or a narrow tongue less than half a share, so the threshold
    # is a part of the largest share within a model cell, larger where that share is small, so that
    # they keep about their own area: half of 1 under a wide sheet, two thirds of 0.36 for a lone cell.
    peak = ndimage.maximum_filter(share, 2 * CELLS_PER_DEGREE + 1, mode=("nearest", "wrap"))
    ice = (peak > 0.05) & (share + shift * peak >= peak * (0.5 + 0.25 * (1 - peak)))
    # A majority of each 3 x 3 block takes away lines one cell wide where the share hovers at one half.
    return despeckle(ndimage.uniform_filter(ice.astype(np.float32), 3, mode=("nearest", "wrap")) > 0.5)


def surface(data: ice7g_na.Slice, ice: np.ndarray) -> np.ndarray:
    """Topo on the ice, and the model's bedrock beside it, so ground next to the ice is not raised by it."""
    return np.where(ice, interpolate(data.topo, data), interpolate(ice7g_na.model_bedrock(data), data))


def slice_grids(data: ice7g_na.Slice, present: ice7g_na.Slice, ground_below: np.ndarray) -> Fine:
    ice = ice_mask(data, ground_below)
    topo = surface(data, ice)
    classes = classify(np.where(topo > 0, 100, 0), np.where(ice, 100, 0))
    stgit = interpolate(data.stgit, data)
    return Fine(
        delta=topo - surface(present, ice_mask(present, ground_below)),
        classes=classes,
        bedrock_delta=interpolate(ice7g_na.model_bedrock(data) - ice7g_na.model_bedrock(present), data),
        thickness=np.where(ice, np.maximum(stgit, 1.0), 0.0),
    )


def present_floating(data_dir: Path) -> np.ndarray:
    """The model's floating ice at present on the 10 arc-minute grid, north up."""
    lock = load_lock(SOURCES_DIR, ice7g_na.SOURCE_ID)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {ice7g_na.SOURCE_ID} first")
    files = {ice7g_na.slice_age(f.name): f for f in lock.files}
    present = ice7g_na.read_slice(raw_path(data_dir, files[0].sha256))
    fine = slice_grids(present, present, relief(data_dir, present))
    return fine.classes == SurfaceClass.FLOATING_ICE
