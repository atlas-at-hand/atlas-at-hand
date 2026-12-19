"""ICE-7G_NA (VM7) products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive ice-7g_na-vm7-1deg [--step ...]`. Each slice is a small
grid of 10 arc-minutes, interpolated from the model's 1-degree cells (atlas.ice7g_fine).
The renderer adds the change since present to the modern terrain of atlas.terrain_tiles
(the anomaly method, see atlas.terrain).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import ice7g_fine, ice_margins, terrain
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
from atlas.surface import write_cog
from atlas.terrain_tiles import ICE7G, SUB_ICE, base_paths, index_path

RECONSTRUCTION = "ICE-7G_NA (VM7)"
RECONSTRUCTION_ID = "ice-7g_na"
ATTRIBUTION = "ICE-7G_NA (VM7): Peltier 2020; Roy and Peltier 2015, 2017, 2018"
PLACEMENT = (
    "The model's coordinates are cell centres on a 1-degree grid. The registration is undocumented, "
    "so positions are uncertain by up to half a cell (30 arc-minutes)."
)
# What the published files lack, compared with the ICE-6G_C files the atlas used before.
COARSE = (
    "The model is published only at 1 degree, without land or ice fractions and without the "
    "height of ice-shelf tops, so the edges shown are interpolated from 1-degree cells, not modelled "
    "at 10 arc-minutes."
)
EXTENT_METHOD = (
    "The files have no masks, so the atlas derives them on a 10 arc-minute grid. The share of the "
    "model's ice cells (stgit above 0) is interpolated bilinearly and rounded with a Gaussian of "
    f"{ice7g_fine.ROUND_CELLS / ice7g_fine.CELLS_PER_DEGREE:g} degrees, so the corners of the 1-degree "
    "cells do not show. Ice lies where that share reaches half the largest share within a degree, or "
    "up to two thirds where that largest share is small, so a lone model cell keeps about its area, "
    "after a shift by the relief on land: where GEBCO's ground lies lower than the model's present-day "
    "bedrock, as in valleys, the ice reaches further, and where it lies higher, as on ridges, the ice "
    "draws back, except near the model's present-day ice. The shift is up to half a model cell per "
    f"{ice7g_fine.RELIEF_SCALE:g} m. Where a slice has ice that today lacks, ground is compared with the "
    "land around it rather than the model's cells, which along a coast are half sea, and at sea the ice "
    "reaches over the shelf, where ice sheets grounded, and draws back from water deeper than "
    f"{ice7g_fine.SHELF_DEPTH:g} m below the sea of the slice. Ice where the interpolated Topo is above 0 is grounded, and "
    "floating where it is not, since Topo is the sea floor under floating ice. Lines of ice one cell "
    f"wide and patches of ice smaller than {ice7g_fine.SPECK_CELLS} cells are taken away, and holes "
    f"in the ice smaller than {ice7g_fine.HOLE_CELLS} cells are filled. {COARSE} {PLACEMENT}"
)
MARGIN_METHOD = (
    "Where mapped margins cover a slice, they take the place of the model's edges beyond the model's "
    "present-day ice: NADI-1's optimal margins for North America (25 to 1 ka), DATED-1's most-credible "
    "margins for the Eurasian ice sheets (25 to 10 ka) and PaleoGrIS 1.0's isochrones for Greenland "
    "(14 to 6.5 ka). Each speaks for the land and sea within "
    f"{ice_margins.DOMAIN_KM:g} km of any ice it ever shows. Between two mapped ages the margin moves "
    "evenly from one to the other. PaleoGrIS's isochrones count as the middle of their windows, its "
    "extent at the Last Glacial Maximum, halfway between the least and the most of its review, holds "
    "from 25 to 19 ka, and its last extent holds down to 0.5 ka. The model's ice surface and thickness "
    "are kept, so ice that only the margins show lies flat on the ground and is 1 m thick in the "
    "thickness layer. Iceland, Antarctica, Patagonia and the mountains keep the model's edges."
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus "
    "ICE-7G_NA's surface at the slice minus its surface at present, interpolated bilinearly from the "
    "1-degree grid to 10 arc-minutes and rounded like the ice extent. The surface is Topo where the ice "
    "extent layer has ice and the model's bedrock beside it, so the ice does not raise the ground "
    "next to it. Topo is the ice surface on grounded ice and the sea floor under floating "
    "ice, so the base is GEBCO's ice-surface grid, except where GEBCO's ice floats inside the model's "
    "present-day floating ice, where it is GEBCO's sub-ice grid. GEBCO's ice counts as floating where "
    "its top is lower than grounded ice on its sub-ice ground could be. Heights are relative to the "
    "slice's sea level. Changes smaller than about 100 km are smoothed by the interpolation, and the "
    "model grid's undocumented registration leaves up to 30 arc-minutes of positional uncertainty in "
    f"the change. {COARSE} {DRAWN_METHOD}"
)
BEDROCK_METHOD = (
    "Anomaly method: GEBCO_2026's sub-ice grid averaged to 30 arc-seconds (2 arc-minutes in the "
    "inspector), plus the change in ICE-7G_NA bedrock since present, interpolated bilinearly from "
    "the 1-degree grid to 10 arc-minutes and rounded like the ice extent. Model bedrock is Topo minus ice thickness (stgit) under "
    "grounded ice, and Topo elsewhere, since Topo is the sea floor under floating ice. Heights are "
    f"relative to the slice's sea level. {DRAWN_METHOD}"
)
THICKNESS_METHOD = (
    "ICE-7G_NA ice thickness (stgit), interpolated bilinearly from the 1-degree grid to 10 "
    "arc-minutes, rounded like the ice extent, and rounded to whole metres, where the ice extent layer has ice. Summed over the "
    f"globe it stays within 1 percent of the 1-degree volume. {PLACEMENT}"
)


def _slice_grids(sha256: str, label: str, release_dir: Path, tags: dict) -> None:
    data = ice7g_na.read_slice(raw_path(SHARED["data_dir"], sha256))
    out = release_dir / slice_dir(label)
    fine = ice7g_fine.slice_grids(data, SHARED["present"], SHARED["relief"], float(label))
    transform = ice7g_fine.TRANSFORM

    write_grid(out / "surface.webp", fine.delta, fine.classes)
    write_change(out / "surface-change.tif", fine.delta, transform, tags)
    write_cog(out / "surface-classes.tif", fine.classes, transform, tags)

    write_grid(out / "bedrock.webp", fine.bedrock_delta, np.zeros_like(fine.classes))
    write_change(out / "bedrock-change.tif", fine.bedrock_delta, transform, tags)

    write_grid(out / "ice-thickness.webp", fine.thickness, fine.classes)
    terrain.write_float_cog(out / "ice-thickness.tif", np.where(fine.thickness > 0, fine.thickness, np.nan),
                            transform, tags | {"units": "m"}, "int16")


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


def _margins() -> tuple[list[SourceRecord], str]:
    """The records and credit of the mapped margins, for the products whose ice they shape."""
    return [get_source(i) for i in ice_margins.SOURCE_IDS], f"; {ice_margins.ATTRIBUTION}"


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
                 {"data_dir": data_dir, "present": present, "relief": ice7g_fine.relief(data_dir, present)},
                 jobs, lambda job: f"grids for {job[1]} ka")

    ages = sorted(files)
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    margins, credit = _margins()
    relief = _common([record, gebco, *margins], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}{credit}", resolution_m(1 / 120))
    relief |= {
        "terrain": index_path(ICE7G),
        "values": Values(quantity="elevation", units="m", base=base_paths(ICE7G), change=True),
        "snapshots": _snapshots(record, ages, grid="surface.webp", values="surface-change.tif"),
    }
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface",
                method=f"{TERRAIN_METHOD} {MARGIN_METHOD} Under floating ice the map shows sea floor at least 1 m deep.",
                legend=relief_legend(), ramp=RELIEF_RAMP, floating_is_sea=True, **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice, with floating ice "
                        "counted as sea: under it the model's Topo is the sea floor, but the anomaly method can "
                        f"lift the sea floor above sea level where GEBCO's is shallower. {TERRAIN_METHOD} {MARGIN_METHOD}"),
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),), floating_is_sea=True, **relief),
        Product(id=f"{record.id}.ice", layer="ice", variant="extent", method=f"{EXTENT_METHOD} {MARGIN_METHOD}",
                legend=EXTENT_LEGEND, values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=_snapshots(record, ages, grid="surface.webp", values="surface-classes.tif"),
                **_common([record, *margins], ATTRIBUTION + credit, resolution_m(1.0))),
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
    margins, credit = _margins()
    return publish(release_root, [
        Product(id=f"{record.id}.bedrock", layer="terrain", variant="bedrock", method=BEDROCK_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(SUB_ICE),
                values=Values(quantity="elevation", units="m", base=base_paths(SUB_ICE), change=True),
                snapshots=_snapshots(record, ages, grid="bedrock.webp", values="bedrock-change.tif"),
                **_common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=f"{THICKNESS_METHOD} {MARGIN_METHOD}",
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=_snapshots(record, ages, grid="ice-thickness.webp", values="ice-thickness.tif"),
                **_common([record, *margins], ATTRIBUTION + credit, resolution_m(1.0))),
    ])


STEPS = {"surface": derive_surface, "bedrock": derive_bedrock}
