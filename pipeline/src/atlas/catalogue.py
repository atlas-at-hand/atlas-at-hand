"""The raster catalogue the web app reads: products, their provenance and snapshots.

Each derivation writes one JSON file per product into <web>/<release>/products/,
and build_catalogue joins them into <web>/<release>/catalogue.json. web/src/data/
catalogue.ts mirrors these types.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Layer = Literal["terrain", "sea_ice", "coastline", "ice", "inland_water", "biome", "landscape_change", "states", "peoples", "roads", "routes", "wars", "happenings", "names", "cities"]

# Variants per layer, default first. web/src/state/mapState.ts mirrors this.
VARIANTS: dict[str, tuple[str, ...]] = {
    "terrain": ("surface", "bedrock"),
    "ice": ("extent", "thickness"),
}


class Snapshot(_Strict):
    # Astronomical year.
    year: int
    original_date: str
    original_unit: str
    # Paths relative to the release directory.
    # Numbers for the renderer as a lossless WebP (atlas.grids): the change in
    # height since present, the ice thickness or the share of sea ice, and the surface class in blue.
    # For the landscape it is the change in red, green and blue, with 128 for none.
    grid: str
    # For the landscape: what grew where the picture shows later farmland, its opacity how much of the picture it replaces.
    wild: str | None = None
    # For the landscape: how far the picture's opacity falls short of full where the water of a reservoir of the date
    # begins, and where it is whole. None on dates before the first dams.
    dams: tuple[float, float] | None = None
    # A Cloud Optimized GeoTIFF with the snapshot's values, for inspecting a point.
    values: str | None = None
    # A raster of surface classes, for products that need it besides `values`.
    classes: str | None = None


class LegendEntry(_Strict):
    label: str
    colour: str = Field(pattern=r"^#[0-9a-f]{6}$")


class ValueClass(_Strict):
    value: int
    label: str


class Values(_Strict):
    """What a product's value rasters hold."""

    quantity: Literal["elevation", "surface_class", "thickness"]
    units: str | None = None
    # Labels for categorical rasters.
    classes: tuple[ValueClass, ...] = ()
    # Rasters of the modern base the anomaly method started from, so the inspector
    # can split a value into base plus the reconstruction's change. The first one
    # with a value at a point holds.
    base: tuple[str, ...] = ()
    # True when the snapshots hold only the change, on the model's own grid. The value
    # is then the base plus the change, interpolated bilinearly between cell centres.
    # For surface classes it is 1 (land) where that sum is above 0, and 0 (sea) elsewhere.
    change: bool = False


class Uncertainty(_Strict):
    state: Literal["quantified", "qualitative", "unknown"]
    text: str | None = None


class Product(_Strict):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    layer: Layer
    # A layer can have several variants, for example terrain as the top surface
    # or as bedrock beneath the ice. The first variant listed for a layer in
    # VARIANTS is the default.
    variant: str = "default"
    reconstruction: str
    reconstruction_id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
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
    values: Values | None = None
    # The modern terrain to add the grid to (atlas.terrain_tiles),
    # the colour ramp as metres and colour (two stops at 0 split sea from land), and
    # whether floating ice counts as sea, for models that give the top of the ice shelf.
    terrain: str | None = None
    # Index of the satellite picture to add the grid to (atlas.derivations.landscape).
    picture: str | None = None
    ramp: tuple[tuple[float, str], ...] = ()
    floating_is_sea: bool = False
    snapshots: tuple[Snapshot, ...]

    @model_validator(mode="after")
    def _valid_variant(self) -> "Product":
        _check_variant(self)
        return self


class ResidualSummary(_Strict):
    """How well one reconstruction matches an observation set."""

    reconstruction: str
    reconstruction_id: str
    # Counts and figures leave out records next to the model's ice.
    index_points: int
    # Root mean square of model minus observed sea level at index points, in metres.
    rms_m: float | None
    # Median absolute residual at index points, in metres. Outliers move it less.
    median_abs_m: float | None
    # Share of index points whose model value falls inside the observed band.
    within_band: float | None
    limiting_points: int
    # Share of limiting points the model does not contradict.
    limiting_consistent: float | None
    # Records next to the model's ice, flagged and left out of the figures above.
    near_ice: int


