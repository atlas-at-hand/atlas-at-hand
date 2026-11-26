"""Derivations: turn fetched source files into atlas products.

Each derivation reads originals from the raw store, writes archival rasters to
<data>/derived/ and display assets plus product metadata to <data>/web/<release>/.
"""

from __future__ import annotations

import math
from pathlib import Path

from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, build_catalogue, write_product
from atlas.chronology import bp_to_astronomical
from atlas.fetch import SourceLock, raw_path
from atlas.importers import ice6g_c
from atlas.sources import Assumed, SourceRecord, Unknown, publication_blockers
from atlas.surface import (
    FLOATING_ICE_COLOUR,
    GROUNDED_ICE_COLOUR,
    LAND_COLOUR,
    classify,
    to_north_up,
    write_cog,
    write_display_images,
)

EARTH_MEAN_RADIUS_M = 6_371_008.8
ICE6G_ATTRIBUTION = "ICE-6G_C (VM5a): Argus et al. 2014; Peltier, Argus and Drummond 2015"
ICE6G_PLACEMENT = (
    "Shown at the native 10-arc-minute grid. Longitude values are placed as cell west edges and "
    "latitude values as cell centres, as the file coordinates suggest. The registration is "
    "undocumented, so positions are uncertain by up to half a cell (5 arc-minutes)."
)


def derive_ice6g_surface(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    """Coastline and ice products, one snapshot per ICE-6G_C slice."""
    epoch = record.conversion_epoch()
    release_dir = data_dir / "web" / release
    snapshots_land, snapshots_ice = [], []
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
        land_image = f"{record.id}/{label}ka/land.png"
        ice_image = f"{record.id}/{label}ka/ice.png"
        write_display_images(classes, release_dir / land_image, release_dir / ice_image)
        snapshots_land.append(Snapshot(year=year, original_date=label, original_unit="ka BP", image=land_image))
        snapshots_ice.append(Snapshot(year=year, original_date=label, original_unit="ka BP", image=ice_image))
        print(f"derived {file.name} -> {year}")

    common = {
        "reconstruction": "ICE-6G_C (VM5a)",
        "source_id": record.id,
        "evidence_class": "reconstruction",
        "spatial_resolution_m": round(EARTH_MEAN_RADIUS_M * math.radians(1 / 6)),
        "uncertainty": Uncertainty(state="unknown"),
        "epoch": epoch,
        "epoch_assumed": isinstance(record.bp_epoch, Assumed),
        "attribution": ICE6G_ATTRIBUTION,
        "citation": record.citation if not isinstance(record.citation, Unknown) else ICE6G_ATTRIBUTION,
        "publishable": not publication_blockers(record),
        "rectangle": (-180.0, -90.0, 180.0, 90.0),
    }
    products = [
        Product(
            id=f"{record.id}.land",
            layer="coastline",
            method=(
                "Land where the provider's land fraction sftlf is 100, which matches Topo above "
                "the contemporaneous sea level in every cell. Ice-covered land counts as land; "
                f"floating ice does not. {ICE6G_PLACEMENT}"
            ),
            legend=(LegendEntry(label="Land", colour=LAND_COLOUR),),
            snapshots=tuple(snapshots_land),
            **common,
        ),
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
            **common,
        ),
    ]
    for product in products:
        write_product(release_dir, product)
    build_catalogue(release_dir)
    return products


DERIVATIONS = {ice6g_c.SOURCE_ID: derive_ice6g_surface}
