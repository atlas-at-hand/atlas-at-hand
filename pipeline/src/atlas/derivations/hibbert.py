"""Hibbert et al. (2018) sea-level markers, compared with the reconstructions like GAPSLIP's.

The database spans the Last Glacial Maximum to today and is strongest far from the
ice sheets, where GAPSLIP is thin. Markers the authors rejected are left out, and so
are markers GAPSLIP already holds, so the map lists no sample twice.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from atlas.catalogue import ObservationSet
from atlas.derivations import gapslip as gapslip_derivation
from atlas.derivations.gapslip import Record, write_set
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import gapslip, hibbert2018
from atlas.importers.hibbert2018 import Marker
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord

ATTRIBUTION = "Hibbert et al. 2018 (CC BY 4.0), changed"
# The source allows CC BY 4.0. The atlas's own products are CC BY-SA 4.0, which CC BY 4.0 lets an adapter apply.
LICENCE = "CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/, adapted from CC BY 4.0 data"
CHANGES = (
    "Changed by Atlas at hand: markers the authors rejected, markers without a sea level and markers GAPSLIP "
    "V2.1 already holds are left out; limiting markers are written as one-sided bounds; 1950 assumed as "
    "present for ages from amino acids or luminescence."
)
METHOD = (
    "Sea-level markers of Hibbert et al. (2018): corals, mangroves, salt marsh, shells and other dated material "
    "from 40 places, with ages recalculated by the authors (radiocarbon with Marine13, IntCal13 or SHCal13, "
    "U-series with the decay constants of Cheng et al. 2013), in years before 1950. A marker with a probabilistic "
    "relative sea level (PRSL) is an index point: sea level is the median and the bounds are the 2-sigma-like "
    "range of the authors' probability calculation, which includes uplift or subsidence and the depth range of "
    "the coral or sediment. A limiting marker says only that sea level was above or below a height. Markers the "
    "authors rejected for their age or their sea level are left out, and so are those whose lab code or place, "
    "age and sea level match a GAPSLIP V2.1 record. " + gapslip_derivation.COMPARISON + " About half of the "
    "positions were estimated by the authors from maps."
)

# A marker matches a GAPSLIP record with the same lab code within this distance, or,
# without a usable code, one this close in place, age and sea level.
CODE_KM = 500.0
NEAR_KM = 30.0
NEAR_YEARS = 150.0
NEAR_METRES = 1.0


def code(text: str) -> str:
    """A lab code without case, punctuation or GAPSLIP's suffix for repeated rows ("_1")."""
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"_\d+\s*$", "", text.strip()).upper())


def usable(key: str) -> bool:
    """A code with letters and digits, such as ANU2473. Bare numbers repeat between studies."""
    return len(key) >= 4 and bool(re.search(r"\d", key)) and bool(re.search(r"[A-Z]", key))


def km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    rad = math.pi / 180
    h = (math.sin((lat2 - lat1) * rad / 2) ** 2
         + math.cos(lat1 * rad) * math.cos(lat2 * rad) * math.sin((lon2 - lon1) * rad / 2) ** 2)
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(h)))


def record_of(marker: Marker, source_id: str) -> Record | None:
    """The marker as an observation, or None when it gives no sea level or no age."""
    if marker.age_ka is None or marker.age_uncertainty_ka is None:
        return None
    if marker.prsl is not None:
        kind, rsl, upper, lower = "index", marker.prsl, marker.prsl_high - marker.prsl, marker.prsl - marker.prsl_low
    elif marker.limit_lower is not None and marker.limit_upper is None:
        # Sea level was above this height, as a marine-limiting point says.
        kind, rsl, upper, lower = "marine_limiting", marker.limit_lower, 0.0, 0.0
    elif marker.limit_upper is not None and marker.limit_lower is None:
        kind, rsl, upper, lower = "terrestrial_limiting", marker.limit_upper, 0.0, 0.0
    else:
        return None
    return Record(
        lat=marker.lat, lon=marker.lon,
        age_bp=marker.age_ka * 1000, age_uncertainty=marker.age_uncertainty_ka * 1000,
        kind=kind, rsl=round(rsl, 2), rsl_upper=round(upper, 2), rsl_lower=round(lower, 2),
        properties={
            "id": f"{source_id}:{marker.id}",
            "sample_code": marker.analysis_id,
            "region": marker.location,
            "location": marker.site,
            "dating_method": marker.dating_method,
            "epoch_assumed": marker.dating_method not in hibbert2018.RECALCULATED,
        },
    )


def duplicates(records: dict[str, tuple[Marker, Record]], rows: list[gapslip.CalibratedRow]) -> set[str]:
    """Ids of the markers that GAPSLIP already holds."""
    by_code: dict[str, list[gapslip.CalibratedRow]] = {}
    for row in rows:
        by_code.setdefault(code(row.values["sample_code"]), []).append(row)
    places = [(float(r.values["latitude"]), float(r.values["longitude"]), float(r.values["median_age"]),
               float(r.values["rsl"])) for r in rows]
    found = set()
    for key, (marker, record) in records.items():
        keys = {code(marker.analysis_id), code(marker.radiocarbon_code)}
        if any(km(marker.lat, marker.lon, float(r.values["latitude"]), float(r.values["longitude"])) < CODE_KM
               for k in keys if usable(k) for r in by_code.get(k, [])):
            found.add(key)
        elif any(abs(age - record.age_bp) < NEAR_YEARS and abs(rsl - record.rsl) < NEAR_METRES
                 and km(marker.lat, marker.lon, lat, lon) < NEAR_KM for lat, lon, age, rsl in places):
            found.add(key)
    return found


def derive_residuals(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[ObservationSet]:
    markers = hibbert2018.read_markers(raw_path(data_dir, lock.get(hibbert2018.FILE).sha256))
    records = {}
    for marker in markers:
        if marker.rejected:
            continue
        observation = record_of(marker, record.id)
        if observation is not None:
            records[observation.properties["id"]] = (marker, observation)
    gapslip_lock = load_lock(SOURCES_DIR, gapslip.SOURCE_ID)
    if gapslip_lock is None:
        raise FileNotFoundError(f"fetch {gapslip.SOURCE_ID} first: its records are needed to find duplicates")
    zip_path = raw_path(data_dir, gapslip_lock.get(gapslip.ZIP_NAME).sha256)
    shared = duplicates(records, [row for _, row in gapslip_derivation.published_rows(zip_path)])
    kept = [observation for key, (_, observation) in records.items() if key not in shared]
    print(f"{len(markers)} markers, {len(records)} with a sea level and not rejected, {len(shared)} already in GAPSLIP")
    return [write_set(record, kept, gapslip_derivation.model_series(data_dir), data_dir, release, method=METHOD,
                      attribution=ATTRIBUTION, licence=LICENCE, changes=CHANGES)]


STEPS = {"residuals": derive_residuals}
