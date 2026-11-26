"""The raster catalogue the web app reads: products, their provenance and snapshots.

Each derivation writes one JSON file per product into <web>/<release>/products/,
and build_catalogue joins them into <web>/<release>/catalogue.json. web/src/data/
catalogue.ts mirrors these types.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Layer = Literal["terrain", "coastline", "ice", "inland_water", "biome", "landscape_change"]


class Snapshot(_Strict):
    # Astronomical year.
    year: int
    original_date: str
    original_unit: str
    # Path relative to the release directory.
    image: str


class LegendEntry(_Strict):
    label: str
    colour: str = Field(pattern=r"^#[0-9a-f]{6}$")


class Uncertainty(_Strict):
    state: Literal["quantified", "qualitative", "unknown"]
    text: str | None = None


class Product(_Strict):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    layer: Layer
    reconstruction: str
    source_id: str
    evidence_class: Literal["observation", "reconstruction", "derived_estimate"]
    method: str
    spatial_resolution_m: float | None
    uncertainty: Uncertainty
    # The CE year the source's BP ages count from, and whether the atlas assumed it.
    epoch: int
    epoch_assumed: bool
    attribution: str
    citation: str
    # False while the source has publication blockers. A release must leave it out.
    publishable: bool
    # West, south, east, north in degrees.
    rectangle: tuple[float, float, float, float]
    legend: tuple[LegendEntry, ...]
    snapshots: tuple[Snapshot, ...]


class Catalogue(_Strict):
    release: str
    generated_at: dt.datetime
    products: tuple[Product, ...]


def write_product(release_dir: Path, product: Product) -> None:
    path = release_dir / "products" / f"{product.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    snapshots = tuple(sorted(product.snapshots, key=lambda s: s.year))
    path.write_text(product.model_copy(update={"snapshots": snapshots}).model_dump_json(indent=2) + "\n")


def build_catalogue(release_dir: Path) -> Catalogue:
    products = tuple(
        Product.model_validate_json(path.read_text())
        for path in sorted((release_dir / "products").glob("*.json"))
    )
    catalogue = Catalogue(
        release=release_dir.name,
        generated_at=dt.datetime.now(dt.UTC).replace(microsecond=0),
        products=products,
    )
    (release_dir / "catalogue.json").write_text(catalogue.model_dump_json(indent=2) + "\n")
    return catalogue
