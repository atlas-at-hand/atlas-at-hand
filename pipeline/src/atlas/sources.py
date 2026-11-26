"""Source records: the review that has to happen before a source is imported.

Each source version has one YAML file at sources/<id>.yaml. Every review field
holds either a value or `{unknown: <reason>}`, so a gap in the documentation is
recorded rather than left blank. The steps around this file are in
.claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

SOURCES_DIR = Path(__file__).resolve().parents[3] / "sources"

Slug = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
Text = Field(min_length=1)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Unknown(_Strict):
    """A field the source documentation does not state, with the reason."""

    unknown: str = Text


Permission = Literal["permitted", "forbidden"]


class SourceFile(_Strict):
    """An original file, stored unchanged in object storage under its checksum."""

    name: str = Text
    url: str = Text
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    retrieved_on: dt.date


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
    grid_spacing: str | Unknown
    cell_registration: Literal["centre", "corner", "not_gridded"] | Unknown
    horizontal_crs: str | Unknown
    vertical_reference: str | Unknown
    method: str | Unknown
    uncertainty: str | Unknown
    files: tuple[SourceFile, ...] = ()


def import_blockers(record: SourceRecord) -> list[str]:
    """Reasons the source cannot be imported until the user decides.

    An empty list means the licence allows import.
    """
    blockers = []
    if isinstance(record.licence, Unknown):
        blockers.append(f"licence unknown: {record.licence.unknown}")
    if isinstance(record.redistribution, Unknown):
        blockers.append(f"redistribution unknown: {record.redistribution.unknown}")
    elif record.redistribution == "forbidden":
        blockers.append("licence forbids redistribution")
    return blockers


def load_source(path: Path) -> SourceRecord:
    record = SourceRecord.model_validate(yaml.safe_load(path.read_text()))
    if record.id != path.stem:
        raise ValueError(f"{path.name}: id {record.id!r} must match the file name")
    return record


def load_sources(directory: Path = SOURCES_DIR) -> list[SourceRecord]:
    return [load_source(path) for path in sorted(directory.glob("*.yaml"))]
