"""GLAC-1D products: ice extent, terrain, coastline and ice thickness.

Steps run from `atlas derive glac-1d-pmip4 [--step ...]`, one snapshot per native
slice (261, every 100 years). GLAC-1D has no sea floor under ice shelves and no
bedrock variable, so it has no bedrock product. See the source-import skill for
the variables.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from atlas import terrain, tiles
from atlas.catalogue import LegendEntry, Product, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import (
    COASTLINE_COLOUR,
    RELIEF_RAMP,
    SHARED,
    drawn,
    ka_snapshot,
    link_into_release,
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
    write_relief_tiles,
    write_thickness_tiles,
)
from atlas.derivations.ice6g import EXTENT_LEGEND, GEBCO_ATTRIBUTION, RELIEF_MAX_LEVEL, SURFACE_CLASSES, THICKNESS_MAX_LEVEL
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import glac1d
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source
from atlas.surface import SurfaceClass, to_north_up, write_cog, write_ice_image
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
    "Anomaly method: GEBCO_2026 averaged to 2 arc-minutes, plus GLAC-1D's HDC at the slice minus HDC "
    "at present, interpolated bilinearly from the 1 by 0.5 degree grid. HDC is the ice surface on "
    "grounded and floating ice, so the base is GEBCO's ice-surface grid everywhere, and ice shelves "
    "show their top surface rather than the sea floor. Heights are relative to the slice's sea "
    f"level. Changes smaller than about 50 km are smoothed. {PLACEMENT}"
)
THICKNESS_METHOD = (
    "Grounded ice thickness from HGLOBH on its native 0.5 by 0.25 degree grid. Floating ice thickness "
    "is HDC minus HDCB, as PMIP4 describes. Shown only where the ice extent layer has ice. HGLOBH "
    "has no units attribute, and the atlas assumes metres."
)
LAND_CLASSES = (ValueClass(value=0, label="Sea"), ValueClass(value=1, label="Land"))


def _lock(source_id: str) -> SourceLock:
    lock = load_lock(SOURCES_DIR, source_id)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {source_id} first")
    return lock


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


# Surface classes, ice extent and ice thickness.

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


def _surface_slice(index: int, label: str, release_dir: Path, derived_dir: Path, tags: dict) -> None:
    data = glac1d.read_slice(SHARED["topo"], index)
    classes, transform = north_up(classify(data), data)
    out = release_dir / slice_dir(label)
    cog = derived_dir / f"surface-classes.{label}ka.tif"
    write_cog(cog, classes, transform, tags)
    link_into_release(cog, out / "surface-classes.tif")
    write_ice_image(classes, out / "ice.png")

    thickness, _, thickness_transform = _ice_thickness(data, classes, index)
    cog = derived_dir / f"ice-thickness.{label}ka.tif"
    terrain.write_float_cog(cog, thickness, thickness_transform, tags | {"units": "m"}, "int16")
    link_into_release(cog, out / "ice-thickness.tif")
    write_thickness_tiles(thickness, thickness_transform, out / "ice-thickness", THICKNESS_MAX_LEVEL)


def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    topo = raw_path(data_dir, lock.get(glac1d.TOPO_FILE).sha256)
    thickness = raw_path(data_dir, lock.get(glac1d.THICKNESS_FILE).sha256)
    release_root = data_dir / "web" / release
    release_dir = release_root / record.id
    derived_dir = data_dir / "derived" / record.id
    jobs, extent, thick = [], [], []
    for index, age, label, year in _slices(record, topo):
        tags = {"source_id": record.id, "source_file": glac1d.TOPO_FILE, "slice_index": str(index),
                "age": f"{label} ka BP", "astronomical_year": str(year)}
        jobs.append((index, label, release_dir, derived_dir, tags))
        prefix = f"{record.id}/{slice_dir(label)}"
        extent.append(ka_snapshot(year, label, image=f"{prefix}/ice.png", values=f"{prefix}/surface-classes.tif"))
        thick.append(ka_snapshot(year, label, tiles=f"{prefix}/ice-thickness/{{z}}/{{x}}/{{y}}.png",
                                 values=f"{prefix}/ice-thickness.tif"))
    run_parallel(_surface_slice, {"topo": topo, "thickness": thickness}, jobs,
                 lambda job: f"derived surface {job[1]} ka")

    products = [
        Product(id=f"{record.id}.ice", layer="ice", variant="extent",
                method=f"{CLASS_METHOD} Shown at the native grid. {PLACEMENT}",
                legend=EXTENT_LEGEND,
                values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=tuple(extent), **_common([record], ATTRIBUTION, resolution_m(0.5))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), max_level=THICKNESS_MAX_LEVEL,
                values=Values(quantity="thickness", units="m"),
                snapshots=tuple(thick), **_common([record], ATTRIBUTION, resolution_m(0.25))),
    ]
    return publish(release_root, products)


# Terrain and coastline.

def _terrain_slice(index: int, label: str, release_dir: Path, derived_dir: Path, tags: dict) -> None:
    data = glac1d.read_slice(SHARED["topo"], index)
    base, transform, present = SHARED["base"], SHARED["transform"], SHARED["present"]
    delta = terrain.interpolate_to_grid(data.hdc - present.hdc, data.lat, data.lon, base.shape)
    elevation = (base + delta).astype(np.float32)
    classes, _ = north_up(classify(data), data)
    floating = terrain.upsample_nearest(classes == SurfaceClass.FLOATING_ICE, base.shape)
    out = release_dir / slice_dir(label)
    cog = derived_dir / f"terrain.{label}ka.tif"
    terrain.write_float_cog(cog, elevation, transform, tags, "int16")
    link_into_release(cog, out / "terrain.tif")
    land = ((elevation > 0) & ~floating).astype(np.float32)
    cog = derived_dir / f"land.{label}ka.tif"
    terrain.write_float_cog(cog, land, transform, tags | {"classes": "0=sea,1=land"}, "int16")
    link_into_release(cog, out / "land.tif")
    write_relief_tiles(elevation, transform, out / "terrain", RELIEF_MAX_LEVEL,
                       coastline_dir=out / "coastline", sea=floating)


def derive_terrain(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    surface, transform = terrain.gebco_bases(_lock(gebco.id), data_dir)["surface"]
    topo = raw_path(data_dir, lock.get(glac1d.TOPO_FILE).sha256)
    slices = _slices(record, topo)
    present = glac1d.read_slice(topo, next(i for i, age, _, _ in slices if age == 0))

    release_root = data_dir / "web" / release
    release_dir = release_root / record.id
    derived_dir = data_dir / "derived" / record.id
    base_cog = derived_dir / "terrain-base.tif"
    terrain.write_float_cog(base_cog, surface, transform, {
        "source_id": gebco.id, "method": "GEBCO_2026 ice-surface grid", "units": "m above mean sea level",
    }, "int16")
    link_into_release(base_cog, release_dir / "terrain-base.tif")

    jobs, snapshots_terrain, snapshots_coast = [], [], []
    for index, age, label, year in slices:
        tags = {"source_id": record.id, "source_file": glac1d.TOPO_FILE, "slice_index": str(index),
                "base_source_id": gebco.id, "age": f"{label} ka BP", "astronomical_year": str(year),
                "units": "m above the slice's sea level"}
        jobs.append((index, label, release_dir, derived_dir, tags))
        prefix = f"{record.id}/{slice_dir(label)}"
        snapshots_terrain.append(ka_snapshot(year, label, tiles=f"{prefix}/terrain/{{z}}/{{x}}/{{y}}.webp",
                                             values=f"{prefix}/terrain.tif"))
        snapshots_coast.append(ka_snapshot(year, label, tiles=f"{prefix}/coastline/{{z}}/{{x}}/{{y}}.png",
                                           values=f"{prefix}/land.tif"))
    run_parallel(_terrain_slice, {"topo": topo, "base": surface, "transform": transform, "present": present},
                 jobs, lambda job: f"derived terrain {job[1]} ka")

    common = _common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(terrain.GEBCO_FACTOR / 240))
    common["max_level"] = RELIEF_MAX_LEVEL
    products = [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(),
                values=Values(quantity="elevation", units="m", base=(f"{record.id}/terrain-base.tif",)),
                snapshots=tuple(snapshots_terrain), **common),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice, with floating ice "
                        f"counted as sea. {TERRAIN_METHOD}"),
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),),
                values=Values(quantity="surface_class", classes=LAND_CLASSES),
                snapshots=tuple(snapshots_coast), **common),
    ]
    return publish(release_root, products)


# Grids for the WebGL renderer, which adds them to the terrain of atlas.terrain_tiles.

def _grid_slice(index: int, label: str, release_dir: Path, tags: dict) -> None:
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


def derive_grids(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Every GLAC-1D product as grids for the WebGL renderer."""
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
    run_parallel(_grid_slice, {"topo": topo, "thickness": thickness, "present": present}, jobs,
                 lambda job: f"grids for {job[1]} ka")

    def snapshots(**files: str) -> tuple:
        return tuple(ka_snapshot(year, label, **{k: f"{record.id}/{slice_dir(label)}/{v}" for k, v in files.items()})
                     for _, _, label, year in slices)

    relief = _common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))
    relief["terrain"] = index_path(SURFACE)
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=drawn(TERRAIN_METHOD),
                legend=relief_legend(), ramp=RELIEF_RAMP,
                values=Values(quantity="elevation", units="m", base=base_paths(SURFACE), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif"), **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice, with floating ice "
                        f"counted as sea. {drawn(TERRAIN_METHOD)}"),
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
                legend=thickness_legend(), ramp=tuple(tiles.THICKNESS_STOPS),
                values=Values(quantity="thickness", units="m"),
                snapshots=snapshots(grid="ice-thickness.webp", values="ice-thickness.tif"),
                **_common([record], ATTRIBUTION, resolution_m(0.25))),
    ])


STEPS = {"surface": derive_surface, "terrain": derive_terrain}
# Runs only with --step grids, into a release of its own (see ice6g).
OPTIONAL_STEPS = {"grids": derive_grids}
