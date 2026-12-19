"""Compare the land mask and surface classes that the map's shader draws with the pipeline's.

Run web/scripts/read-gl-masks.mjs first. `python -m atlas.gl_check` then computes
each saved mask again on the same 2 arc-minute grid, from the source files in
double precision. Only rounding in the textures may differ, so every differing
cell must lie within the rounding error of sea level.
"""

from __future__ import annotations

import gzip
from collections.abc import Callable
from pathlib import Path

import numpy as np
from scipy import ndimage

from atlas import ice7g_fine, terrain
from atlas.derivations import ice7g as ice7g_derivation
from atlas.derivations import paleomist as paleomist_derivation
from atlas.fetch import load_lock, raw_path
from atlas.gebco_stream import half_minute_path
from atlas.ice7g_fine import present_floating
from atlas.importers import ice7g_na, paleomist
from atlas.paths import SOURCES_DIR, data_dir
from atlas.regrid import cell_centres
from atlas.surface import SurfaceClass
from atlas.terrain import upsample_nearest
from atlas.terrain_tiles import ice7g_grid, paleomist_grid, reduced

# Change since present on the 2 arc-minute grid, and north-up surface classes on the model's grid.
Read = Callable[[float], tuple[np.ndarray, np.ndarray]]


def rounding_bound(base: np.ndarray, delta: np.ndarray, model_cell: tuple[int, int]) -> np.ndarray:
    """The most that rounding on the way to the screen can move a height, in metres.

    The base is rounded to whole metres at 30 arc-seconds, to whole metres again
    as a 2 arc-minute mean, and then to a companding step. The change is rounded
    to a metre, and both are stored as half floats. GPUs interpolate the change
    with weights of 8 bits, which matters only where it varies by hundreds of
    metres within one model cell, as at steep ice margins. `model_cell` is that
    cell's height and width in cells of this grid.
    """
    def half_float(z: np.ndarray) -> np.ndarray:
        return np.exp2(np.floor(np.log2(np.maximum(np.abs(z), 1))) - 11)

    step = 1 + np.maximum(np.abs(base) - 200, 0) / 200
    reach, mode = tuple(2 * n + 1 for n in model_cell), ("nearest", "wrap")
    spread = ndimage.maximum_filter(delta, reach, mode=mode) - ndimage.minimum_filter(delta, reach, mode=mode)
    return 0.55 * step + 0.5 + 0.5 + 0.5 + half_float(base) + half_float(delta) + spread / 256


