"""ICE-7G_NA on a 10 arc-minute grid, so the map shows no 1-degree cells.

The model comes at 1 degree only. Its fields are interpolated bilinearly to 10
arc-minutes, as ICE-6G_C was published, and rounded with a Gaussian of ROUND_CELLS,
so no corners of model cells show. Then land and ice are told apart:

- the change in bedrock since present, and the ice thickness, directly;
- ice where the share of ice cells, shifted by the relief, reaches a part of the largest
  share within a model cell, so lone cells and narrow tongues keep about their area. On land
  the relief is how far GEBCO's ground lies below the model's own present-day bedrock: valleys
  and basins take the ice first, ridges and peaks lose it first, by no more than SHIFT_LIMIT
  of the share. Where the date has ice that today lacks, the ground is measured against the
  land around it instead, since the model's cells along a coast are half sea and every coast
  would look like a ridge; and at sea the ice reaches over the shelf, where it grounded, and
  ends where the water deepens past SHELF_DEPTH. A majority of each 3 x 3 block then decides,
  so no line one cell wide stays;
- the surface is the interpolated Topo on the ice and the model's bedrock beside it, and
  the change is taken against the present surface made the same way;
- grounded where that surface is above sea level, floating where it is not;
- patches of ice smaller than SPECK_CELLS cells are taken away, and holes in it smaller
  than HOLE_CELLS cells are filled;
- where a mapped margin covers the slice (atlas.ice_margins: NADI-1, DATED-1, PaleoGrIS 1.0),
  its ice takes the place of the model's, beyond the model's ice of today. The model's Topo and
  thickness stay as they are, so ice that only the evidence has lies flat on the ground.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from affine import Affine
from scipy import ndimage

from atlas import ice_margins
from atlas.fetch import load_lock, raw_path
from atlas.grids import mean_blocks, round_on_globe
from atlas.importers import ice7g_na
from atlas.masks import despeckle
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
# The ice of a date reaches over shallower water, and draws back from deeper, by up to SEA_LIMIT of
# the share per SHELF_SCALE metres. Shelves break at about this depth below the sea of the date.
SHELF_DEPTH = 450.0
SHELF_SCALE = 300.0
SEA_LIMIT = 0.45
# Metres of ice more than today's from which the shelf and the land around count fully.
GROWN_THICKNESS = 200.0
# The Gaussian, in 10 arc-minute cells, of the land that a place on land is measured against.
LAND_CELLS = 6.0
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
    """Bilinear from the model's cell centres, then rounded with a Gaussian as wide east to west as north to south."""
    return round_on_globe(interpolate_to_grid(field, data.lat, data.lon, SHAPE), ROUND_CELLS)


@dataclass(frozen=True)
class Relief:
    """What moves the model's ice edges, per 10 arc-minute cell. The same for every slice."""

    present: ice7g_na.Slice
    ground: np.ndarray  # GEBCO's sub-ice ground, metres above today's sea
    bedrock: np.ndarray  # the model's present-day bedrock, interpolated
    margins: ice_margins.Margins | None = None  # mapped margins that take the place of the model's


