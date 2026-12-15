---
name: chronology
description: Astronomical-year chronology rules. Use when parsing, storing, converting, querying, or displaying any date, BP age, radiocarbon age, or model time coordinate.
---

# Chronology

Source rules: `docs/spec.md` sections 3 and 5 (Data model, Chronology). Code: `pipeline/src/atlas/chronology.py` and `web/src/chronology.ts`. Add new test cases to `shared/chronology-cases.json` so that both implementations run them.

## Astronomical years

Every date inside the system is an integer **astronomical year**. Year 0 exists and equals 1 BCE.

| Interface | Astronomical year |
| --- | --- |
| n CE | n |
| 1 BCE | 0 |
| n BCE | 1 - n |
| 20,000 BCE | -19999 |

Convert to BCE/CE only at the display edge. For y <= 0, show `(1 - y) BCE`. For y >= 1, show `y CE`. Every conversion function gets a test that covers the year-zero boundary (1 BCE, 1 CE, and 2 BCE).

## Storage types

Store astronomical years as plain integers in Python, TypeScript and PostGIS. Calendar types break here:

- Python `datetime` starts at year 1, and pandas `Timestamp` starts in 1677.
- PostgreSQL `date` and `timestamp` stop at 4713 BC and number BC years without a year zero.
- JavaScript `Date` is proleptic Gregorian with a year zero, which mismatches any library that assumes historical numbering.

In PostgreSQL, `feature_version` stores inclusive `valid_from` and `valid_to` integers. A generated `valid_years int4range` column mirrors them for indexed queries. `int4range` normalizes to an exclusive upper bound, so `valid_years` for 100 to 200 reads back as `[100,201)`. Write new interval columns the same way, and query with `valid_years @> year`.

## Two kinds of date

Each record carries two separate times:

- The **valid time** is the date or interval the feature describes, in astronomical years.
- The **record time** is when the record was created or changed, as `timestamptz`.

A correction to a lake's extent at 12,000 BCE changes the record time and keeps the valid time.

## Converting source ages

Keep the original value and unit next to the converted year in every case. Record the original string, the unit, and the reference epoch.

- **Calibrated BP.** Convert only when the source names its reference epoch. With epoch E (a CE year), `astronomical_year = E - age_bp`. For 1950: 21,000 cal BP becomes -19050, which displays as 19051 BCE. For b2k, E is 2000. Multiply ka values by 1000 first. When the source names no epoch, store the age unconverted and flag the record.
- **Uncalibrated radiocarbon.** A `14C yr BP` age is a measurement in radiocarbon years, not calendar years. Store the age, its lab error and the lab code as given. Calibration is a separate, recorded step that names the curve and its version (for example IntCal20, SHCal20 or Marine20, plus any reservoir correction). Until that step runs, the record has no astronomical year.
- **Model time coordinates.** Open NetCDF with `xarray.open_dataset(..., decode_times=False)`. Read the `units` and `calendar` attributes and convert explicitly. Keep the native coordinate values in the stored dataset. The default time decoding fails or silently shifts on negative years and non-standard calendars.

## Querying

Published data files key dates by astronomical year, and their documentation says so. There is no query service. The site converts BCE/CE input with the same function the display uses. A lookup for a date between snapshots returns the effective date of each layer. The `uncertainty-display` skill covers what to show for those in-between dates.