def compare(base: np.ndarray, delta: np.ndarray, classes: np.ndarray, floating_is_sea: bool,
            packed: np.ndarray) -> tuple[int, float, float, int, int]:
    """Differing land cells, their share of the globe, their greatest height, how many rounding
    does not explain, and differing classes."""
    shown_land, shown_classes = packed >= 128, packed & 127
    fine = upsample_nearest(classes, base.shape)
    z = base + delta
    land = z > 0
    if floating_is_sea:
        land &= fine != SurfaceClass.FLOATING_ICE
    differs = land != shown_land
    height = base.shape[0]
    area = np.cos(np.radians(cell_centres(height, 90, -180 / height)))[:, None]
    share = float((differs * area).sum() / (area.sum() * base.shape[1]))
    worst = float(np.abs(z[differs]).max()) if differs.any() else 0.0
    model_cell = (base.shape[0] // classes.shape[0], base.shape[1] // classes.shape[1])
    unexplained = int((differs & (np.abs(z) > rounding_bound(base, delta, model_cell))).sum())
    return int(differs.sum()), share, worst, unexplained, int((fine != shown_classes).sum())


def ice7g_base(root: Path, shape: tuple[int, int]) -> np.ndarray:
    """ICE-7G_NA's base as the tiles hold it: chosen per 30 arc-second cell, then averaged."""
    fine = [np.load(half_minute_path(root, key), mmap_mode="r") for key in ("surface", "sub_ice")]
    base = reduced(ice7g_grid(*fine, present_floating(root)), fine[0].shape[0] // shape[0]).main
    return base.astype(np.float32)


def paleomist_base(root: Path, shape: tuple[int, int]) -> np.ndarray:
    """PaleoMIST's base as the tiles hold it: chosen per 30 arc-second cell, then averaged."""
    fine = [np.load(half_minute_path(root, key), mmap_mode="r") for key in ("surface", "sub_ice")]
    return reduced(paleomist_grid(*fine), fine[0].shape[0] // shape[0]).main.astype(np.float32)


def ice7g_reader(root: Path, shape: tuple[int, int]) -> Read:
    files = {ice7g_na.slice_age(f.name): f for f in load_lock(SOURCES_DIR, ice7g_na.SOURCE_ID).files}
    present = ice7g_na.read_slice(raw_path(root, files[0].sha256))
    relief = ice7g_fine.relief(root, present)
    lat = cell_centres(ice7g_fine.SHAPE[0], 90, -180 / ice7g_fine.SHAPE[0])[::-1]
    lon = cell_centres(ice7g_fine.SHAPE[1], 0, 360 / ice7g_fine.SHAPE[1])

    def read(age: float) -> tuple[np.ndarray, np.ndarray]:
        fine = ice7g_fine.slice_grids(ice7g_na.read_slice(raw_path(root, files[age].sha256)), present, relief, age)
        # The 10 arc-minute change, south to north from 0 degrees east, as the shader interpolates it.
        delta = np.roll(fine.delta[::-1], ice7g_fine.SHAPE[1] // 2, axis=1)
        return terrain.interpolate_to_grid(delta, lat, lon, shape), fine.classes

    return read


def paleomist_reader(root: Path, shape: tuple[int, int]) -> Read:
    path = raw_path(root, load_lock(SOURCES_DIR, paleomist.SOURCE_ID).get(paleomist.GRID_FILE).sha256)
    present, now = paleomist_derivation.present_today(root, path)

    def read(age: float) -> tuple[np.ndarray, np.ndarray]:
        data = paleomist_derivation.to_cells(paleomist.read_slice(path, age))
        classes, cells, _ = paleomist_derivation.snapshot(data, present, now)
        rows, cols = cells.shape
        south_up = np.roll(cells[::-1], -(cols // 2), axis=1)
        delta = terrain.interpolate_to_grid(south_up, cell_centres(rows, -90, 180 / rows), cell_centres(cols, 0, 360 / cols), shape)
        return delta, classes

    return read


def main() -> None:
    root = data_dir()
    bases = terrain.gebco_bases(load_lock(SOURCES_DIR, terrain.GEBCO_SOURCE_ID), root)
    surface = bases["surface"][0]
    passed = True
    masks = sorted((root / "derived" / "gl-masks").glob("*/*ka.gz"))
    if not masks:
        raise SystemExit("no masks: run web/scripts/read-gl-masks.mjs first")
    for model in sorted({path.parent.name for path in masks}):
        if model == ice7g_derivation.RECONSTRUCTION_ID:
            base, read, floating_is_sea = ice7g_base(root, surface.shape), ice7g_reader(root, surface.shape), True
        elif model == paleomist_derivation.RECONSTRUCTION_ID:
            base, read, floating_is_sea = paleomist_base(root, surface.shape), paleomist_reader(root, surface.shape), False
        else:
            print(f"{model}: skipped, not a reconstruction this check knows")
            continue
        for path in (p for p in masks if p.parent.name == model):
            packed = np.frombuffer(gzip.decompress(path.read_bytes()), np.uint8).reshape(surface.shape)
            delta, classes = read(float(path.name.removesuffix("ka.gz")))
            cells, share, worst, unexplained, wrong = compare(base, delta, classes, floating_is_sea, packed)
            print(f"{model} {path.name.removesuffix('.gz')}: {cells:,} land cells differ ({share:.4%} of the globe), "
                  f"at most {worst:.1f} m from sea level, {unexplained} beyond rounding; {wrong} classes differ")
            passed &= unexplained == 0 and wrong == 0
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
