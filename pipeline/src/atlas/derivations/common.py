"""Helpers shared by the per-reconstruction derivations."""

from __future__ import annotations

import multiprocessing
import os
import shutil
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.warp import Resampling

from atlas import grids, terrain, tiles
from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, build_catalogue, write_product
from atlas.sources import Assumed, SourceRecord, Unknown, publication_blockers

EARTH_MEAN_RADIUS_M = 6_371_008.8
COASTLINE_COLOUR = "#1e2a33"
# Peak memory of one worker on the largest jobs: a 2 arc-minute terrain slice
# with its level-4 shaded relief holds several 5400x10800 float64 arrays.
WORKER_PEAK_BYTES = 3 * 1024**3
MAX_WORKERS = 32


def available_memory_bytes(meminfo: Path = Path("/proc/meminfo")) -> int | None:
    """MemAvailable from /proc/meminfo, or None where the file does not exist."""
    try:
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        return None
    return None


def worker_count(environ: dict[str, str] = os.environ, available: int | None = None) -> int:
    """ATLAS_WORKERS if set, otherwise as many workers as CPUs and free memory allow."""
    if environ.get("ATLAS_WORKERS"):
        count = int(environ["ATLAS_WORKERS"])
        if count < 1:
            raise ValueError("ATLAS_WORKERS must be at least 1")
        return count
    count = min(MAX_WORKERS, os.cpu_count() or 1)
    if available is None:
        available = available_memory_bytes()
    if available is not None:
        count = min(count, available // WORKER_PEAK_BYTES)
    return max(1, count)

# Filled in before worker processes fork, so every worker shares large grids
# without pickling them.
SHARED: dict = {}


def resolution_m(degrees: float) -> int:
    return round(EARTH_MEAN_RADIUS_M * np.radians(degrees))


def slice_label(age: float) -> str:
    return f"{age:g}"


def slice_dir(label: str) -> str:
    return f"{label}ka"


def ka_snapshot(year: int, label: str, **assets: str) -> Snapshot:
    return Snapshot(year=year, original_date=label, original_unit="ka BP", **assets)


def link_into_release(source: Path, target: Path) -> None:
    """Hard-link an archival raster into the release, copying only across file systems."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def run_parallel(function: Callable, shared: dict, jobs: list[tuple], describe: Callable[[tuple], str]) -> None:
    """Run function(*job) for every job in forked workers that share `shared`."""
    SHARED.clear()
    SHARED.update(shared)
    try:
        with ProcessPoolExecutor(worker_count(), mp_context=multiprocessing.get_context("fork")) as pool:
            futures = [(job, pool.submit(function, *job)) for job in jobs]
            for job, future in futures:
                future.result()
                print(describe(job))
    finally:
        SHARED.clear()


def write_relief_tiles(elevation: np.ndarray, transform: Affine, out_dir: Path, max_level: int,
                       coastline_dir: Path | None = None, sea: np.ndarray | None = None) -> None:
    """Shaded relief tiles, plus coastline tiles where the elevation crosses 0 m.

    `sea`, on the elevation's grid, marks cells that count as sea whatever their
    elevation, such as floating ice whose top is above sea level.
    """
    for level in range(max_level + 1):
        shown = tiles.resample(elevation, transform, level, Resampling.average)
        tiles.write_level(tiles.shaded_relief(shown, level), level, out_dir, "webp")
        if coastline_dir is not None:
            land = shown > 0
            if sea is not None:
                land &= tiles.resample(sea.astype(np.float32), transform, level, Resampling.nearest) < 0.5
            tiles.write_level(tiles.outline(land, level, COASTLINE_COLOUR), level, coastline_dir, "png")


def write_thickness_tiles(thickness: np.ndarray, transform: Affine, out_dir: Path, max_level: int) -> None:
    """Thickness tiles. NaN marks cells without ice. Ice extent is kept sharp by nearest sampling."""
    for level in range(max_level + 1):
        ice = tiles.resample(np.isfinite(thickness).astype(np.float32), transform, level, Resampling.nearest) > 0.5
        shown = tiles.resample(thickness, transform, level, Resampling.bilinear)
        shown = np.where(ice, np.nan_to_num(shown, nan=0.0), np.nan)
        tiles.write_level(tiles.thickness_rgba(shown), level, out_dir, "png")


def write_grid(path: Path, values: np.ndarray, classes: np.ndarray) -> None:
    """The renderer's grid for one snapshot: whole metres, and the surface class per cell."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(grids.encode(values, classes, method=6, quality=100))


def write_change(path: Path, delta: np.ndarray, transform: Affine, tags: dict[str, str]) -> None:
    """The inspector's raster of the change in height, on the model's own grid, in whole metres."""
    terrain.write_float_cog(path, delta, transform,
                            tags | {"units": "m of change since present, relative to sea level"}, "int16")


def drawn(method: str) -> str:
    """The method text for terrain that the renderer adds up while drawing."""
    return (
        f"{method.replace('averaged to 2 arc-minutes', 'averaged to 30 arc-seconds (2 arc-minutes in the inspector)')} "
        "The map adds the two while drawing, with heights rounded to 1 m within 200 m of present sea "
        "level and more coarsely beyond (5 m at 1000 m)."
    )


RELIEF_RAMP = (*tiles.SEA_STOPS, *tiles.LAND_STOPS)


def relief_legend() -> tuple[LegendEntry, ...]:
    return tuple(LegendEntry(label=f"{metres:,} m", colour=colour)
                 for metres, colour in (*tiles.SEA_STOPS[1:-1], *tiles.LAND_STOPS[1:]))


def thickness_legend() -> tuple[LegendEntry, ...]:
    return tuple(LegendEntry(label=f"{metres:,} m", colour=colour) for metres, colour in tiles.THICKNESS_STOPS[1:])


def product_common(records: list[SourceRecord], reconstruction: str, reconstruction_id: str,
                   attribution: str, resolution: int, evidence_class: str = "derived_estimate") -> dict:
    """Fields shared by a reconstruction's products. The first record is the product's source.

    Anything the atlas computes, such as anomaly-method terrain, interpolated
    thickness or an atlas-chosen ice threshold, is a derived estimate. Only
    model fields shown as published are a reconstruction.
    """
    primary = records[0]
    citations = [r.citation for r in records if not isinstance(r.citation, Unknown)]
    return {
        "reconstruction": reconstruction,
        "reconstruction_id": reconstruction_id,
        "source_id": primary.id,
        "evidence_class": evidence_class,
        "spatial_resolution_m": resolution,
        "uncertainty": Uncertainty(state="unknown"),
        "epoch": primary.conversion_epoch(),
        "epoch_assumed": isinstance(primary.bp_epoch, Assumed),
        "attribution": attribution,
        "citation": " ".join(citations) or attribution,
        "publishable": not any(publication_blockers(r) for r in records),
        "rectangle": (-180.0, -90.0, 180.0, 90.0),
    }


def publish(release_root: Path, products: list[Product], stale_ids: tuple[str, ...] = ()) -> list[Product]:
    for stale in stale_ids:
        (release_root / "products" / f"{stale}.json").unlink(missing_ok=True)
    for product in products:
        write_product(release_root, product)
    build_catalogue(release_root)
    return products
