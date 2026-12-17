"""Modern terrain for the web app's renderer, cut into tiles that every date shares.

`python -m atlas.terrain_tiles [release]` writes <data>/web/<release>/terrain/. The
renderer adds a reconstruction's change to it while drawing, so a date needs no
terrain of its own. Run atlas.gebco_stream first.

The anomaly method starts from different modern surfaces (see atlas.terrain), and
each one is a terrain set:

- surface: GEBCO's ice surface;
- sub-ice: GEBCO's sub-ice grid, for bedrock;
- ice-6g_c: the ice surface, with the sub-ice grid under ICE-6G_C's present-day floating ice;
- paleomist: the ice surface, with the sub-ice grid wherever PaleoMIST 1.0 has no ice today.

The last three store only the tiles that differ from `surface`. Each set has an
index that web/src/gl/terrain.ts reads, overviews of the whole globe, tiles at
four levels down to 30 arc-seconds, and a 2 arc-minute raster for the inspector.

Level z has 6 * 2^z rows and 12 * 2^z columns of tiles, counted from the north-west
corner. A tile carries a border of its neighbours' cells, so it can be filtered up
to its edge. The border wraps at 180 degrees and repeats the outermost row at the poles.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from affine import Affine

from atlas.fetch import load_lock, raw_path
from atlas.gebco_stream import half_minute_path
from atlas.grids import compand, encode, mean_blocks
from atlas.importers import ice6g_c
from atlas.paths import SOURCES_DIR, data_dir
from atlas.surface import SurfaceClass, classify, to_north_up
from atlas.terrain import GEBCO_SOURCE_ID, gebco_bases, upsample_nearest, write_float_cog

TILE = 450
BORDER = 3
LEVELS = 4
# Cells of the 30 arc-second grid per cell of each overview, coarse first: 20 and 10 arc-minutes.
OVERVIEWS = (40, 20)

SURFACE, SUB_ICE, ICE6G, PALEOMIST = "surface", "sub-ice", "ice-6g_c", "paleomist"
SETS = (SURFACE, SUB_ICE, ICE6G, PALEOMIST)


def index_path(terrain_set: str) -> str:
    """The set's index, relative to the release."""
    return f"terrain/{terrain_set}.json"


def base_paths(terrain_set: str) -> tuple[str, ...]:
    """The inspector's rasters, relative to the release. The first one with a value at a point holds."""
    own = () if terrain_set == SURFACE else (f"terrain/{terrain_set}.tif",)
    return (*own, f"terrain/{SURFACE}.tif")


