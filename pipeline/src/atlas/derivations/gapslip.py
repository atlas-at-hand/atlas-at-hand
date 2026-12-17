"""Sea-level observations (GAPSLIP, and others through write_set) and their residuals against each reconstruction.

Relative sea level (RSL) at a site is the sea level of a past date measured from
the site's present sea level. A model gives it as -(B(t) - B(0)), where B is the
height of the solid surface (ground or sea floor, never ice) above the slice's
own sea level. Using the ice surface instead puts kilometres of ice into sites
near former ice margins.
Model values are interpolated bilinearly in space and linearly in time between
the model's slices. That interpolation is the atlas's, so every residual is a
derived estimate, while the observations themselves are observations.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from atlas.catalogue import ObservationSet, ResidualSummary, build_catalogue, write_observations
from atlas.chronology import bp_to_astronomical
from atlas.derivations import glac1d as glac1d_derivation
from atlas.derivations import ice6g as ice6g_derivation
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import gapslip, glac1d, ice6g_c, ice6g_c_1deg
from atlas.paths import SOURCES_DIR
from atlas.regrid import bilinear_periodic, bilinear_points
from atlas.sources import SourceRecord, get_source, publication_blockers
from atlas.surface import SurfaceClass, classify
from atlas.terrain import west_edges_to_centres

# The year GAPSLIP's radiocarbon ages count from. Records dated another way assume it.
EPOCH = 1950
# The models start at 26 ka. Older observations get no residual.
TYPES = {gapslip.INDEX_POINT: "index", gapslip.MARINE_LIMITING: "marine_limiting",
         gapslip.TERRESTRIAL_LIMITING: "terrestrial_limiting"}
ATTRIBUTION = "GAPSLIP V2.1, Gowan 2023 (CC BY-SA 4.0), changed"
LICENCE = "CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/"
CHANGES = (
    "Changed by Atlas at hand: only local records, without the global proxy estimates and without the records "
    "from non-commercial data sets (Baranskaya et al. 2018 and Mann et al. 2019, SEAMIS); 1950 assumed as "
    "present for ages not from radiocarbon."
)
# How every observation set is compared with the reconstructions. model_series names them.
COMPARISON = (
    "Each record's model sea level comes from the reconstruction's change in the height of the "
    "solid surface since present at the site: ICE-6G_C Topo minus its 1-degree ice thickness under "
    "grounded ice, and GLAC-1D HDC minus HGLOBH under grounded ice. GLAC-1D gives no sea floor under "
    "ice shelves, so records there get no GLAC-1D value. Values are interpolated bilinearly in space "
    "and linearly in time between slices. At "
    "an index point the residual is model minus observed. A marine-limiting point says sea level was "
    "at least the lower bound, and a terrestrial-limiting point says it was at most the upper bound. "
    "Records whose surrounding model cells hold ice at that date are flagged and left out of the "
    "summary figures, because the models' ice margins are too coarse for coastal records there."
)
METHOD = (
    "GAPSLIP V2.1 geological records (the global proxy estimates are left out, and so are the records from "
    "Baranskaya et al. 2018 and Mann et al. 2019, which were deposited under a non-commercial licence), as "
    "calibrated by the provider: ages are the midpoint and half-width of the 2-sigma calibrated range, in "
    "years before 1950, and sea level is metres relative to present, with 2-sigma bounds. The provider states "
    "1950 for radiocarbon ages; for other dating methods the epoch is undocumented, so the atlas assumes "
    "1950 and marks each such record as assumed. " + COMPARISON + " Positions were not harmonized to one "
    "datum, and some were estimated from maps."
)


@dataclass(frozen=True)
class ModelSeries:
    """A reconstruction's height change since present, per slice, on its own grid."""

    reconstruction: str
    reconstruction_id: str
    ages_ka: np.ndarray  # ascending
    delta: np.ndarray  # (slice, lat, lon), B(t) - B(0); NaN where unknown
    lat: np.ndarray
    lon: np.ndarray
    # (slice, lat, lon), 1 where the model has ice. None in tests without ice.
    ice: np.ndarray | None = None

    def _bracket(self, age_ka: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        index = np.clip(np.searchsorted(self.ages_ka, age_ka) - 1, 0, len(self.ages_ka) - 2)
        weight = (age_ka - self.ages_ka[index]) / (self.ages_ka[index + 1] - self.ages_ka[index])
        return index, weight

    def rsl(self, age_ka: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """Model RSL at each point and age. NaN outside the model's time range."""
        at_points = -bilinear_points(self.delta, self.lat, self.lon, lat, lon)  # (slice, point)
        index, weight = self._bracket(age_ka)
        points = np.arange(len(age_ka))
        value = at_points[index, points] * (1 - weight) + at_points[index + 1, points] * weight
        outside = (age_ka < self.ages_ka[0]) | (age_ka > self.ages_ka[-1])
        return np.where(outside, np.nan, value)

    def near_ice(self, age_ka: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """True where a model cell used for the point holds ice in either bracketing slice.

        There the model's ice margin is too coarse for a coastal record, which
        must have been ice-free, so its residual says little about sea level.
        """
        if self.ice is None:
            return np.zeros(len(age_ka), dtype=bool)
        index, _ = self._bracket(age_ka)
        points = np.arange(len(age_ka))
        # Any ice in the four surrounding cells gives a positive interpolated value.
        at_points = bilinear_points(self.ice, self.lat, self.lon, lat, lon)
        return (at_points[index, points] > 0) | (at_points[index + 1, points] > 0)


def ice6g_series(data_dir: Path) -> ModelSeries:
    """Solid-surface height on the 10-minute grid: Topo, minus the 1-degree thickness under grounded ice."""
    ten = {ice6g_c.slice_age(f.name): f for f in load_lock(SOURCES_DIR, ice6g_c.SOURCE_ID).files}
    one = {ice6g_c_1deg.slice_age(f.name): f for f in load_lock(SOURCES_DIR, ice6g_c_1deg.SOURCE_ID).files}
    ages, beds, ices = sorted(ten), [], []
    for age in ages:
        fine = ice6g_c.read_slice(raw_path(data_dir, ten[age].sha256))
        coarse = ice6g_c_1deg.read_slice(raw_path(data_dir, one[age].sha256))
        lon = west_edges_to_centres(fine.lon)
        thickness = bilinear_periodic(coarse.stgit, coarse.lat, coarse.lon, fine.lat, lon)
        grounded = classify(fine.sftlf, fine.sftgif) == SurfaceClass.GROUNDED_ICE
        beds.append(fine.topo - np.where(grounded, thickness, 0))
        ices.append((fine.sftgif == 100).astype(np.float32))
    bed = np.stack(beds)
    return ModelSeries(ice6g_derivation.RECONSTRUCTION, ice6g_derivation.RECONSTRUCTION_ID,
                       np.array(ages), bed - bed[0], fine.lat, lon, np.stack(ices))


def glac1d_series(data_dir: Path) -> ModelSeries:
    """Solid-surface height: HDC, minus HGLOBH under grounded ice, unknown under floating ice."""
    lock = load_lock(SOURCES_DIR, glac1d.SOURCE_ID)
    path = raw_path(data_dir, lock.get(glac1d.TOPO_FILE).sha256)
    thickness_path = raw_path(data_dir, lock.get(glac1d.THICKNESS_FILE).sha256)
    order = sorted(enumerate(glac1d.ages(path)), key=lambda pair: pair[1])
    beds, ices = [], []
    for index, _ in order:
        data = glac1d.read_slice(path, index)
        hglobh, _ = glac1d.read_thickness(thickness_path, index)
        # 2 x 2 block mean onto the topography grid, then back to the file's
        # south-to-north rows starting at 0 degrees east.
        coarse = hglobh.reshape(360, 2, 360, 2).mean(axis=(1, 3))
        thickness = np.roll(coarse[::-1], 180, axis=1)
        classes = glac1d_derivation.classify(data)
        bed = np.where(classes == SurfaceClass.GROUNDED_ICE, data.hdc - thickness, data.hdc)
        beds.append(np.where(classes == SurfaceClass.FLOATING_ICE, np.nan, bed))
        ices.append(np.isin(classes, (SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE)).astype(np.float32))
    bed = np.stack(beds)
    return ModelSeries(glac1d_derivation.RECONSTRUCTION, glac1d_derivation.RECONSTRUCTION_ID,
                       np.array([a for _, a in order]), bed - bed[0], data.lat, data.lon, np.stack(ices))


def judge(kind: str, rsl: float, upper: float, lower: float, model: float, near_ice: bool = False) -> dict:
    """Residual and verdict for one record and one model value."""
    if math.isnan(model):
        return {"rsl": None, "residual": None, "consistent": None, "near_ice": near_ice}
    if kind == "index":
        consistent = rsl - lower <= model <= rsl + upper
        residual = round(model - rsl, 2)
    elif kind == "marine_limiting":
        consistent, residual = model >= rsl - lower, None
    else:
        consistent, residual = model <= rsl + upper, None
    return {"rsl": round(model, 2), "residual": residual, "consistent": consistent, "near_ice": near_ice}


def summarise(series: ModelSeries, features: list[dict]) -> ResidualSummary:
    index = [f["properties"]["models"][series.reconstruction_id] for f in features
             if f["properties"]["type"] == "index"]
    # Only records the model covers count. A record with no model value was never in the figures.
    near_ice = sum(1 for f in features
                   if f["properties"]["models"][series.reconstruction_id]["near_ice"]
                   and f["properties"]["models"][series.reconstruction_id]["rsl"] is not None)
    index = [m for m in index if m["residual"] is not None and not m["near_ice"]]
    limiting = [f["properties"]["models"][series.reconstruction_id] for f in features
                if f["properties"]["type"] != "index"]
    limiting = [m for m in limiting if m["consistent"] is not None and not m["near_ice"]]
    residuals = np.array([m["residual"] for m in index])
    return ResidualSummary(
        reconstruction=series.reconstruction,
        reconstruction_id=series.reconstruction_id,
        index_points=len(index),
        rms_m=round(float(np.sqrt(np.mean(residuals**2))), 1) if len(index) else None,
        median_abs_m=round(float(np.median(np.abs(residuals))), 1) if len(index) else None,
        near_ice=near_ice,
        within_band=round(sum(m["consistent"] for m in index) / len(index), 3) if index else None,
        limiting_points=len(limiting),
        limiting_consistent=round(sum(m["consistent"] for m in limiting) / len(limiting), 3) if limiting else None,
    )


def model_series(data_dir: Path) -> list[ModelSeries]:
    """The reconstructions every observation set is compared with."""
    return [ice6g_series(data_dir), glac1d_series(data_dir)]


# The source records behind model_series. A residual is derived from them too.
MODEL_SOURCES = (ice6g_c.SOURCE_ID, ice6g_c_1deg.SOURCE_ID, glac1d.SOURCE_ID)


@dataclass(frozen=True)
class Record:
    """One dated observation, in the form every observation set shares."""

    lat: float
    lon: float
    # Years before the epoch, the middle of the 2-sigma range, and its half-width.
    age_bp: float
    age_uncertainty: float
    kind: str  # a value of TYPES
    rsl: float
    # Positive offsets from rsl to its 2-sigma bounds.
    rsl_upper: float
    rsl_lower: float
    # The rest of the feature's properties: id, sample_code, region, location,
    # dating_method and epoch_assumed.
    properties: dict


def publishable(record: SourceRecord) -> bool:
    """True when the observations' source and every model compared with them allow publishing."""
    return not publication_blockers(record) and not any(
        publication_blockers(get_source(source_id)) for source_id in MODEL_SOURCES)


def write_set(record: SourceRecord, records: list[Record], series: list[ModelSeries], data_dir: Path,
              release: str, *, method: str, attribution: str, licence: str, changes: str) -> ObservationSet:
    """Compare the records with each model and write their GeoJSON and catalogue entry.

    Records older than the models reach are left out, since they get no residual.
    `changes` says what the atlas changed in the source; the age limit and the models are added here.
    """
    max_age = max(float(s.ages_ka[-1]) for s in series) * 1000
    changes += (f" Only records up to {max_age:,.0f} years old are kept, as far back as the reconstructions reach. "
                f"The sea level that {' and '.join(s.reconstruction for s in series)} give at each record is added, "
                "with the difference.")
    records = [r for r in records if r.age_bp <= max_age]
    lat = np.array([r.lat for r in records])
    lon = np.array([r.lon for r in records])
    ages_ka = np.array([r.age_bp / 1000 for r in records])
    model_values = {s.reconstruction_id: s.rsl(ages_ka, lat, lon) for s in series}
    near_ice = {s.reconstruction_id: s.near_ice(ages_ka, lat, lon) for s in series}

    features = []
    for i, r in enumerate(records):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(r.lon, 4), round(r.lat, 4)]},
            "properties": {
                **r.properties,
                "age_bp": round(r.age_bp),
                "age_uncertainty": round(r.age_uncertainty),
                "year": bp_to_astronomical(round(r.age_bp), epoch=EPOCH),
                "type": r.kind,
                "rsl": r.rsl,
                "rsl_upper": r.rsl_upper,
                "rsl_lower": r.rsl_lower,
                "models": {s.reconstruction_id: judge(r.kind, r.rsl, r.rsl_upper, r.rsl_lower,
                                                      float(model_values[s.reconstruction_id][i]),
                                                      bool(near_ice[s.reconstruction_id][i]))
                           for s in series},
            },
        })

    citation = record.citation if isinstance(record.citation, str) else record.name
    release_root = data_dir / "web" / release
    path = f"{record.id}/observations.geojson"
    (release_root / record.id).mkdir(parents=True, exist_ok=True)
    # The file is what a visitor can save, so it carries its own credit and terms.
    collection = {"type": "FeatureCollection", "attribution": attribution, "citation": citation,
                  "licence": licence, "changes": changes, "features": features}
    (release_root / path).write_text(json.dumps(collection, separators=(",", ":")))
    observations = ObservationSet(
        id=f"{record.id}.rsl",
        layer="coastline",
        title="Relative sea-level observations",
        source_id=record.id,
        method=method,
        epoch=EPOCH,
        epoch_assumed=any(f["properties"]["epoch_assumed"] for f in features),
        attribution=attribution,
        citation=citation,
        licence=licence,
        publishable=publishable(record),
        path=path,
        count=len(features),
        summaries=tuple(summarise(s, features) for s in series),
    )
    write_observations(release_root, observations)
    build_catalogue(release_root)
    return observations


