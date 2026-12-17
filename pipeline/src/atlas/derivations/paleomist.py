"""PaleoMIST 1.0 products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive paleomist-1.0 [--step ...]`, one snapshot per slice
from 0 to 27.5 ka (every 2,500 years). The file's values sit on nodes every 0.25
degrees. Surface classes are found on those nodes and taken to the atlas's 10
arc-minute cells from the nearest node; heights and thickness are interpolated
bilinearly. See the source-import skill for the variables.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from affine import Affine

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
from atlas.importers import paleomist
from atlas.regrid import bilinear_periodic, cell_centres
from atlas.sources import SourceRecord, get_source
from atlas.surface import SurfaceClass, write_cog
from atlas.terrain_tiles import PALEOMIST, SUB_ICE, base_paths, index_path

RECONSTRUCTION = "PaleoMIST 1.0"
RECONSTRUCTION_ID = "paleomist"
ATTRIBUTION = "PaleoMIST 1.0: Gowan et al. 2021, doi:10.1594/PANGAEA.905800, CC BY 4.0"
# The atlas's cells: 10 arc-minutes, north-up from -180, like ICE-6G_C's grid.
SHAPE = (1080, 2160)
TRANSFORM = Affine(1 / 6, 0, -180.0, 0, -1 / 6, 90.0)
# Thinner ice counts as none. The provider's smoothing leaves a few hundred cells of a metre or less.
ICE_MIN_M = 1.0
FREEBOARD = 1 - paleomist.ICE_DENSITY / paleomist.SEA_WATER_DENSITY

PLACEMENT = (
    "The file's values sit on nodes every 0.25 degrees, made by the provider from 5 km grids smoothed over 25 km. "
    "Classes come from the nearest node and heights are interpolated bilinearly to 10 arc-minute cells."
)
SLICES = (
    "Slices are 2,500 years apart, so a date between them shows the nearest slice, up to 1,250 years away, and the "
    "deglaciation from 20,000 to 7,500 years ago has only six slices."
)
CLASS_METHOD = (
    f"Ice where PaleoMIST's grounded ice thickness is at least {ICE_MIN_M:g} m. PaleoMIST models only grounded ice, "
    "but where its smoothed ice is too thin to rest on the sea floor (densities 910 kg/m3 for ice, from the provider, "
    "and 1028 kg/m3 for sea water, the atlas's choice) the atlas counts it as floating. Land where paleo_topography, "
    "the height above the slice's own sea level, is above 0. PaleoMIST has no ice shelves of today, such as the Ross "
    f"and Ronne, and no glaciers outside the great ice sheets. {PLACEMENT} {SLICES}"
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus PaleoMIST's "
    "paleo_topography at the slice minus at present. paleo_topography is the ice surface on grounded ice and the "
    "sea floor elsewhere, so the base is GEBCO's ice-surface grid where PaleoMIST has ice today and GEBCO's sub-ice "
    "grid where it has none, as under today's ice shelves. Where the atlas counts the ice as floating, its surface is "
    "the part of the ice above water (11 percent of its thickness). Heights are relative to the slice's sea level. "
    f"Changes smaller than about 25 km are smoothed. {PLACEMENT} {SLICES} {DRAWN_METHOD}"
)
BEDROCK_METHOD = (
    "Anomaly method: GEBCO_2026's sub-ice grid averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus "
    "the change in PaleoMIST's base_topography since present. base_topography is RTopo-2's bedrock with the "
    "modelled change in sea level and the ground's deformation, so heights are relative to the slice's sea level. "
    f"{PLACEMENT} {SLICES} {DRAWN_METHOD}"
)
THICKNESS_METHOD = (
    "PaleoMIST's grounded ice thickness, interpolated bilinearly and shown only where the ice extent layer has ice. "
    f"{PLACEMENT} {SLICES}"
)
LAND_CLASSES = (ValueClass(value=0, label="Sea"), ValueClass(value=1, label="Land"))


def classify(data: paleomist.Slice) -> np.ndarray:
    """Surface classes on the file's nodes."""
    ice = data.ice_thickness >= ICE_MIN_M
    floats = ice & (data.ice_thickness * paleomist.ICE_DENSITY < -data.base_topography * paleomist.SEA_WATER_DENSITY)
    classes = np.where(data.paleo_topography > 0, SurfaceClass.LAND, SurfaceClass.OCEAN).astype(np.uint8)
    classes[ice] = SurfaceClass.GROUNDED_ICE
    classes[floats] = SurfaceClass.FLOATING_ICE
    return classes


def surface(data: paleomist.Slice, classes: np.ndarray) -> np.ndarray:
    """Height of the top of the ground, the ice or the sea floor. Floating ice shows its part above water."""
    return np.where(classes == SurfaceClass.FLOATING_ICE, data.ice_thickness * FREEBOARD, data.paleo_topography)


def nearest(grid: np.ndarray, shape: tuple[int, int] = SHAPE) -> np.ndarray:
    """The value of the node nearest each cell's centre."""
    rows, cols = grid.shape
    lat = cell_centres(shape[0], 90, -180 / shape[0])
    lon = cell_centres(shape[1], -180, 360 / shape[1])
    row = np.rint((90 - lat) * (rows - 1) / 180).astype(int)
    col = np.rint((lon + 180) * cols / 360).astype(int) % cols
    return grid[row][:, col]