@dataclass(frozen=True)
class Grid:
    """A global grid, switching to a second one where a coarser mask says so. Rows are read on demand."""

    main: np.ndarray
    other: np.ndarray | None = None
    mask: np.ndarray | None = None

    @property
    def shape(self) -> tuple[int, int]:
        return self.main.shape

    def rows(self, start: int, stop: int) -> np.ndarray:
        main = self.main[start:stop]
        if self.other is None or self.mask is None:
            return main
        repeat = self.shape[0] // self.mask.shape[0]
        chosen = np.repeat(self.mask[np.arange(start, stop) // repeat], repeat, axis=1)
        return np.where(chosen, self.other[start:stop], main)


def reduced(grid: Grid, factor: int) -> Grid:
    """Block means in whole metres."""
    if factor == 1:
        return grid
    height, width = grid.shape
    out = np.empty((height // factor, width // factor), np.int16)
    band = factor * max(1, 1000 // factor)
    for start in range(0, height, band):
        stop = min(height, start + band)
        out[start // factor:stop // factor] = np.rint(mean_blocks(grid.rows(start, stop), factor))
    return Grid(out)


def window(grid: Grid, row: int, column: int, tile: int = TILE, border: int = BORDER) -> np.ndarray:
    """One tile with its border."""
    height, width = grid.shape
    rows = np.clip(np.arange(row * tile - border, (row + 1) * tile + border), 0, height - 1)
    columns = np.arange(column * tile - border, (column + 1) * tile + border) % width
    strip = grid.rows(int(rows[0]), int(rows[-1]) + 1)
    return strip[rows - rows[0]][:, columns]


def write_set(release_dir: Path, name: str, grid: Grid, shared: Grid | None = None, *,
              tile: int = TILE, border: int = BORDER, levels: int = LEVELS,
              overviews: tuple[int, ...] = OVERVIEWS) -> int:
    """Write a set's overviews, tiles and index, and return their size in bytes.

    With `shared`, the grid behind the `surface` set, only tiles that differ from it are written.
    """
    written = 0

    def save(path: str, body: bytes) -> None:
        nonlocal written
        target = release_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        written += len(body)

    views = []
    for factor in overviews:
        view = reduced(grid, factor).main
        path = f"terrain/{name}/overview-{view.shape[0]}.webp"
        save(path, encode(compand(view), method=6, quality=100))
        views.append({"path": path, "width": view.shape[1], "height": view.shape[0]})

    own: list[str] = []
    for level in range(levels):
        factor = 2 ** (levels - 1 - level)
        here, there = reduced(grid, factor), shared and reduced(shared, factor)

        def cut(position: tuple[int, int]) -> tuple[str, bytes] | None:
            cells = window(here, *position, tile, border)
            if there is not None and np.array_equal(cells, window(there, *position, tile, border)):
                return None
            return f"{level}/{position[0]}/{position[1]}", encode(compand(cells))

        rows, columns = here.shape[0] // tile, here.shape[1] // tile
        positions: Iterator[tuple[int, int]] = ((r, c) for r in range(rows) for c in range(columns))
        with ThreadPoolExecutor() as pool:
            for result in pool.map(cut, positions):
                if result is not None:
                    save(f"terrain/{name}/{result[0]}.webp", result[1])
                    own.append(result[0])
        print(f"{name}: level {level} done, {written / 1e6:.0f} MB so far", flush=True)

    index = {
        "tile": tile,
        "border": border,
        "rows": grid.shape[0] // 2 ** (levels - 1) // tile,
        "levels": levels,
        "overviews": views,
        "tiles": f"terrain/{SURFACE}/{{z}}/{{y}}/{{x}}.webp",
        "own_tiles": None if shared is None else f"terrain/{name}/{{z}}/{{y}}/{{x}}.webp",
        # Positions as z/y/x. Every other tile comes from the shared set.
        "own": [] if shared is None else own,
    }
    save(index_path(name), (json.dumps(index, separators=(",", ":")) + "\n").encode())
    return written


def ice6g_present_floating(root: Path) -> np.ndarray:
    """ICE-6G_C's floating ice at present on its native 10 arc-minute grid, north up."""
    files = {ice6g_c.slice_age(f.name): f for f in load_lock(SOURCES_DIR, ice6g_c.SOURCE_ID).files}
    present = ice6g_c.read_slice(raw_path(root, files[0].sha256))
    classes, _ = to_north_up(classify(present.sftlf, present.sftgif), present.lat, present.lon)
    return classes == SurfaceClass.FLOATING_ICE


def paleomist_present_open(root: Path) -> np.ndarray:
    """Where PaleoMIST 1.0 has no ice today, on the 10 arc-minute grid, north up. There its surface is the sea floor."""
    from atlas.derivations.paleomist import present_ice
    from atlas.importers import paleomist

    path = raw_path(root, load_lock(SOURCES_DIR, paleomist.SOURCE_ID).get(paleomist.GRID_FILE).sha256)
    return ~present_ice(path)


def write_bases(release_dir: Path, root: Path, floating: np.ndarray, open_water: np.ndarray) -> None:
    """The 2 arc-minute rasters behind each set. Cells equal to `surface` have no value in the other two."""
    bases = gebco_bases(load_lock(SOURCES_DIR, GEBCO_SOURCE_ID), root)
    surface, transform = bases["surface"]
    sub_ice, _ = bases["sub_ice"]
    differs = np.rint(sub_ice) != np.rint(surface)
    grids: dict[str, tuple[np.ndarray, Affine]] = {
        SURFACE: (surface, transform),
        SUB_ICE: (np.where(differs, sub_ice, np.nan), transform),
        ICE6G: (np.where(differs & upsample_nearest(floating, surface.shape), sub_ice, np.nan), transform),
        PALEOMIST: (np.where(differs & upsample_nearest(open_water, surface.shape), sub_ice, np.nan), transform),
    }
    for name, (grid, place) in grids.items():
        write_float_cog(release_dir / "terrain" / f"{name}.tif", grid, place, {
            "source_id": GEBCO_SOURCE_ID, "units": "m above mean sea level",
            "method": f"terrain set {name}, mean over 2 arc-minutes",
        }, "int16")


def build(root: Path, release: str) -> dict[str, int]:
    release_dir = root / "web" / release
    surface, sub_ice = (np.load(half_minute_path(root, key), mmap_mode="r") for key in ("surface", "sub_ice"))
    floating, open_water = ice6g_present_floating(root), paleomist_present_open(root)
    shared = Grid(surface)
    write_bases(release_dir, root, floating, open_water)
    return {
        SURFACE: write_set(release_dir, SURFACE, shared),
        SUB_ICE: write_set(release_dir, SUB_ICE, Grid(sub_ice), shared),
        ICE6G: write_set(release_dir, ICE6G, Grid(surface, sub_ice, floating), shared),
        PALEOMIST: write_set(release_dir, PALEOMIST, Grid(surface, sub_ice, open_water), shared),
    }


def main() -> None:
    for name, size in build(data_dir(), sys.argv[1] if len(sys.argv) > 1 else "dev").items():
        print(f"{name}: {size:,} bytes")


if __name__ == "__main__":
    main()
