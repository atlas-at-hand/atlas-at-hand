"""PaleoMIST 1.0 products: ice extent, terrain, coastline, bedrock and ice thickness.

Steps run from `atlas derive paleomist-1.0 [--step ...]`, one snapshot per slice
from 0 to 27.5 ka (every 2,500 years). The file's values sit on nodes every 0.25
degrees. Bed and ice thickness are interpolated bilinearly to the atlas's 10
arc-minute cells before land, ice and floating ice are told apart. PaleoMIST has
no ice shelves, so today's come from GEBCO (`Today`). See the source-import skill
for the variables.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from affine import Affine
from scipy import ndimage

from atlas import terrain
from atlas.catalogue import LegendEntry, Product, Uncertainty, ValueClass, Values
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
from atlas.gebco_stream import half_minute_path
from atlas.grids import mean_blocks
from atlas.importers import paleomist
from atlas.regrid import bilinear_periodic, cell_centres
from atlas.sources import SourceRecord, get_source
from atlas.surface import SurfaceClass, write_cog
from atlas.terrain import afloat
from atlas.terrain_tiles import PALEOMIST, SUB_ICE, base_paths, index_path

RECONSTRUCTION = "PaleoMIST 1.0"
RECONSTRUCTION_ID = "paleomist"
ATTRIBUTION = "PaleoMIST 1.0: Gowan et al. 2021, doi:10.1594/PANGAEA.905800, CC BY 4.0"
# The atlas's cells: 10 arc-minutes, north-up from -180, which divide the terrain's grids evenly.
SHAPE = (1080, 2160)
TRANSFORM = Affine(1 / 6, 0, -180.0, 0, -1 / 6, 90.0)
# Thinner ice counts as none. The provider's smoothing leaves a few hundred cells of a metre or less.
ICE_MIN_M = 1.0
# Today's ice that the model lacks is added at an earlier slice when the model's ice covers this share of its own
# ice of today within RING cells of it.
RING = 2
# GEBCO's two grids differ by a metre or so in many places without ice, and its lakes are no ice either.
OBSERVED_MIN_M = 10.0
COVERED = 0.9
# How far the margins of the model's ice are rounded, in kilometres (one standard deviation).
ROUNDING_KM = 15.0

PLACEMENT = (
    "The file's values sit on nodes every 0.25 degrees, made by the provider from 5 km grids smoothed over 25 km. "
    "Bed and ice thickness are interpolated bilinearly to 10 arc-minute cells before land, ice and floating ice are "
    "told apart."
)
SLICES = (
    "Slices are 2,500 years apart, so a date between them shows the nearest slice, up to 1,250 years away, and the "
    "deglaciation from 20,000 to 7,500 years ago has only six slices."
)
CLASS_METHOD = (
    f"Ice where PaleoMIST's grounded ice thickness is at least {ICE_MIN_M:g} m on more than half of the ground nearby, "
    f"weighted by a Gaussian of {ROUNDING_KM:g} km each way. This rounds off the steps of the model's rows, 28 km "
    "apart, that its margins show near the poles. PaleoMIST models only grounded ice, "
    "but where its smoothed ice is too thin to rest on the sea floor (densities 910 kg/m3 for ice, from the provider, "
    "and 1028 kg/m3 for sea water, the atlas's choice) the atlas counts it as floating. Land where paleo_topography, "
    "the height above the slice's own sea level, is above 0. PaleoMIST has no ice shelves and no glaciers outside "
    "the great ice sheets. The atlas adds the ice of today that PaleoMIST lacks, mostly ice shelves such as the Ross "
    "and Ronne, from GEBCO_2026's ice-surface and sub-ice grids, where they cover half a cell or more. It adds them "
    "today, and at an earlier slice where PaleoMIST's ice still covers at least 90 percent of its own ice of today "
    "within two cells of them, so where its grounding line lies at or seaward of today's. Elsewhere it adds none, "
    f"and the sea is open where PaleoMIST has no ice. {PLACEMENT} {SLICES}"
)
SHELVES = (
    "Ice shelves come from GEBCO_2026's grids as they are today. At earlier slices they keep today's outline and "
    "thickness, which is no reconstruction: a shelf in front of an ice sheet larger than today's was probably "
    "larger too, and it may have broken up at times that the slices miss."
)
UNCERTAINTY = (
    "PaleoMIST gives no uncertainty per cell. The paper puts the largest ice volume at 116 m of sea level. Later "
    "studies find too little ice on Greenland before the Holocene (Gowan 2023). Slices 2,500 years apart miss "
    f"faster changes. {SHELVES}"
)
TERRAIN_METHOD = (
    "Anomaly method: GEBCO_2026 averaged to 30 arc-seconds (2 arc-minutes in the inspector), plus PaleoMIST's "
    "paleo_topography at the slice minus at present. The base is GEBCO's ice-surface grid, and its sub-ice grid "
    "where GEBCO's ice floats, so today's ice shelves count as sea. paleo_topography is the ice surface on grounded "
    "ice and the sea floor elsewhere. Under today's ice shelves the change is measured from PaleoMIST's sea floor of "
    "today, so its grounded ice there at an earlier slice rises from the sea floor. Where the atlas counts "
    "PaleoMIST's ice as floating, the terrain shows sea: the sea floor, rising to 0 m at the grounding line as the "
    "ice nears the thickness at which it would rest on the ground, so the coast follows the grounding line. "
    "Heights are relative to the slice's sea level. "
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
    "Where the atlas adds today's ice from GEBCO_2026, the thickness is GEBCO's ice surface minus its sub-ice ground, "
    f"averaged over the cell. {PLACEMENT} {SLICES}"
)
LAND_CLASSES = (ValueClass(value=0, label="Sea"), ValueClass(value=1, label="Land"))


def classify(data: paleomist.Slice, ice: np.ndarray | None = None) -> np.ndarray:
    """Surface classes of the model alone. `ice` replaces the test of its thickness, as `rounded_ice` does."""
    ice = data.ice_thickness >= ICE_MIN_M if ice is None else ice
    floats = ice & (data.ice_thickness * paleomist.ICE_DENSITY < -data.base_topography * paleomist.SEA_WATER_DENSITY)
    classes = np.where(data.paleo_topography > 0, SurfaceClass.LAND, SurfaceClass.OCEAN).astype(np.uint8)
    classes[ice] = SurfaceClass.GROUNDED_ICE
    classes[floats] = SurfaceClass.FLOATING_ICE
    return classes


def surface(data: paleomist.Slice, classes: np.ndarray) -> np.ndarray:
    """Height of the top of the ground or the ice, or below floating ice a sea floor that rises to 0 m at the
    grounding line. Heights change smoothly from cell to cell, so that a coast drawn at 0 m between cells has
    no steps."""
    # How far the ice falls short of resting on the ground, as a negative height.
    short = data.ice_thickness + data.base_topography * paleomist.SEA_WATER_DENSITY / paleomist.ICE_DENSITY
    return np.where(classes == SurfaceClass.FLOATING_ICE, np.maximum(data.base_topography, np.minimum(short, 0)),
                    data.paleo_topography)


def rounded_ice(thickness: np.ndarray, sigma_km: float = ROUNDING_KM) -> np.ndarray:
    """Ice where more than half of the ground within about sigma_km has it, on a global north-up grid.

    The nodes lie 28 km apart from north to south but only 6 km from west to east near the poles, so the
    model's margins there come in steps of whole rows. A Gaussian of the same width in kilometres each way
    rounds them off.
    """
    rows, cols = thickness.shape
    share = (thickness >= ICE_MIN_M).astype(np.float32)
    cell_km = 2 * np.pi * 6371.0 / cols
    share = ndimage.gaussian_filter1d(share, sigma_km / (cell_km * cols / (2 * rows)), axis=0, mode="nearest")
    lat = np.radians(cell_centres(rows, 90, -180 / rows))
    for row in range(rows):
        across = sigma_km / (cell_km * max(np.cos(lat[row]), 1e-3))
        if across < cols / 4:
            share[row] = ndimage.gaussian_filter1d(share[row], across, mode="wrap")
        else:
            share[row] = share[row].mean()
    return share > 0.5


def bilinear(grid: np.ndarray, shape: tuple[int, int] = SHAPE) -> np.ndarray:
    """Bilinear values at each cell's centre from the nodes."""
    rows, cols = grid.shape
    lat = np.linspace(-90, 90, rows)
    lon = np.arange(cols) * 360 / cols
    # Nodes south to north, from 0 degrees east.
    nodes = np.roll(grid[::-1], -(cols // 2), axis=1)
    return bilinear_periodic(nodes, lat, lon, cell_centres(shape[0], 90, -180 / shape[0]),
                             cell_centres(shape[1], -180, 360 / shape[1]))


def to_cells(data: paleomist.Slice, shape: tuple[int, int] = SHAPE) -> paleomist.Slice:
    """The slice on the atlas's cells. Bed and thickness are interpolated before any class is found, so
    classes follow smooth lines instead of the nodes' squares."""
    base, thickness = bilinear(data.base_topography, shape), bilinear(data.ice_thickness, shape)
    return paleomist.Slice(age_ka=data.age_ka, paleo_topography=base + thickness, base_topography=base,
                           ice_thickness=thickness, sea_level=bilinear(data.sea_level, shape))


def is_ice(classes: np.ndarray) -> np.ndarray:
    return np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE))


