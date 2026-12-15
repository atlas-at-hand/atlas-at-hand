"""GLAC-1D products: ice extent, terrain, coastline and ice thickness.

Steps run from `atlas derive glac-1d-pmip4 [--step ...]`, one snapshot per native
slice (261, every 100 years). GLAC-1D has no sea floor under ice shelves and no
bedrock variable, so it has no bedrock product. See the source-import skill for
the variables.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import terrain
from atlas.catalogue import LegendEntry, Product, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import (
    COASTLINE_COLOUR,
    DRAWN_METHOD,
    RELIEF_RAMP,
    SHARED,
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
from atlas.derivations.ice6g import EXTENT_LEGEND, GEBCO_ATTRIBUTION, SURFACE_CLASSES
from atlas.fetch import SourceLock, raw_path
from atlas.importers import glac1d
from atlas.sources import SourceRecord, get_source
from atlas.surface import SurfaceClass, to_north_up, write_cog
from atlas.terrain_tiles import SURFACE, base_paths, index_path

RECONSTRUCTION = "GLAC-1D"
RECONSTRUCTION_ID = "glac-1d"
ATTRIBUTION = "GLAC-1D: Tarasov et al. 2012; Tarasov and Peltier 2002; Briggs et al. 2014; Ivanovic et al. 2016"
PLACEMENT = (
    "Coordinates are cell centres on a 1 by 0.5 degree grid. The registration is undocumented, "
    "so positions are uncertain by up to half a cell."
)
CLASS_METHOD = (
    f"Land where HDCB is above 0, as PMIP4 recommends. Ice where the ice fraction ICEM is at least "
    f"{glac1d.ICE_THRESHOLD:g}, a majority rule the atlas chose because no document gives a threshold. "
    "Ice on land is grounded, ice off land floating."
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus "
    "GLAC-1D's HDC at the slice minus HDC at present, interpolated bilinearly from the 1 by 0.5 degree grid. HDC is the ice surface on "
    "grounded and floating ice, so the base is GEBCO's ice-surface grid everywhere, and ice shelves "
    "show their top surface rather than the sea floor. Heights are relative to the slice's sea "
    f"level. Changes smaller than about 50 km are smoothed. {PLACEMENT} {DRAWN_METHOD}"
)
THICKNESS_METHOD = (
    "Grounded ice thickness from HGLOBH on its native 0.5 by 0.25 degree grid. Floating ice thickness "
    "is HDC minus HDCB, as PMIP4 describes. Shown only where the ice extent layer has ice. HGLOBH "
    "has no units attribute, and the atlas assumes metres."
)
LAND_CLASSES = (ValueClass(value=0, label="Sea"), ValueClass(value=1, label="Land"))


def classify(data: glac1d.Slice) -> np.ndarray:
    """Surface classes on the model grid, south to north and 0 to 360 like the file."""
    land = data.hdcb > 0
    ice = data.icem >= glac1d.ICE_THRESHOLD
    classes = np.full(land.shape, SurfaceClass.OCEAN, dtype=np.uint8)
    classes[land & ~ice] = SurfaceClass.LAND
    classes[land & ice] = SurfaceClass.GROUNDED_ICE
    classes[~land & ice] = SurfaceClass.FLOATING_ICE
    return classes


def north_up(grid: np.ndarray, data: glac1d.Slice):
    # File longitudes are cell centres; to_north_up takes west edges.
    return to_north_up(grid, data.lat, data.lon - 180 / len(data.lon))


def _slices(record: SourceRecord, path: Path) -> list[tuple[int, float, str, int]]:
    epoch = record.conversion_epoch()
    return [(index, age, slice_label(age), bp_to_astronomical(age, epoch=epoch, unit="ka"))
            for index, age in enumerate(glac1d.ages(path))]


def _common(records: list[SourceRecord], attribution: str, resolution: int) -> dict:
    return product_common(records, RECONSTRUCTION, RECONSTRUCTION_ID, attribution, resolution)


def _ice_thickness(data: glac1d.Slice, classes: np.ndarray, index: int):
    """Thickness on HGLOBH's grid, NaN without ice, with the classes on that grid and its transform."""
    hglobh, transform = glac1d.read_thickness(SHARED["thickness"], index)
    fine = terrain.upsample_nearest(classes, hglobh.shape)
    shelf, _ = north_up(data.hdc - data.hdcb, data)
    shelf = terrain.upsample_nearest(shelf, hglobh.shape)
    thickness = np.select(
        [fine == SurfaceClass.GROUNDED_ICE, fine == SurfaceClass.FLOATING_ICE],
        [np.maximum(hglobh, 1.0), np.maximum(shelf, 1.0)],
        np.nan,
    ).astype(np.float32)
    return thickness, fine, transform


def _slice_grids(index: int, label: str, release_dir: Path, tags: dict) -> None:
    data = glac1d.read_slice(SHARED["topo"], index)
    out = release_dir / slice_dir(label)
    classes, transform = north_up(classify(data), data)
    delta, _ = north_up(data.hdc - SHARED["present"].hdc, data)
    write_grid(out / "surface.webp", delta, classes)
    write_change(out / "surface-change.tif", delta, transform, tags)
    write_cog(out / "surface-classes.tif", classes, transform, tags)
    thickness, fine, thickness_transform = _ice_thickness(data, classes, index)
    write_grid(out / "ice-thickness.webp", np.nan_to_num(thickness), fine)
    terrain.write_float_cog(out / "ice-thickness.tif", thickness, thickness_transform, tags | {"units": "m"}, "int16")


def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Terrain, coastline, ice extent and ice thickness, as in ice6g."""
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    topo = raw_path(data_dir, lock.get(glac1d.TOPO_FILE).sha256)
    thickness = raw_path(data_dir, lock.get(glac1d.THICKNESS_FILE).sha256)
    release_root = data_dir / "web" / release
    slices = _slices(record, topo)
    jobs = [(index, label, release_root / record.id,
             {"source_id": record.id, "source_file": glac1d.TOPO_FILE, "slice_index": str(index),
              "age": f"{label} ka BP", "astronomical_year": str(year)})
            for index, _, label, year in slices]
    present = glac1d.read_slice(topo, next(i for i, age, _, _ in slices if age == 0))
    run_parallel(_slice_grids, {"topo": topo, "thickness": thickness, "present": present}, jobs,
                 lambda job: f"grids for {job[1]} ka")

    def snapshots(**files: str) -> tuple:
        return tuple(ka_snapshot(year, label, **{k: f"{record.id}/{slice_dir(label)}/{v}" for k, v in files.items()})
                     for _, _, label, year in slices)

    relief = _common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))
    relief["terrain"] = index_path(SURFACE)
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP,
                values=Values(quantity="elevation", units="m", base=base_paths(SURFACE), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif"), **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice, with floating ice "
                        f"counted as sea. {TERRAIN_METHOD}"),
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),), floating_is_sea=True,
                values=Values(quantity="surface_class", classes=LAND_CLASSES, base=base_paths(SURFACE), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif", classes="surface-classes.tif"),
                **relief),
        Product(id=f"{record.id}.ice", layer="ice", variant="extent",
                method=f"{CLASS_METHOD} Shown at the native grid. {PLACEMENT}", legend=EXTENT_LEGEND,
                values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=snapshots(grid="surface.webp", values="surface-classes.tif"),
                **_common([record], ATTRIBUTION, resolution_m(0.5))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=snapshots(grid="ice-thickness.webp", values="ice-thickness.tif"),
                **_common([record], ATTRIBUTION, resolution_m(0.25))),
    ])


STEPS = {"surface": derive_surface}