def relief(data_dir: Path, present: ice7g_na.Slice, evidence: bool = True) -> Relief:
    """The relief, and with `evidence` the mapped margins of atlas.ice_margins, whose sources must be fetched."""
    sub_ice, _ = gebco_bases(load_lock(SOURCES_DIR, GEBCO_SOURCE_ID), data_dir)["sub_ice"]
    ground = mean_blocks(sub_ice, sub_ice.shape[0] // SHAPE[0])
    margins = ice_margins.Margins.on(ice_margins.load(data_dir), SHAPE) if evidence else None
    return Relief(present, ground, interpolate(ice7g_na.model_bedrock(present), present), margins)


def level_relief(present: ice7g_na.Slice, height: float) -> Relief:
    """Ground of one height everywhere, which moves no edge, for tests."""
    return Relief(present, np.full(SHAPE, height), np.full(SHAPE, height))


def _peak(data: ice7g_na.Slice) -> tuple[np.ndarray, np.ndarray]:
    """The rounded share of ice cells, and its largest value within a model cell."""
    share = interpolate((data.stgit > 0).astype(np.float32), data)
    return share, ndimage.maximum_filter(share, 2 * CELLS_PER_DEGREE + 1, mode=("nearest", "wrap"))


def _land_mean(field: np.ndarray, land: np.ndarray) -> np.ndarray:
    """The mean of a field over the land around each cell, within about LAND_CELLS."""
    weight = ndimage.gaussian_filter(land.astype(np.float32), LAND_CELLS, mode=("nearest", "wrap"))
    total = ndimage.gaussian_filter(np.where(land, field, 0).astype(np.float32), LAND_CELLS, mode=("nearest", "wrap"))
    return total / np.maximum(weight, 1e-3)


def edge_shift(data: ice7g_na.Slice, relief: Relief) -> np.ndarray:
    """How far the relief moves the ice edge of a slice, as a part of the share."""
    ground, present = relief.ground, relief.present
    # Where the model has ice today, high ground does not lose it: in Antarctica the coarse model's
    # bedrock lies far below GEBCO's mountains, as on the King Edward VII Peninsula.
    iced_today = interpolate((present.stgit > 0).astype(np.float32), present) > 0.05
    below = relief.bedrock - ground
    # Where the date's ice is thicker than today's, within a model cell. Today's ice keeps the edges the model gives it.
    thicker = interpolate(np.maximum(data.stgit - present.stgit, 0), data)
    grown = np.clip(ndimage.maximum_filter(thicker, 2 * CELLS_PER_DEGREE + 1, mode=("nearest", "wrap")) / GROWN_THICKNESS, 0, 1)
    on_land = ground > 0
    if grown.any():
        below = grown * (_land_mean(ground, on_land) - ground) + (1 - grown) * below
    below = np.where(iced_today, np.maximum(below, 0), below)
    # The valleys on land are evidence of where ice ran. The weight grows over the first LAND_RAMP metres.
    land = np.clip(ground / LAND_RAMP, 0, 1)
    # At sea, the depth below the sea of the date, whose level and ground the model's bedrock gives.
    depth = np.maximum(relief.bedrock - interpolate(ice7g_na.model_bedrock(data), data) - ground, 0)
    shelf = grown * np.clip((SHELF_DEPTH - depth) / SHELF_SCALE, -SEA_LIMIT, SEA_LIMIT)
    return np.clip(land * below / RELIEF_SCALE, -SHIFT_LIMIT, SHIFT_LIMIT) + (1 - land) * shelf


def ice_mask(data: ice7g_na.Slice, relief: Relief) -> np.ndarray:
    # Rounding leaves a lone model cell or a narrow tongue less than half a share, so the threshold
    # is a part of the largest share within a model cell, larger where that share is small, so that
    # they keep about their own area: half of 1 under a wide sheet, two thirds of 0.36 for a lone cell.
    share, peak = _peak(data)
    shift = edge_shift(data, relief)
    ice = (peak > 0.05) & (share + shift * peak >= peak * (0.5 + 0.25 * (1 - peak)))
    # A majority of each 3 x 3 block takes away lines one cell wide where the share hovers at one half.
    return despeckle(ndimage.uniform_filter(ice.astype(np.float32), 3, mode=("nearest", "wrap")) > 0.5,
                     SPECK_CELLS, HOLE_CELLS)


def surface(data: ice7g_na.Slice, ice: np.ndarray) -> np.ndarray:
    """Topo on the ice, and the model's bedrock beside it, so ground next to the ice is not raised by it."""
    return np.where(ice, interpolate(data.topo, data), interpolate(ice7g_na.model_bedrock(data), data))


def slice_grids(data: ice7g_na.Slice, present: ice7g_na.Slice, relief: Relief, age_ka: float | None = None) -> Fine:
    """The grids of a slice. Given its age in ka, mapped margins that cover it take the place of the model's."""
    today = ice_mask(present, relief)
    ice = ice_mask(data, relief)
    if relief.margins is not None and age_ka:
        ice = despeckle(relief.margins.apply(ice, age_ka, today), SPECK_CELLS, HOLE_CELLS)
    topo = surface(data, ice)
    classes = classify(np.where(topo > 0, 100, 0), np.where(ice, 100, 0))
    stgit = interpolate(data.stgit, data)
    return Fine(
        delta=topo - surface(present, today),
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
    fine = slice_grids(present, present, relief(data_dir, present, evidence=False))
    return fine.classes == SurfaceClass.FLOATING_ICE
