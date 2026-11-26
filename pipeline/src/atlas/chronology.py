"""Astronomical-year chronology.

Every date inside the system is an integer astronomical year, where year 0 is
1 BCE. BCE/CE labels exist only at the edges. The rules and their reasons are in
.claude/skills/chronology/SKILL.md. web/src/chronology.ts implements the same
rules, and shared/chronology-cases.json tests both.
"""

from __future__ import annotations

import re
from enum import StrEnum


class Era(StrEnum):
    BCE = "BCE"
    CE = "CE"


_ERA_ALIASES = {"BCE": Era.BCE, "BC": Era.BCE, "CE": Era.CE, "AD": Era.CE}
_LABEL = re.compile(r"^\s*(\d{1,3}(?:,\d{3})+|\d+)\s*([A-Za-z]+)\s*$")

_YEARS_PER_UNIT = {"a": 1, "ka": 1000}
# Float inputs such as float32 0.1 ka need a tolerance before they count as whole years.
_WHOLE_YEAR_TOLERANCE = 1e-6


class MissingEpochError(ValueError):
    """The source gives a BP age without naming its reference epoch."""


def from_era(year: int, era: Era) -> int:
    """Convert a BCE/CE year to an astronomical year. 1 BCE is 0."""
    if year < 1:
        raise ValueError(f"BCE/CE years start at 1, got {year} {era}")
    return year if era is Era.CE else 1 - year


def to_era(astronomical_year: int) -> tuple[int, Era]:
    """Convert an astronomical year to a (year, era) pair. 0 is 1 BCE."""
    if astronomical_year >= 1:
        return astronomical_year, Era.CE
    return 1 - astronomical_year, Era.BCE


def format_year(astronomical_year: int) -> str:
    """Format as '20000 BCE'. The web app does locale-aware formatting."""
    year, era = to_era(astronomical_year)
    return f"{year} {era}"


def parse_year(text: str) -> int:
    """Parse '20000 BCE', '20,000 BC', '1950 CE' or '1950 AD'.

    The era is required, because a bare number could be a CE year or an
    astronomical year.
    """
    match = _LABEL.match(text)
    era = _ERA_ALIASES.get(match.group(2).upper()) if match else None
    if match is None or era is None:
        raise ValueError(f"expected a year with an era, such as '20000 BCE', got {text!r}")
    return from_era(int(match.group(1).replace(",", "")), era)


def bp_to_astronomical(age: float, *, epoch: int | None, unit: str = "a") -> int:
    """Convert a calibrated BP age to an astronomical year.

    `epoch` is the CE year the source defines as "present", such as 1950, or
    2000 for b2k. Pass the source's value even when it is None. The function
    then raises MissingEpochError, and the caller stores the age unconverted.

    Do not pass uncalibrated radiocarbon ages. They are not calendar years.
    """
    if epoch is None:
        raise MissingEpochError("the source does not define its BP reference epoch")
    try:
        years = age * _YEARS_PER_UNIT[unit]
    except KeyError:
        raise ValueError(f"unit must be one of {sorted(_YEARS_PER_UNIT)}, got {unit!r}") from None
    whole = round(years)
    if abs(years - whole) > _WHOLE_YEAR_TOLERANCE * max(1.0, abs(years)):
        raise ValueError(f"{age} {unit} BP is not a whole number of years")
    return epoch - whole
