"""Source records: the review that has to happen before a source is imported.

Each source version has one YAML file at sources/<id>.yaml. Every review field
holds either a value or `{unknown: <reason>}`, so a gap in the documentation is
recorded rather than left blank. Downloaded files are recorded separately in
sources/<id>.lock.json (see fetch.py). The steps around these files are in
.claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from atlas.paths import SOURCES_DIR

Slug = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
Text = Field(min_length=1)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Unknown(_Strict):
    """A field the source documentation does not state, with the reason."""

    unknown: str = Text


class Assumed(_Strict):
    """A value the documentation does not state, adopted by the atlas owner."""

    assumed: int
    reason: str = Text


Permission = Literal["permitted", "forbidden"]


class SourceRecord(_Strict):
    id: str = Slug
    name: str = Text
    version: str = Text
    reviewed_on: dt.date
    url: str = Text
    doi: str | Unknown
    citation: str | Unknown
    licence: str | Unknown
    licence_url: str | Unknown
    redistribution: Permission | Unknown
    derived_products: Permission | Unknown
    exports: Permission | Unknown
    spatial_coverage: str | Unknown
    temporal_coverage: str | Unknown
    time_slices: str | Unknown
    # The CE year the source calls "present" for BP ages, such as 1950.
    bp_epoch: int | Assumed | Unknown | Literal["not_applicable"]
    grid_spacing: str | Unknown
    cell_registration: Literal["centre", "corner", "not_gridded"] | Unknown
    horizontal_crs: str | Unknown
    vertical_reference: str | Unknown
    method: str | Unknown
    uncertainty: str | Unknown

    def conversion_epoch(self) -> int | None:
        """The epoch to pass to chronology.bp_to_astronomical.

        None makes that function raise MissingEpochError, so ages from a
        source with an unknown epoch stay unconverted.
        """
        if isinstance(self.bp_epoch, Assumed):
            return self.bp_epoch.assumed
        return self.bp_epoch if isinstance(self.bp_epoch, int) else None


def publication_blockers(record: SourceRecord) -> list[str]:
    """Reasons nothing from this source may be published yet.

    The source can still be imported and used internally. An empty list means
    the licence allows publication. Every atlas product is derived from its
    sources (regridded, combined or compared), so derived products must be
    permitted as well as redistribution.
    """
    blockers = []
    if isinstance(record.licence, Unknown):
        blockers.append(f"licence unknown: {record.licence.unknown}")
    for field, label in (("redistribution", "redistribution"), ("derived_products", "derived products")):
        value = getattr(record, field)
        if isinstance(value, Unknown):
            blockers.append(f"{label} unknown: {value.unknown}")
        elif value == "forbidden":
            blockers.append(f"licence forbids {label}")
    return blockers


def load_source(path: Path) -> SourceRecord:
    record = SourceRecord.model_validate(yaml.safe_load(path.read_text()))
    if record.id != path.stem:
        raise ValueError(f"{path.name}: id {record.id!r} must match the file name")
    return record


def load_sources(directory: Path = SOURCES_DIR) -> list[SourceRecord]:
    return [load_source(path) for path in sorted(directory.glob("*.yaml"))]


def get_source(source_id: str, directory: Path = SOURCES_DIR) -> SourceRecord:
    return load_source(directory / f"{source_id}.yaml")
