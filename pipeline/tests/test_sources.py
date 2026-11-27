import pytest
import yaml
from pydantic import ValidationError

from atlas.sources import SourceRecord, Unknown, publication_blockers, load_source, load_sources

COMPLETE = {
    "id": "example-dem-2024",
    "name": "Example DEM",
    "version": "2024",
    "reviewed_on": "2026-11-26",
    "url": "https://example.org/dem",
    "doi": {"unknown": "no DOI issued"},
    "citation": "Example DEM 2024.",
    "licence": "CC-BY-4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "redistribution": "permitted",
    "derived_products": "permitted",
    "exports": "permitted",
    "spatial_coverage": "global",
    "temporal_coverage": "modern",
    "time_slices": "single snapshot",
    "bp_epoch": "not_applicable",
    "grid_spacing": "15 arc-seconds",
    "cell_registration": "centre",
    "horizontal_crs": "EPSG:4326",
    "vertical_reference": {"unknown": "documentation says mean sea level without naming a datum"},
    "method": "compiled soundings and satellite altimetry",
    "uncertainty": {"unknown": "not reported"},
}


def test_complete_record_validates():
    record = SourceRecord.model_validate(COMPLETE)
    assert isinstance(record.doi, Unknown)
    assert publication_blockers(record) == []


def test_every_review_field_is_required():
    for field in COMPLETE:
        with pytest.raises(ValidationError):
            SourceRecord.model_validate({k: v for k, v in COMPLETE.items() if k != field})


def test_unknown_needs_a_reason():
    with pytest.raises(ValidationError):
        SourceRecord.model_validate(COMPLETE | {"licence": {"unknown": ""}})


def test_unexpected_fields_rejected():
    with pytest.raises(ValidationError):
        SourceRecord.model_validate(COMPLETE | {"licence_notes": "x"})


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"licence": {"unknown": "no licence page"}}, ["licence unknown: no licence page"]),
        ({"redistribution": "forbidden"}, ["licence forbids redistribution"]),
        ({"redistribution": {"unknown": "terms silent"}}, ["redistribution unknown: terms silent"]),
        ({"derived_products": "forbidden"}, ["licence forbids derived products"]),
        ({"derived_products": {"unknown": "email allows copies only"}},
         ["derived products unknown: email allows copies only"]),
    ],
)
def test_publication_blockers(overrides, expected):
    assert publication_blockers(SourceRecord.model_validate(COMPLETE | overrides)) == expected


@pytest.mark.parametrize(
    ("bp_epoch", "expected"),
    [
        (1950, 1950),
        ({"assumed": 1950, "reason": "radiocarbon convention"}, 1950),
        ({"unknown": "not stated"}, None),
        ("not_applicable", None),
    ],
)
def test_conversion_epoch(bp_epoch, expected):
    record = SourceRecord.model_validate(COMPLETE | {"bp_epoch": bp_epoch})
    assert record.conversion_epoch() == expected


def test_file_name_must_match_id(tmp_path):
    path = tmp_path / "other-name.yaml"
    path.write_text(yaml.safe_dump(COMPLETE))
    with pytest.raises(ValueError, match="must match the file name"):
        load_source(path)


def test_repository_source_records_validate():
    load_sources()
