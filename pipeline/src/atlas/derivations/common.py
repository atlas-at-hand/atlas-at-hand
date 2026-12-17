"""Helpers shared by the per-reconstruction derivations."""

from __future__ import annotations

import multiprocessing
import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from affine import Affine

from atlas import grids, terrain
from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, ValueClass, build_catalogue, write_product
from atlas.sources import Assumed, SourceRecord, Unknown, publication_blockers
from atlas.surface import FLOATING_ICE_COLOUR, GROUNDED_ICE_COLOUR, SurfaceClass

EARTH_MEAN_RADIUS_M = 6_371_008.8
COASTLINE_COLOUR = "#1e2a33"
GEBCO_ATTRIBUTION = "GEBCO Compilation Group (2026) GEBCO 2026 Grid"
SURFACE_CLASSES = (
    ValueClass(value=SurfaceClass.OCEAN, label="Ocean"),
    ValueClass(value=SurfaceClass.LAND, label="Ice-free land"),
    ValueClass(value=SurfaceClass.GROUNDED_ICE, label="Grounded ice"),
    ValueClass(value=SurfaceClass.FLOATING_ICE, label="Floating ice"),
)
EXTENT_LEGEND = (
    LegendEntry(label="Grounded ice", colour=GROUNDED_ICE_COLOUR),
    LegendEntry(label="Floating ice", colour=FLOATING_ICE_COLOUR),
)
# Elevation (m, relative to the slice's sea level) to colour. Land and sea split at 0.
SEA_STOPS = ((-8000, "#0b1f3a"), (-4000, "#173a63"), (-1000, "#2c6596"), (-200, "#5f9bc4"), (0, "#a9d0e6"))
LAND_STOPS = ((0, "#5c8a4f"), (300, "#9cb36a"), (1000, "#d2c48a"), (2000, "#b48a5c"), (3500, "#8c6a55"), (5000, "#f2f0ec"))
RELIEF_RAMP = (*SEA_STOPS, *LAND_STOPS)
# Ice thickness (m) to colour, light to dark.
THICKNESS_RAMP = ((0, "#eaf3f9"), (500, "#b9d6ea"), (1500, "#6fa3d0"), (2500, "#3b6fb0"), (3500, "#26457f"), (4500, "#1a2552"))
# Ends the method text of terrain that the renderer adds up while drawing.
DRAWN_METHOD = (
    "The map adds the two while drawing, with heights rounded to 1 m within 200 m of present sea "
    "level and more coarsely beyond (5 m at 1000 m)."
)
# Room for one worker. The per-slice jobs of the reconstructions need less.
WORKER_PEAK_BYTES = 512 * 1024**2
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


def write_grid(path: Path, values: np.ndarray, classes: np.ndarray) -> None:
    """The renderer's grid for one snapshot: whole metres, and the surface class per cell."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(grids.encode(values, classes, method=6, quality=100))


def write_change(path: Path, delta: np.ndarray, transform: Affine, tags: dict[str, str]) -> None:
    """The inspector's raster of the change in height, on the model's own grid, in whole metres."""
    terrain.write_float_cog(path, delta, transform,
                            tags | {"units": "m of change since present, relative to sea level"}, "int16")


def relief_legend() -> tuple[LegendEntry, ...]:
    return tuple(LegendEntry(label=f"{metres:,} m", colour=colour)
                 for metres, colour in (*SEA_STOPS[1:-1], *LAND_STOPS[1:]))


def thickness_legend() -> tuple[LegendEntry, ...]:
    return tuple(LegendEntry(label=f"{metres:,} m", colour=colour) for metres, colour in THICKNESS_RAMP[1:])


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


def publish(release_root: Path, products: list[Product]) -> list[Product]:
    for product in products:
        write_product(release_root, product)
    build_catalogue(release_root)
    return products
