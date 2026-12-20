"""Sea ice that lasts through the summer, now and at the Last Glacial Maximum.

`atlas derive sea-ice-index-4` writes one product with two snapshots, from the Sea Ice
Index and GLOMAP. A grid holds how far the ice is above or below the share that counts
as ice, so the renderer can draw a smooth edge between cells. The sources' coasts are far
coarser than the atlas's, so the values go on over land, and the renderer draws ice only
where the terrain of the date lies below the sea.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.warp import Resampling, reproject
from scipy import ndimage
from scipy.ndimage import distance_transform_edt, label

from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations.common import product_common, publish, resolution_m, write_grid
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import glomap, sea_ice_index
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source
from atlas.surface import write_cog
from atlas.terrain import interpolate_to_grid

PRODUCT_ID = "sea-ice"
SHAPE = (720, 1440)
TRANSFORM = Affine(360 / SHAPE[1], 0, -180, 0, -180 / SHAPE[0], 90)
SEA_ICE_COLOUR = "#dfeaf2"
# Shares run from 0 to 1. Ice in half of the years, or over half of a cell, counts.
THRESHOLD = 0.5
# The Gaussian, in cells of the atlas's grid, that rounds GLOMAP's 1-degree cells, as atlas.ice7g_fine does.
ROUND_CELLS = 2.0
# Steps of a grid per unit of share.
SCALE = 1000
OPEN, ICE, LAND = 0, 1, 2
VALUE_CLASSES = (
    ValueClass(value=OPEN, label="No sea ice at the end of summer"),
    ValueClass(value=ICE, label="Sea ice all year"),
    ValueClass(value=LAND, label="Land in the source"),
)
ATTRIBUTION = "Sea Ice Index: Fetterer et al. 2025 (NSIDC); GLOMAP: Paul et al. 2020 (CC BY 4.0), changed"
METHOD = (
    "Sea ice in the month with the least of it, so ice that lasts all year. There are two snapshots, and every "
    "date shows the nearer one. 1981 to 2010: cells with ice (a mean concentration of 15 percent or more) in at "
    "least half of the 30 Septembers in the north and Februaries in the south, from the Sea Ice Index, as NSIDC "
    "computes its median edge. In the north only the pack around the pole is kept, because the satellites see "
    "false ice in narrow water near land. Last Glacial Maximum, 23,000 to 19,000 years before present: a sea-ice fraction "
    "of one half or more in August in the north and February in the south, from GLOMAP. Both are interpolated "
    "to a quarter of a degree, GLOMAP's then rounded with a Gaussian of 55 km so that its 1-degree cells "
    "do not show. Both are continued to the coast of the date and drawn only where the atlas's terrain lies "
    "below sea level."
)
UNCERTAINTY = (
    "Nothing is reconstructed between the two snapshots. Studies find a minimum of Arctic sea ice between about "
    "9000 and 3000 BCE, and more ice after it. The glacial edge joins scattered records."
)


def fill_land(share: np.ndarray, sea: np.ndarray) -> np.ndarray:
    """Give cells that are not sea the value of the nearest cell that is."""
    nearest = distance_transform_edt(~sea, return_distances=False, return_indices=True)
    return share[tuple(nearest)]


def main_pack(share: np.ndarray, sea: np.ndarray) -> np.ndarray:
    """Take away the ice that is not part of the largest connected patch.

    Microwaves from land look like ice in narrow water: in the Gulf of Ob the source has ice
    in all 30 Septembers, as in dozens of other inlets that lie far from the pack.
    """
    patches, _ = label((share >= THRESHOLD) & sea, np.ones((3, 3)))
    largest = np.bincount(patches[patches > 0]).argmax()
    return np.where((patches == 0) | (patches == largest), share, 0)


def present_share(data_dir: Path, lock: SourceLock) -> tuple[np.ndarray, np.ndarray]:
    """The share of years with ice, and where the source has land, on the atlas's grid."""
    share, land = np.zeros(SHAPE, np.float32), np.zeros(SHAPE, bool)
    for hemisphere in sea_ice_index.MONTHS:
        years = [sea_ice_index.read_extent(raw_path(data_dir, lock.get(sea_ice_index.file_name(hemisphere, year)).sha256))
                 for year in sea_ice_index.YEARS]
        codes, (_, transform, crs) = np.stack([y[0] for y in years]), years[0]
        known = codes <= sea_ice_index.ICE
        sea = known.any(axis=0)
        mean = (codes == sea_ice_index.ICE).sum(axis=0) / np.maximum(known.sum(axis=0), 1)
        if hemisphere == "N":
            mean = main_pack(mean, sea)
        half = slice(0, SHAPE[0] // 2) if hemisphere == "N" else slice(SHAPE[0] // 2, None)
        for source, target, how in (
            (fill_land(mean.astype(np.float32), sea), share, Resampling.bilinear),
            ((~sea).astype(np.float32), land, Resampling.nearest),
        ):
            out = np.zeros(SHAPE, np.float32)
            reproject(source, out, src_transform=transform, src_crs=crs, dst_transform=TRANSFORM, dst_crs="EPSG:4326",
                      resampling=how, init_dest_nodata=False)
            target[half] = out[half]
    return share, land


def glacial_share(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """The share of each cell under ice, and where the source has land, on the atlas's grid."""
    north, south = glomap.read_month(path, 8), glomap.read_month(path, 2)
    upper = north.lat[:, None] > 0
    share = interpolate_to_grid(np.where(upper, north.fraction, south.fraction), north.lat, north.lon, SHAPE)
    land = np.roll(~np.where(upper, north.sea, south.sea)[::-1], 180, axis=1)
    return round_cells(share), np.kron(land, np.ones((4, 4), bool))


def round_cells(share: np.ndarray) -> np.ndarray:
    """Round GLOMAP's cells: bilinear alone leaves their edges as steps where the fraction goes from none to all in one cell.

    The Gaussian is as wide in kilometres east to west as north to south, so it reaches across more cells near the poles.
    """
    share = ndimage.gaussian_filter1d(share, ROUND_CELLS, axis=0, mode="nearest")
    lat = 90 - (np.arange(SHAPE[0]) + 0.5) * 180 / SHAPE[0]
    across = np.minimum(ROUND_CELLS / np.cos(np.radians(lat)), SHAPE[1] / 8)
    return np.stack([ndimage.gaussian_filter1d(row, sigma, mode="wrap") for row, sigma in zip(share, across, strict=True)])


def write_snapshot(out: Path, name: str, share: np.ndarray, land: np.ndarray, tags: dict[str, str]) -> dict[str, str]:
    ice = share >= THRESHOLD
    tags = tags | {"classes": ", ".join(f"{c.value} {c.label}" for c in VALUE_CLASSES)}
    # Blue says where the source itself has sea, for a map without terrain.
    write_grid(out / PRODUCT_ID / f"{name}.webp", (share - THRESHOLD) * SCALE, (~land).astype(np.uint8))
    write_cog(out / PRODUCT_ID / f"{name}.tif", np.where(land, LAND, ice).astype(np.uint8), TRANSFORM, tags)
    return {"grid": f"{PRODUCT_ID}/{name}.webp", "values": f"{PRODUCT_ID}/{name}.tif"}


def derive(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    old = get_source(glomap.SOURCE_ID)
    old_lock = load_lock(SOURCES_DIR, old.id)
    if old_lock is None:
        raise RuntimeError(f"run atlas fetch {old.id} first")
    root = data_dir / "web" / release
    epoch = old.conversion_epoch()
    glacial = write_snapshot(root, "glacial", *glacial_share(raw_path(data_dir, old_lock.get(glomap.FILE).sha256)),
                             {"source_id": old.id})
    present = write_snapshot(root, "present", *present_share(data_dir, lock), {"source_id": record.id})
    common = product_common([record, old], "Sea Ice Index and GLOMAP", PRODUCT_ID, ATTRIBUTION, resolution_m(1))
    return publish(root, [Product(
        id=PRODUCT_ID, layer="sea_ice", method=METHOD,
        legend=(LegendEntry(label="Sea ice all year", colour=SEA_ICE_COLOUR),),
        values=Values(quantity="surface_class", classes=VALUE_CLASSES),
        snapshots=(
            Snapshot(year=bp_to_astronomical(glomap.AGE_KA, epoch=epoch, unit="ka"), original_date="23 to 19", original_unit="ka BP", **glacial),
            Snapshot(year=1995, original_date="1981 to 2010", original_unit="CE", **present),
        ),
        **common | {"epoch": epoch, "epoch_assumed": False, "uncertainty": Uncertainty(state="qualitative", text=UNCERTAINTY)},
    )])


STEPS = {"sea-ice": derive}