def bilinear(grid: np.ndarray, shape: tuple[int, int] = SHAPE) -> np.ndarray:
    """Bilinear values at each cell's centre from the nodes."""
    rows, cols = grid.shape
    lat = np.linspace(-90, 90, rows)
    lon = np.arange(cols) * 360 / cols
    # Nodes south to north, from 0 degrees east.
    nodes = np.roll(grid[::-1], -(cols // 2), axis=1)
    return bilinear_periodic(nodes, lat, lon, cell_centres(shape[0], 90, -180 / shape[0]),
                             cell_centres(shape[1], -180, 360 / shape[1]))


def present_ice(path: Path) -> np.ndarray:
    """Where PaleoMIST has ice today, on the atlas's 10 arc-minute cells. The terrain set uses it."""
    data = paleomist.read_slice(path, 0.0)
    return np.isin(nearest(classify(data)), (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))


def _slice_grids(age: float, label: str, release_dir: Path, tags: dict) -> None:
    data = paleomist.read_slice(SHARED["path"], age)
    out = release_dir / slice_dir(label)
    node_classes = classify(data)
    classes = nearest(node_classes)
    delta = bilinear(surface(data, node_classes) - SHARED["surface"])
    write_grid(out / "surface.webp", delta, classes)
    write_change(out / "surface-change.tif", delta, TRANSFORM, tags)
    write_cog(out / "surface-classes.tif", classes, TRANSFORM, tags)

    bed = bilinear(data.base_topography - SHARED["base"])
    write_grid(out / "bedrock.webp", bed, np.zeros_like(classes))
    write_change(out / "bedrock-change.tif", bed, TRANSFORM, tags)

    ice = np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))
    thickness = np.where(ice, np.maximum(bilinear(data.ice_thickness), 1.0), np.nan).astype(np.float32)
    write_grid(out / "ice-thickness.webp", np.nan_to_num(thickness), classes)
    terrain.write_float_cog(out / "ice-thickness.tif", thickness, TRANSFORM, tags | {"units": "m"}, "int16")


def derive_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Terrain, coastline, bedrock, ice extent and ice thickness."""
    gebco = get_source(terrain.GEBCO_SOURCE_ID)
    file = lock.get(paleomist.GRID_FILE)
    path = raw_path(data_dir, file.sha256)
    available = paleomist.ages(path)
    missing = [age for age in paleomist.AGES_KA if age not in available]
    if missing:
        raise RuntimeError(f"{paleomist.GRID_FILE} lacks slices {missing}")
    epoch = record.conversion_epoch()
    slices = [(age, slice_label(age), bp_to_astronomical(age, epoch=epoch, unit="ka")) for age in paleomist.AGES_KA]
    release_root = data_dir / "web" / release
    jobs = [(age, label, release_root / record.id,
             {"source_id": record.id, "source_file": file.name, "source_sha256": file.sha256,
              "age": f"{label} ka BP", "astronomical_year": str(year)})
            for age, label, year in slices]
    present = paleomist.read_slice(path, 0.0)
    run_parallel(_slice_grids, {"path": path, "surface": surface(present, classify(present)),
                                "base": present.base_topography}, jobs,
                 lambda job: f"grids for {job[1]} ka")

    def snapshots(**files: str) -> tuple:
        return tuple(ka_snapshot(year, label, **{k: f"{record.id}/{slice_dir(label)}/{v}" for k, v in files.items()})
                     for _, label, year in slices)

    def common(records: list[SourceRecord], attribution: str, resolution: int) -> dict:
        return product_common(records, RECONSTRUCTION, RECONSTRUCTION_ID, attribution, resolution)

    relief = common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(PALEOMIST),
                values=Values(quantity="elevation", units="m", base=base_paths(PALEOMIST), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif"), **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice, with floating ice "
                        f"counted as sea. {TERRAIN_METHOD}"),
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),), floating_is_sea=True,
                terrain=index_path(PALEOMIST),
                values=Values(quantity="surface_class", classes=LAND_CLASSES, base=base_paths(PALEOMIST), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif", classes="surface-classes.tif"),
                **relief),
        Product(id=f"{record.id}.bedrock", layer="terrain", variant="bedrock", method=BEDROCK_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(SUB_ICE),
                values=Values(quantity="elevation", units="m", base=base_paths(SUB_ICE), change=True),
                snapshots=snapshots(grid="bedrock.webp", values="bedrock-change.tif"), **relief),
        Product(id=f"{record.id}.ice", layer="ice", variant="extent", method=CLASS_METHOD, legend=EXTENT_LEGEND,
                values=Values(quantity="surface_class", classes=SURFACE_CLASSES),
                snapshots=snapshots(grid="surface.webp", values="surface-classes.tif"),
                **common([record], ATTRIBUTION, resolution_m(0.25))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=snapshots(grid="ice-thickness.webp", values="ice-thickness.tif"),
                **common([record], ATTRIBUTION, resolution_m(0.25))),
    ])


STEPS = {"surface": derive_surface}
