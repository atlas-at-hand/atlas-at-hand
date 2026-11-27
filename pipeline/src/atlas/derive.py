"""Derivations: turn fetched source files into atlas products.

Each derivation reads originals from the raw store, writes archival rasters to
<data>/derived/ and display assets plus product metadata to <data>/web/<release>/.
"""

from __future__ import annotations

import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from rasterio.warp import Resampling

from atlas import terrain, tiles
from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, build_catalogue, write_product
from atlas.chronology import bp_to_astronomical
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import ice6g_c
from atlas.paths import SOURCES_DIR
from atlas.sources import Assumed, SourceRecord, Unknown, get_source, publication_blockers
from atlas.surface import (
    FLOATING_ICE_COLOUR,
    GROUNDED_ICE_COLOUR,
    SurfaceClass,
    classify,
    to_north_up,
    write_cog,
    write_ice_image,
)

EARTH_MEAN_RADIUS_M = 6_371_008.8
ICE6G_ATTRIBUTION = "ICE-6G_C (VM5a): Argus et al. 2014; Peltier, Argus and Drummond 2015"
ICE6G_PLACEMENT = (
    "Shown at the native 10-arc-minute grid. Longitude values are placed as cell west edges and "
    "latitude values as cell centres, as the file coordinates suggest. The registration is "
    "undocumented, so positions are uncertain by up to half a cell (5 arc-minutes)."
)


def _common(record: SourceRecord, resolution_m: float) -> dict:
    return {
        "reconstruction": "ICE-6G_C (VM5a)",
        "source_id": record.id,
        "evidence_class": "reconstruction",
        "spatial_resolution_m": round(resolution_m),
        "uncertainty": Uncertainty(state="unknown"),
        "epoch": record.conversion_epoch(),
        "epoch_assumed": isinstance(record.bp_epoch, Assumed),
        "attribution": ICE6G_ATTRIBUTION,
        "citation": record.citation if not isinstance(record.citation, Unknown) else ICE6G_ATTRIBUTION,
        "publishable": not publication_blockers(record),
        "rectangle": (-180.0, -90.0, 180.0, 90.0),
    }


def derive_ice6g_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """The ice product, one snapshot per ICE-6G_C slice."""
    epoch = record.conversion_epoch()
    release_dir = data_dir / "web" / release
    snapshots_ice = []
    for file in lock.files:
        age = ice6g_c.slice_age(file.name)
        label = f"{age:g}"
        year = bp_to_astronomical(age, epoch=epoch, unit="ka")
        data = ice6g_c.read_slice(raw_path(data_dir, file.sha256))
        classes, transform = to_north_up(classify(data.sftlf, data.sftgif), data.lat, data.lon)
        write_cog(
            data_dir / "derived" / record.id / f"surface-classes.{label}ka.tif",
            classes,
            transform,
            {"source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
             "age": f"{label} ka BP", "astronomical_year": str(year)},
        )
        ice_image = f"{record.id}/{label}ka/ice.png"
        write_ice_image(classes, release_dir / ice_image)
        snapshots_ice.append(Snapshot(year=year, original_date=label, original_unit="ka BP", image=ice_image))
        print(f"derived {file.name} -> {year}")

    products = [
        Product(
            id=f"{record.id}.ice",
            layer="ice",
            method=(
                "Grounded ice where the ice fraction sftgif and the land fraction sftlf are both "
                "100. Floating ice where sftgif is 100 and sftlf is 0. "
                f"{ICE6G_PLACEMENT}"
            ),
            legend=(
                LegendEntry(label="Grounded ice", colour=GROUNDED_ICE_COLOUR),
                LegendEntry(label="Floating ice", colour=FLOATING_ICE_COLOUR),
            ),
            snapshots=tuple(snapshots_ice),
            **_common(record, EARTH_MEAN_RADIUS_M * math.radians(1 / 6)),
        ),
    ]
    for product in products:
        write_product(release_dir, product)
    build_catalogue(release_dir)
    return products


TERRAIN_MAX_LEVEL = 4
COASTLINE_COLOUR = "#1e2a33"
TERRAIN_WORKERS = 8
# Filled in before the worker processes fork, so each worker shares the grids.
_terrain_inputs: dict = {}


def _terrain_slice(file_name: str, sha256: str, release_dir: Path, derived_dir: Path, tags: dict) -> None:
    inputs = _terrain_inputs
    data = ice6g_c.read_slice(raw_path(inputs["data_dir"], sha256))
    surface, transform = inputs["surface"]
    sub_ice, _ = inputs["sub_ice"]
    delta = terrain.delta_on_grid(data.topo, inputs["present"].topo, data.lat, data.lon, surface.shape)
    elevation = terrain.paleo_elevation(surface, sub_ice, inputs["floating_present"], delta)
    label = f"{ice6g_c.slice_age(file_name):g}"
    terrain.write_float_cog(derived_dir / f"terrain.{label}ka.tif", elevation, transform, tags, "int16")
    for level in range(TERRAIN_MAX_LEVEL + 1):
        shown = tiles.resample(elevation, transform, level, Resampling.average)
        tiles.write_level(tiles.shaded_relief(shown, level), level, release_dir / label_dir(label) / "terrain", "webp")
        tiles.write_level(tiles.outline(shown > 0, level, COASTLINE_COLOUR), level,
                          release_dir / label_dir(label) / "coastline", "png")


