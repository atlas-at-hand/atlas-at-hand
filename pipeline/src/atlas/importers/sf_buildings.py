"""Every building of San Francisco in 2010 with its height, and the year the assessor gives for its lot (City and County of
San Francisco, DataSF). The outlines are cut along the walls between neighbours. The assessor's rows are lots, among them
the flats of one building, so a third table says which lot of the map each belongs to."""

from __future__ import annotations

import csv
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import shapely

from atlas.fetch import Download, SourceLock, raw_path

SOURCE_ID = "datasf-buildings-2026"
_URL = "https://data.sf.gov/resource"
# Outlines are asked for by their number, this many at a time, up to the last number when the source was reviewed.
PAGE, LAST = 30_000, 177_023
# The newest roll of the assessor when the source was reviewed.
ROLL = 2025


def _ask(name: str, table: str, **query: str) -> Download:
    return Download(name, f"{_URL}/{table}.csv?{urlencode({f'${key}': value for key, value in query.items()})}", None)


def _page(first: int) -> Download:
    return _ask(f"footprints-{first:06}.csv", "ynuv-fyni", select="sf16_bldgid,mblr,hgt_median_m,hgt_maxcm,shape",
                where=f"sf16_bldgid>='201006.{first:07}' AND sf16_bldgid<'201006.{first + PAGE:07}'", order="sf16_bldgid", limit=str(PAGE + 1))


DOWNLOADS = [
    *(_page(first) for first in range(1, LAST + 1, PAGE)),
    _ask("roll.csv", "wv5m-vpq2", select="parcel_number,year_property_built,number_of_stories,use_code", where=f"closed_roll_year={ROLL}", order="row_id", limit="300000"),
    _ask("lots.csv", "acdm-wktn", select="blklot,mapblklot", order="blklot", limit="300000"),
]


@dataclass(frozen=True)
class Row:
    """A building, its outline in longitude and latitude."""

    id: str
    lot: str
    shape: shapely.Geometry
    # The earliest year of its lot on the assessor's roll, or None.
    year: int | None
    # Metres from the ground to the middle of its roof.
    height: float | None


def _rows(lock: SourceLock, data_dir: Path, name: str) -> Iterator[dict[str, str]]:
    with raw_path(data_dir, lock.get(name).sha256).open(newline="") as stream:
        yield from csv.DictReader(stream)


def years(lock: SourceLock, data_dir: Path) -> dict[str, int]:
    """The earliest year on the roll for each lot of the map. A year before 1776 or after the roll is a mistake."""
    mapped = {row["blklot"]: row["mapblklot"] for row in _rows(lock, data_dir, "lots.csv")}
    out: dict[str, int] = {}
    for row in _rows(lock, data_dir, "roll.csv"):
        year = int(row["year_property_built"] or 0)
        if 1776 <= year <= ROLL:
            lot = mapped.get(row["parcel_number"], row["parcel_number"])
            out[lot] = min(year, out.get(lot, year))
    return out


def read(lock: SourceLock, data_dir: Path) -> Iterator[Row]:
    csv.field_size_limit(sys.maxsize)
    built = years(lock, data_dir)
    for name in (f.name for f in lock.files if f.name.startswith("footprints-")):
        for row in _rows(lock, data_dir, name):
            if not row["shape"]:
                continue
            lot = re.sub(r"^SF", "", row["mblr"])
            height = float(row["hgt_median_m"] or 0)
            yield Row(row["sf16_bldgid"], lot, shapely.from_wkt(row["shape"]), built.get(lot), height if height > 1 else None)