class ObservationSet(_Strict):
    """Dated point observations, stored as GeoJSON, with residuals per reconstruction."""

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    layer: Layer
    title: str
    source_id: str
    evidence_class: Literal["observation"] = "observation"
    method: str
    epoch: int
    # True when any record's epoch is assumed. Each record carries its own flag.
    epoch_assumed: bool
    attribution: str
    citation: str
    # The terms the GeoJSON is published under, with a link. None in releases made before it was recorded.
    licence: str | None = None
    publishable: bool
    # GeoJSON FeatureCollection, relative to the release directory.
    path: str
    count: int
    summaries: tuple[ResidualSummary, ...]


class VectorSet(_Strict):
    """Areas and lines that stay put, with the dates that change how they look.

    The index and the files it names are described in atlas.derivations.world_at_war.
    """

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    layer: Layer
    title: str
    source_id: str
    evidence_class: Literal["observation", "reconstruction", "derived_estimate"]
    method: str
    uncertainty: Uncertainty
    attribution: str
    citation: str
    publishable: bool
    # The astronomical year the data begins. Before it the layer is unmapped.
    first_year: int
    # The last year it covers. None runs to today.
    last_year: int | None = None
    legend: tuple[LegendEntry, ...]
    # Relative to the release directory.
    index: str


def _check_variant(product: "Product") -> None:
    allowed = VARIANTS.get(product.layer, ("default",))
    if product.variant not in allowed:
        raise ValueError(f"{product.layer} variant must be one of {', '.join(allowed)}")


class Catalogue(_Strict):
    release: str
    generated_at: dt.datetime
    products: tuple[Product, ...]
    observations: tuple[ObservationSet, ...] = ()
    vectors: tuple[VectorSet, ...] = ()


def write_product(release_dir: Path, product: Product) -> None:
    path = release_dir / "products" / f"{product.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    snapshots = tuple(sorted(product.snapshots, key=lambda s: s.year))
    path.write_text(product.model_copy(update={"snapshots": snapshots}).model_dump_json(indent=2) + "\n")


# Reconstructions in order of preference. The web app shows the first one that
# has a layer unless the user picks another. ICE-7G_NA is the baseline because
# it has the most products; unlisted reconstructions come after, by id.
RECONSTRUCTION_ORDER = ("ice-7g_na", "paleomist")


def _product_order(product: "Product") -> tuple[int, str]:
    rank = RECONSTRUCTION_ORDER.index(product.reconstruction_id) if product.reconstruction_id in RECONSTRUCTION_ORDER else len(RECONSTRUCTION_ORDER)
    return rank, product.id


def write_observations(release_dir: Path, observations: ObservationSet) -> None:
    path = release_dir / "observations" / f"{observations.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(observations.model_dump_json(indent=2) + "\n")


def write_vectors(release_dir: Path, vectors: VectorSet) -> None:
    path = release_dir / "vectors" / f"{vectors.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(vectors.model_dump_json(indent=2) + "\n")


def build_catalogue(release_dir: Path) -> Catalogue:
    products = tuple(sorted(
        (Product.model_validate_json(path.read_text()) for path in (release_dir / "products").glob("*.json")),
        key=_product_order,
    ))
    observations = tuple(
        ObservationSet.model_validate_json(path.read_text())
        for path in sorted((release_dir / "observations").glob("*.json"))
    )
    vectors = tuple(
        VectorSet.model_validate_json(path.read_text())
        for path in sorted((release_dir / "vectors").glob("*.json"))
    )
    catalogue = Catalogue(
        release=release_dir.name,
        generated_at=dt.datetime.now(dt.UTC).replace(microsecond=0),
        products=products,
        observations=observations,
        vectors=vectors,
    )
    (release_dir / "catalogue.json").write_text(catalogue.model_dump_json(indent=2) + "\n")
    return catalogue