def label_dir(label: str) -> str:
    return f"{label}ka"


def derive_ice6g_terrain(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Terrain and coastline products: GEBCO_2026 plus ICE-6G_C's change since present."""
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    gebco_lock = load_lock(SOURCES_DIR, gebco.id)
    if gebco_lock is None:
        raise RuntimeError(f"run atlas fetch {gebco.id} first")
    epoch = record.conversion_epoch()
    release_dir = data_dir / "web" / release / record.id
    derived_dir = data_dir / "derived" / record.id

    bases = terrain.gebco_bases(gebco_lock, data_dir)
    present_file = next(f for f in lock.files if ice6g_c.slice_age(f.name) == 0)
    present = ice6g_c.read_slice(raw_path(data_dir, present_file.sha256))
    classes, _ = to_north_up(classify(present.sftlf, present.sftgif), present.lat, present.lon)
    floating = terrain.upsample_nearest(classes == SurfaceClass.FLOATING_ICE, bases["surface"][0].shape)
    _terrain_inputs.update(data_dir=data_dir, surface=bases["surface"], sub_ice=bases["sub_ice"],
                           present=present, floating_present=floating)

    snapshots_terrain, snapshots_coast = [], []
    jobs = []
    with ProcessPoolExecutor(TERRAIN_WORKERS, mp_context=multiprocessing.get_context("fork")) as pool:
        for file in lock.files:
            age = ice6g_c.slice_age(file.name)
            label = f"{age:g}"
            year = bp_to_astronomical(age, epoch=epoch, unit="ka")
            tags = {
                "source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
                "base_source_id": gebco.id, "age": f"{label} ka BP", "astronomical_year": str(year),
                "units": "m above the slice's sea level",
            }
            jobs.append((file.name, year, pool.submit(_terrain_slice, file.name, file.sha256,
                                                      release_dir, derived_dir, tags)))
            prefix = f"{record.id}/{label_dir(label)}"
            snapshots_terrain.append(Snapshot(year=year, original_date=label, original_unit="ka BP",
                                              tiles=f"{prefix}/terrain/{{z}}/{{x}}/{{y}}.webp"))
            snapshots_coast.append(Snapshot(year=year, original_date=label, original_unit="ka BP",
                                            tiles=f"{prefix}/coastline/{{z}}/{{x}}/{{y}}.png"))
        for name, year, job in jobs:
            job.result()
            print(f"derived terrain {name} -> {year}")
    _terrain_inputs.clear()

    common = _common(record, EARTH_MEAN_RADIUS_M * math.radians(terrain.GEBCO_FACTOR / 240))
    common |= {
        "attribution": f"{GEBCO_ATTRIBUTION}; {ICE6G_ATTRIBUTION}",
        "citation": f"{gebco.citation} {common['citation']}",
        "publishable": not publication_blockers(record) and not publication_blockers(gebco),
        "max_level": TERRAIN_MAX_LEVEL,
    }
    products = [
        Product(
            id=f"{record.id}.terrain",
            layer="terrain",
            method=TERRAIN_METHOD,
            legend=tuple(LegendEntry(label=f"{metres:,} m", colour=colour)
                         for metres, colour in (*tiles.SEA_STOPS[1:-1], *tiles.LAND_STOPS[1:])),
            snapshots=tuple(snapshots_terrain),
            **common,
        ),
        Product(
            id=f"{record.id}.coastline",
            layer="coastline",
            method=f"Where the terrain layer crosses 0 m, the sea level of the slice. {TERRAIN_METHOD}",
            legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),),
            snapshots=tuple(snapshots_coast),
            **common,
        ),
    ]
    stale = data_dir / "web" / release / "products" / f"{record.id}.land.json"
    stale.unlink(missing_ok=True)
    for product in products:
        write_product(data_dir / "web" / release, product)
    build_catalogue(data_dir / "web" / release)
    return products


GEBCO_ATTRIBUTION = "GEBCO Compilation Group (2026) GEBCO 2026 Grid"
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 2 arc-minutes, plus ICE-6G_C's Topo at the slice "
    "minus Topo at present, interpolated bilinearly from the 10-arc-minute grid. Topo is the "
    "ice surface on grounded ice and the sea floor under floating ice, so the base is GEBCO's "
    "ice-surface grid, except under the model's present-day floating ice, where it is GEBCO's "
    "sub-ice grid. Heights are relative to the slice's sea level. Ice margins and changes "
    "smaller than about 20 km are smoothed by the interpolation, and the model grid's "
    "undocumented registration leaves up to 5 arc-minutes of positional uncertainty in the change. "
    "Rectangular steps in Antarctica come from the model's own change field."
)

DERIVATIONS = {
    ice6g_c.SOURCE_ID: {"surface": derive_ice6g_surface, "terrain": derive_ice6g_terrain},
}
