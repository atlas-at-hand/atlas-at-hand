---
name: uncertainty-display
description: Rules for evidence classes, uncertainty, coverage gaps, display precision, and dates between snapshots. Use when modelling uncertainty fields, building legends, inspectors or coverage maps, formatting displayed values, or interpolating in time.
---

# Uncertainty and display

Source rules: `docs/spec.md` sections 3 and 4.

## Evidence classes

Every record belongs to exactly one class, and each class has its own legend and symbol:

- **Observation** is mapped or dated evidence, such as a core, a dated shoreline or a surveyed channel. Point observations live in `ObservationSet` in `pipeline/src/atlas/catalogue.py`, not `Product`. Their residuals against a model are derived estimates and stay in each record's `models` field, labelled as the model's value.
- **Reconstruction** is a published model or map, such as ICE-7G_NA or PaleoMIST.
- **Derived estimate** is anything the atlas computes, such as an anomaly-method terrain, a modelled drainage network or a time interpolation. It always names its method. `atlas.derivations.common.product_common` defaults to this class, and a derivation must opt in to `reconstruction`.

## Uncertainty states

Store uncertainty as a state plus an optional value. The `uncertainty_*` columns of `atlas.feature_version` implement this, and the `uncertainty_matches_state` constraint enforces it.

| State | Meaning |
| --- | --- |
| `quantified` | The value and its type are stored (for example 1 sigma, 95% range, or min/max). |
| `qualitative` | The source gives a rating or text and no number. Store the text. |
| `unknown` | The source reports none. The inspector shows "uncertainty unknown". |

A missing number means `unknown`. It never means zero, and it never inherits a value from a neighbouring record.

## Coverage

Each layer, region and period is in one of three states, each rendered differently:

- **Covered** means data exists.
- **Unmapped** means no source covers it. The atlas makes no claim.
- **Documented absence** means evidence shows the feature was not there, for example a core showing no lake.

Coverage tables are a published product and come from the same release as the data.

## Display precision

Show only the digits the evidence supports:

- With a quantified uncertainty, round the value to the leading digit of the uncertainty (for example `-118 ± 12 m` becomes `-120 ± 10 m`).
- With unknown uncertainty, round to the source's native resolution, both horizontal and vertical.
- Coordinates in the inspector use decimals that match the grid spacing (0.1 degree is about 11 km, 0.01 degree is about 1.1 km).
- `web/src/data/describe.ts` formats inspector values: elevations and thickness to 10 m, since the uncertainty is unknown and the finest grid is 3.7 km.
- Uncalibrated radiocarbon ages display as `14C yr BP`, labelled uncalibrated. Never display them as BCE.

## Dates between snapshots

When the selected date falls between a layer's native snapshots, show one of two things and label it:

1. The nearest native snapshot, with its actual date as the layer's effective date.
2. A derived estimate, with its method, if that layer has a documented interpolation method.

Interpolation is allowed only for continuous fields whose method document permits it. Discrete events stay discrete. A dam exists from its completion year onward, and a lake drains in its documented interval. A gap in the record is shown as a gap.

## Alternatives

Where reconstructions disagree, the inspector lists each one with its source (`web/src/views/Inspector.tsx`, using `alternatives` in `web/src/data/catalogue.ts`). The atlas does not average them unless a documented method produces a derived estimate, which then shows up as its own record.

Sea-level observations are not drawn on the map, since the user found their dots annoying. With the coastline layer on, the inspector lists those near its point and within `OBSERVATION_WINDOW_YEARS` of the date, each beside the model's value (`web/src/data/observations.ts`).