@dataclass(frozen=True)
class Observed:
    """GEBCO's ice of today on the atlas's cells: where it covers half a cell or more, where floating ice
    does, and the ice's mean thickness, surface minus sub-ice ground."""

    ice: np.ndarray
    shelf: np.ndarray
    thickness: np.ndarray

    @property
    def classes(self) -> np.ndarray:
        """Grounded and floating ice, and 0 where there is none."""
        out = np.where(self.ice, SurfaceClass.GROUNDED_ICE, 0).astype(np.uint8)
        out[self.shelf] = SurfaceClass.FLOATING_ICE
        return out


def observed(surface_grid: np.ndarray, sub_ice: np.ndarray, shape: tuple[int, int] = SHAPE) -> Observed:
    """Today's ice from GEBCO's grids, north up and global, on cells that a whole number of their cells fill."""
    factor = surface_grid.shape[0] // shape[0]
    shares = np.zeros((3, *shape), np.float32)
    band = factor * 60
    for start in range(0, surface_grid.shape[0], band):
        top = np.asarray(surface_grid[start:start + band], np.float32)
        ground = np.asarray(sub_ice[start:start + band], np.float32)
        ice = top - ground >= OBSERVED_MIN_M
        shelf = ice & afloat(top, ground)
        rows = slice(start // factor, (start + band) // factor)
        for i, grid in enumerate((ice, shelf, np.where(ice, top - ground, 0))):
            shares[i, rows] = mean_blocks(grid.astype(np.float32), factor)
    ice, shelf = shares[0] >= 0.5, shares[1] >= 0.5
    thickness = np.where(ice, shares[2] / np.maximum(shares[0], 1e-6), 0).astype(np.float32)
    return Observed(ice=ice, shelf=shelf, thickness=thickness)


def label_round(mask: np.ndarray) -> np.ndarray:
    """Connected regions of a mask, touching across corners and across 180 degrees, numbered from 1."""
    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    parent = np.arange(count + 1)

    def root(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    west, east, rows = labels[:, 0], labels[:, -1], labels.shape[0]
    for step in (-1, 0, 1):
        a = west[max(0, -step):rows - max(0, step)]
        b = east[max(0, step):rows - max(0, -step)]
        for x, y in set(zip(a[(a > 0) & (b > 0)].tolist(), b[(a > 0) & (b > 0)].tolist())):
            parent[root(x)] = root(y)
    roots = np.array([root(i) for i in range(count + 1)])
    return np.unique(roots, return_inverse=True)[1].reshape(roots.shape)[labels]


@dataclass(frozen=True)
class Today:
    """What the atlas adds to the model from today's observed ice.

    `regions` numbers the connected pieces of GEBCO's ice shelves and of the other ice that PaleoMIST lacks today.
    `edge` gives the cells of PaleoMIST's own ice of today within RING cells of a region that region's number.
    """

    observed: Observed
    regions: np.ndarray
    edge: np.ndarray

    def added(self, model: np.ndarray, age: float) -> np.ndarray:
        """The regions to add at a slice: all of them today, and earlier those whose edge the model's ice
        still covers, so that its grounding line lies at or seaward of today's."""
        if age == 0:
            return self.regions > 0
        count = int(self.regions.max()) + 1
        total = np.bincount(self.edge.ravel(), minlength=count)
        kept = np.bincount(self.edge[is_ice(model)].ravel(), minlength=count)
        keep = (total > 0) & (kept >= COVERED * total)
        keep[0] = False
        return keep[self.regions]


def today(observed_ice: Observed, present: np.ndarray) -> Today:
    """Today's additions, from GEBCO's ice and the model's classes of today."""
    model_ice = is_ice(present)
    regions = label_round(observed_ice.shelf | (observed_ice.ice & ~model_ice))
    near = ndimage.maximum_filter(regions, size=2 * RING + 1, mode=("nearest", "wrap"))
    return Today(observed=observed_ice, regions=regions, edge=np.where(model_ice & (regions == 0), near, 0))


def snapshot(data: paleomist.Slice, present: paleomist.Slice, now: Today) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Classes, change in height since today and ice thickness of a slice on the atlas's cells.

    Both slices must already be on the cells. Under today's ice shelves the change is measured from
    the model's sea floor of today, since the terrain there is GEBCO's sea floor.
    """
    model = classify(data, rounded_ice(data.ice_thickness))
    add = now.added(model, data.age_ka) & ~is_ice(model)
    classes = model.copy()
    classes[add] = now.observed.classes[add]
    if data.age_ka == 0:
        classes[now.observed.shelf] = SurfaceClass.FLOATING_ICE
        delta = np.zeros(model.shape, np.float32)
    else:
        present_surface = surface(present, classify(present, rounded_ice(present.ice_thickness)))
        reference = np.where(now.observed.shelf, present.base_topography, present_surface)
        delta = (surface(data, model) - reference).astype(np.float32)
    thickness = np.where(add, now.observed.thickness, data.ice_thickness)
    thickness = np.where(is_ice(classes), np.maximum(thickness, 1.0), np.nan).astype(np.float32)
    return classes, delta, thickness


def _slice_grids(age: float, label: str, release_dir: Path, tags: dict) -> None:
    data = to_cells(paleomist.read_slice(SHARED["path"], age))
    out = release_dir / slice_dir(label)
    classes, delta, thickness = snapshot(data, SHARED["present"], SHARED["today"])
    write_grid(out / "surface.webp", delta, classes)
    write_change(out / "surface-change.tif", delta, TRANSFORM, tags)
    write_cog(out / "surface-classes.tif", classes, TRANSFORM, tags)

    bed = data.base_topography - SHARED["present"].base_topography
    write_grid(out / "bedrock.webp", bed, np.zeros_like(classes))
    write_change(out / "bedrock-change.tif", bed, TRANSFORM, tags)

    write_grid(out / "ice-thickness.webp", np.nan_to_num(thickness), classes)
    terrain.write_float_cog(out / "ice-thickness.tif", thickness, TRANSFORM, tags | {"units": "m"}, "int16")


def present_today(root: Path, path: Path) -> tuple[paleomist.Slice, Today]:
    """The model's slice of today on the atlas's cells, and what the atlas adds to it from GEBCO."""
    present = to_cells(paleomist.read_slice(path, 0.0))
    grids = (np.load(half_minute_path(root, key), mmap_mode="r") for key in ("surface", "sub_ice"))
    return present, today(observed(*grids), classify(present, rounded_ice(present.ice_thickness)))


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
    present, now = present_today(data_dir, path)
    run_parallel(_slice_grids, {"path": path, "present": present, "today": now}, jobs,
                 lambda job: f"grids for {job[1]} ka")

    def snapshots(**files: str) -> tuple:
        return tuple(ka_snapshot(year, label, **{k: f"{record.id}/{slice_dir(label)}/{v}" for k, v in files.items()})
                     for _, label, year in slices)

    def common(records: list[SourceRecord], attribution: str, resolution: int) -> dict:
        return product_common(records, RECONSTRUCTION, RECONSTRUCTION_ID, attribution, resolution) | {
            "uncertainty": Uncertainty(state="qualitative", text=UNCERTAINTY)}

    relief = common([record, gebco], f"{GEBCO_ATTRIBUTION}; {ATTRIBUTION}", resolution_m(1 / 120))
    return publish(release_root, [
        Product(id=f"{record.id}.terrain", layer="terrain", variant="surface", method=TERRAIN_METHOD,
                legend=relief_legend(), ramp=RELIEF_RAMP, terrain=index_path(PALEOMIST),
                values=Values(quantity="elevation", units="m", base=base_paths(PALEOMIST), change=True),
                snapshots=snapshots(grid="surface.webp", values="surface-change.tif"), **relief),
        Product(id=f"{record.id}.coastline", layer="coastline",
                method=("Where the terrain layer crosses 0 m, the sea level of the slice. Floating ice lies "
                        f"below 0 m in it. {TERRAIN_METHOD}"),
                legend=(LegendEntry(label="Coastline", colour=COASTLINE_COLOUR),),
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
                **common([record, gebco], f"{ATTRIBUTION}; {GEBCO_ATTRIBUTION}", resolution_m(0.25))),
        Product(id=f"{record.id}.ice-thickness", layer="ice", variant="thickness", method=THICKNESS_METHOD,
                legend=thickness_legend(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m"),
                snapshots=snapshots(grid="ice-thickness.webp", values="ice-thickness.tif"),
                **common([record, gebco], f"{ATTRIBUTION}; {GEBCO_ATTRIBUTION}", resolution_m(0.25))),
    ])


STEPS = {"surface": derive_surface}