def published_rows(zip_path: Path) -> list[tuple[int, gapslip.CalibratedRow]]:
    """GAPSLIP's local records that may be published, each with its number in the archive.

    The number counts the rows outside the proxy folder, withheld ones included,
    so a record keeps its id when the list of withheld sets changes.
    """
    rows = [r for r in gapslip.read_calibrated(zip_path) if r.region != gapslip.PROXY_REGION]
    return [(number, row) for number, row in enumerate(rows) if gapslip.withheld(row) is None]


def derive_residuals(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[ObservationSet]:
    zip_path = raw_path(data_dir, lock.get(gapslip.ZIP_NAME).sha256)
    methods = gapslip.read_dating_methods(zip_path)
    records = []
    for number, row in published_rows(zip_path):
        v = row.values
        method = methods.get((row.member, v["sample_code"].strip()))
        records.append(Record(
            lat=float(v["latitude"]), lon=float(v["longitude"]),
            age_bp=float(v["median_age"]), age_uncertainty=float(v["age_uncertainty"]),
            kind=TYPES[int(float(v["indicator_type"]))],
            rsl=float(v["rsl"]), rsl_upper=float(v["rsl_upper"]), rsl_lower=float(v["rsl_lower"]),
            properties={
                # Sample codes repeat, so the id is the row's place in the archive.
                "id": f"{record.id}:{number}",
                "sample_code": v["sample_code"],
                "region": row.region,
                "location": row.location,
                "dating_method": method,
                # Only calibrated radiocarbon ages document 1950. Other methods keep their
                # publication's unstated epoch, so 1950 is an assumption for them.
                "epoch_assumed": method != gapslip.RADIOCARBON,
            },
        ))
    return [write_set(record, records, model_series(data_dir), data_dir, release, method=METHOD,
                      attribution=ATTRIBUTION, licence=LICENCE, changes=CHANGES)]


STEPS = {"residuals": derive_residuals}
