import pytest

from atlas.chronology import (
    Era,
    MissingEpochError,
    bp_to_astronomical,
    format_year,
    from_era,
    parse_year,
    to_era,
)


def test_era_round_trip(chronology_cases):
    for case in chronology_cases["era"]:
        era = Era(case["era"])
        assert to_era(case["astronomical"]) == (case["year"], era), case
        assert from_era(case["year"], era) == case["astronomical"], case


def test_parse(chronology_cases):
    for case in chronology_cases["parse"]:
        assert parse_year(case["text"]) == case["astronomical"], case


def test_parse_rejects(chronology_cases):
    for text in chronology_cases["parse_invalid"]:
        with pytest.raises(ValueError):
            parse_year(text)


def test_bp(chronology_cases):
    for case in chronology_cases["bp"]:
        got = bp_to_astronomical(case["age"], epoch=case["epoch"], unit=case["unit"])
        assert got == case["astronomical"], case


def test_format():
    assert format_year(-19999) == "20000 BCE"
    assert format_year(0) == "1 BCE"
    assert format_year(1) == "1 CE"


def test_bp_without_epoch_raises():
    with pytest.raises(MissingEpochError):
        bp_to_astronomical(21000, epoch=None)


def test_bp_rejects_fractional_years():
    with pytest.raises(ValueError, match="whole number"):
        bp_to_astronomical(12345.6, epoch=1950)


def test_bp_tolerates_float32_rounding():
    # float32(0.1) is 0.10000000149..., which should still mean 100 years.
    assert bp_to_astronomical(0.10000000149011612, epoch=1950, unit="ka") == 1850


def test_bp_rejects_unknown_unit():
    with pytest.raises(ValueError, match="unit"):
        bp_to_astronomical(21, epoch=1950, unit="kyr")
