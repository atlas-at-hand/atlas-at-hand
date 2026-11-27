---
name: datum-harmonization
description: Rules for combining layers across coordinate systems, vertical datums and reconstructions. Use when reprojecting, resampling, deriving paleo-terrain, shorelines or ice masks, or blending regional data into a global baseline.
---

# Datum harmonization

Source rules: `docs/spec.md` sections 2 and 4. Every operation here reads native assets from `source-import` and writes a new derived asset. The derived asset records its inputs, the PROJ pipeline or method it used, and the code version.

## One reconstruction per derivation

Terrain, shoreline and ice for one date all come from the same reconstruction run. ICE-6G_C ice never pairs with GLAC-1D topography. Each reconstruction yields its own set of derived layers, and the atlas shows them as **alternatives**.

## Horizontal

- Record the CRS of every input. Some GIA models use a spherical Earth rather than the WGS84 ellipsoid, so check each one before assuming WGS84.
- Transform with PROJ and store the pipeline string with the output.
- Polar coverage is required. Tile in geographic coordinates (as Cesium does) or a polar projection, since Web Mercator drops everything poleward of about 85 degrees.
- Resample continuous fields (elevation, thickness) with bilinear or cubic interpolation. Resample categorical fields (masks, biome classes) with nearest neighbour or mode.

## Vertical

Every elevation carries its reference surface. The common ones are the ellipsoid, a geoid model (EGM96 or EGM2008), mean sea level, and a local chart datum. Convert all inputs to one surface before combining them, and record the conversion.

Keep these quantities separate. They are different numbers:

- **Bedrock** (or seafloor) elevation is the solid surface.
- **Ice thickness.**
- **Ice-surface elevation** equals bedrock plus thickness for grounded ice. For floating ice, the base sits below sea level.

## Paleo-terrain from modern terrain

When the reconstruction supports it, build paleo-terrain with the **anomaly method**:

1. In the model's own grid, compute `delta = model_topo(t) - model_topo(present)` from the same model run.
2. Interpolate the delta to the GEBCO grid. Interpolate only the delta, never the absolute model field.
3. Compute `paleo_topo(t) = GEBCO + delta`.

This keeps modern detail and applies the model's change. Record where the method does not apply, for example where an ice sheet or a large sediment change makes modern detail meaningless.

The base and the model field must describe the same surface. `atlas/terrain.py` holds the ICE-6G_C implementation and its reasoning: `Topo` is the sea floor under floating ice, so the base switches to GEBCO's sub-ice grid under the model's present-day floating ice. Its output is the top surface (grounded ice or solid ground). Bedrock under ice needs a second delta from the 1-degree ice thickness and is a separate product, not yet built.

## Shorelines and ice masks

Relative sea level varies by location because of glacial isostatic adjustment, so a single global sea-level offset gives wrong shorelines. Derive the land and ocean mask from paleo-topography relative to the local paleo sea surface of the same reconstruction.

Classify each cell into one of four classes: ocean, ice-free land, grounded ice, or floating ice. Ice is grounded where `thickness * rho_ice > (sea_level - bed) * rho_seawater`, and floating otherwise. Use the densities the reconstruction itself uses. The coastline and the grounding line are separate features.

Compare derived shorelines with dated coastal observations (for example GAPSLIP points) and store the residuals.

## Regional data

Before blending regional data into the global baseline, write down:

- the polygon where the regional method applies
- how the two meet at the boundary (blend width and method, or a hard edge)
- what happens where they disagree beyond stated uncertainty. By default, keep both as alternatives rather than averaging them.
