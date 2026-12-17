"""ICE-7G_NA (VM7) products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive ice-7g_na-vm7-1deg [--step ...]`. Each slice is a small
grid on the model's own 1-degree cells. The renderer adds the change since present
to the modern terrain of atlas.terrain_tiles (the anomaly method, see atlas.terrain).
The files have no masks, so atlas.importers.ice7g_na derives them from Topo and stgit.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import terrain
from atlas.catalogue import LegendEntry, Product, Snapshot, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import (
    COASTLINE_COLOUR,
    DRAWN_METHOD,
    EXTENT_LEGEND,
    GEBCO_ATTRIBUTION,
    RELIEF_RAMP,
    SHARED,
    SURFACE_CLASSES,
    THICKNESS_RAMP,
    ka_snapshot,
    product_common,
    publish,
    relief_legend,
    resolution_m,
    run_parallel,
    slice_dir,
    slice_label,
    thickness_legend,
    write_change,
    write_grid,
)
from atlas.fetch import SourceLock, raw_path
from atlas.importers import ice7g_na
from atlas.sources import SourceRecord, get_source
from atlas.surface import SurfaceClass, write_cog
from atlas.terrain_tiles import ICE7G, SUB_ICE, base_paths, index_path

RECONSTRUCTION = "ICE-7G_NA (VM7)"
RECONSTRUCTION_ID = "ice-7g_na"
ATTRIBUTION = "ICE-7G_NA (VM7): Peltier 2020; Roy and Peltier 2015, 2017, 2018"
PLACEMENT = (
    "Coordinates are cell centres on a 1-degree grid. The registration is undocumented, so "
    "positions are uncertain by up to half a cell (30 arc-minutes)."
)
# What the published files lack, compared with the ICE-6G_C files the atlas used before.
COARSE = (
    "The model is published only at 1 degree, without land or ice fractions and without the "
    "height of ice-shelf tops."
)
EXTENT_METHOD = (
    "The files have no masks, so the atlas derives them: ice where the thickness stgit is above 0, "
    "grounded where Topo is above 0 and floating where it is not, since Topo is the sea floor under "
    "floating ice. In the earlier ICE-6G_C files the same rules matched the published land and ice "
    f"fractions in 98 and 99.6 percent of cells. Shown at the native grid. {COARSE} {PLACEMENT}"
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus "
    "ICE-7G_NA's Topo at the slice minus Topo at present, interpolated bilinearly from the 1-degree "
    "grid. Topo is the ice surface on grounded ice and the sea floor under floating ice, so the base "
    "is GEBCO's ice-surface grid, except where GEBCO's ice floats inside the 1-degree cells of the "
    "model's present-day floating ice, where it is GEBCO's sub-ice grid. GEBCO's ice counts as "
    "floating where its top is lower than grounded ice on its sub-ice ground could be. Heights are relative to the slice's sea level. Ice "
    "margins and changes smaller than about 100 km are smoothed by the interpolation, and the model "
    f"grid's undocumented registration leaves up to 30 arc-minutes of positional uncertainty in the "
    f"change. {COARSE} {DRAWN_METHOD}"
)
BEDROCK_METHOD = (
    "Anomaly method: GEBCO_2026's sub-ice grid averaged to 30 arc-seconds (2 arc-minutes in the "
    "inspector), plus the change in ICE-7G_NA bedrock since present, interpolated bilinearly from "
    "the 1-degree grid. Model bedrock is Topo minus ice thickness (stgit) under grounded ice, and "
    "Topo elsewhere, since Topo is the sea floor under floating ice. Heights are relative to the "
    f"slice's sea level. {DRAWN_METHOD}"
)
THICKNESS_METHOD = (
    "ICE-7G_NA ice thickness (stgit) at the native grid, rounded to whole metres, where the ice "
    f"extent layer has ice. {PLACEMENT}"
)


def _slice_grids(sha256: str, label: str, release_dir: Path, tags: dict) -> None:
    data = ice7g_na.read_slice(raw_path(SHARED["data_dir"], sha256))
    out = release_dir / slice_dir(label)
    classes, transform = ice7g_na.north_up(ice7g_na.surface_classes(data), data)

    delta, _ = ice7g_na.north_up(data.topo - SHARED["present"].topo, data)
    write_grid(out / "surface.webp", delta, classes)
    write_change(out / "surface-change.tif", delta, transform, tags)
    write_cog(out / "surface-classes.tif", classes, transform, tags)

    bedrock, _ = ice7g_na.north_up(ice7g_na.model_bedrock(data) - SHARED["present_bedrock"], data)
    write_grid(out / "bedrock.webp", bedrock, np.zeros_like(bedrock))
    write_change(out / "bedrock-change.tif", bedrock, transform, tags)

    stgit, _ = ice7g_na.north_up(data.stgit, data)
    ice = np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))
    thickness = np.where(ice, np.maximum(stgit, 1.0), 0)
    write_grid(out / "ice-thickness.webp", thickness, classes)
    terrain.write_float_cog(out / "ice-thickness.tif", np.where(ice, thickness, np.nan), transform,
                            tags | {"units": "m"}, "int16")


def _files(lock: SourceLock) -> dict[float, object]:
    return {ice7g_na.slice_age(f.name): f for f in lock.files}


def _snapshots(record: SourceRecord, ages: list[float], **files: str) -> tuple[Snapshot, ...]:
    epoch = record.conversion_epoch()
    return tuple(
        ka_snapshot(bp_to_astronomical(age, epoch=epoch, unit="ka"), slice_label(age),
                    **{kind: f"{record.id}/{slice_dir(slice_label(age))}/{name}" for kind, name in files.items()})
        for age in ages)


def _common(records: list[SourceRecord], attribution: str, resolution: int, evidence_class: str = "derived_estimate"):
    return product_common(records, RECONSTRUCTION, RECONSTRUCTION_ID, attribution, resolution, evidence_class)


def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Every slice's grids, and the terrain, coastline and ice extent products."""
    files = _files(lock)
    release_root = data_dir / "web" / release
    present = ice7g_na.read_slice(raw_path(data_dir, files[0].sha256))
    jobs = [(file.sha256, slice_label(age), release_root / record.id,
             {"source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
              "age": f"{slice_label(age)} ka BP",
              "astronomical_year": str(bp_to_astronomical(age, epoch=record.conversion_epoch(), unit="ka"))})
            for age, file in sorted(files.items())]
    run_parallel(_slice_grids,
                 {"data_dir": data_dir, "present": present, "present_bedrock": ice7g_na.model_bedrock(present)},
                 jobs, lambda job: f"grids for {job[1]} ka")

    ages = sorted(files)
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    relief = _common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))
    relief |= {
        "terrain": index_path(ICE7G),
        "values": Values(quantity="elevation", units="m", base=base_paths(ICE7G), change=True),
        "snapshots": _snapshots(record, ages, grid="surface.webp", values="surface-change.tif"),
    }
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=f"Where the terrain layer crosses 0 m, the sea level of the slice. {TERRAIN_METHOD}",
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),), **relief),
        Product(id=f"{record.id}.ice", layer="ice", variant="extent", method=EXTENT_METHOD, legend=EXTENT_LEGEND,
                values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=_snapshots(record, ages, grid="surface.webp", values="surface-classes.tif"),
                **_common([record], ATTRIBUTION, resolution_m(1.0))),
    ])


def derive_bedrock(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Bedrock and ice thickness, from the grids the surface step writes."""
    ages = sorted(_files(lock))
    release_root = data_dir / "web" / release
    missing = [age for age in ages
               if not (release_root / record.id / slice_dir(slice_label(age)) / "bedrock.webp").exists()]
    if missing:
        raise RuntimeError(f"run the surface step first: no bedrock grids for {missing}")
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    return publish(release_root, [
        Product(id=f"{record.id}.bedrock", layer="terrain", variant="bedrock", method=BEDROCK_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(SUB_ICE),
                values=Values(quantity="elevation", units="m", base=base_paths(SUB_ICE), change=True),
                snapshots=_snapshots(record, ages, grid="bedrock.webp", values="bedrock-change.tif"),
                **_common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=_snapshots(record, ages, grid="ice-thickness.webp", values="ice-thickness.tif"),
                **_common([record], ATTRIBUTION, resolution_m(1.0), "reconstruction")),
    ])


STEPS = {"surface": derive_surface, "bedrock": derive_bedrock}
