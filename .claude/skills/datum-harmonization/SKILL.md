---
name: datum-harmonization
description: Rules for combining layers across coordinate systems, vertical datums and reconstructions. Use when reprojecting, resampling, deriving paleo-terrain, shorelines or ice masks, or blending regional data into a global baseline.
---

# Datum harmonization

Source rules: `docs/spec.md` sections 2 and 4. Every operation here reads native assets from `source-import` and writes a new derived asset. The derived asset records its inputs, the PROJ pipeline or method it used, and the code version.

## One reconstruction per derivation

Terrain, shoreline and ice for one date all come from the same reconstruction run. ICE-7G_NA ice never pairs with PaleoMIST topography. Each reconstruction yields its own set of derived layers, and the atlas shows them as **alternatives**.

## Horizontal

- Record the CRS of every input. Some GIA models use a spherical Earth rather than the WGS84 ellipsoid, so check each one before assuming WGS84.
- Transform with PROJ and store the pipeline string with the output.
- Polar coverage is required. Tile in geographic coordinates (as `pipeline/src/atlas/terrain_tiles.py` does) or a polar projection, since Web Mercator drops everything poleward of about 85 degrees.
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

The base and the model field must describe the same surface, and the reconstructions differ. `atlas/derivations/ice7g.py` and `atlas/derivations/paleomist.py` hold each choice in their method text:

- ICE-7G_NA `Topo` is the sea floor under floating ice, so its terrain base switches to GEBCO's sub-ice grid where GEBCO's ice floats inside the model's present-day floating ice (`atlas.terrain.afloat`). The model's cells alone would put bedrock under grounded ice near the grounding line. The model comes at 1 degree, so `atlas.ice7g_fine` interpolates it to 10 arc-minutes before land and ice are told apart. Bedrock is a second delta, from `Topo` minus `stgit` under grounded ice, added to GEBCO's sub-ice grid.
- PaleoMIST `paleo_topography` is the ice surface where it has ice and the sea floor elsewhere, as under today's ice shelves, which it lacks. Its terrain base is GEBCO's ice-surface grid, and the sub-ice grid wherever GEBCO's ice floats (terrain set `paleomist`). Under today's shelves its change counts from the model's sea floor of today. `Today` in `derivations/paleomist.py` adds today's shelves from GEBCO, and `to_cells` interpolates bed and thickness before any class is found. Its bedrock is `base_topography` on GEBCO's sub-ice grid.

## Shorelines and ice masks

Relative sea level varies by location because of glacial isostatic adjustment, so a single global sea-level offset gives wrong shorelines. Derive the land and ocean mask from paleo-topography relative to the local paleo sea surface of the same reconstruction.

Classify each cell into one of four classes: ocean, ice-free land, grounded ice, or floating ice. Ice is grounded where `thickness * rho_ice > (sea_level - bed) * rho_seawater`, and floating otherwise. Use the densities the reconstruction itself uses. The coastline and the grounding line are separate features.

Compare derived shorelines with dated coastal observations (for example GAPSLIP points) and store the residuals. `pipeline/src/atlas/derivations/gapslip.py` does this. A model's relative sea level at a site comes from the change in its solid-surface height (ground or sea floor), never the ice surface, which puts kilometres of ice into sites near former margins. Records whose surrounding model cells hold ice are flagged and left out of the summary figures, because the models' ice margins are coarser than the distance from a coastal site to the ice.

## Regional data

Before blending regional data into the global baseline, write down:

- the polygon where the regional method applies
- how the two meet at the boundary (blend width and method, or a hard edge)
- what happens where they disagree beyond stated uncertainty. By default, keep both as alternatives rather than averaging them.

`atlas.ice_margins` does this for the ice margins of NADI-1, DATED-1 and PaleoGrIS 1.0 over ICE-7G_NA. Its docstring names each source's domain, how the edge meets the model's and which ages it covers, and the method text of `derivations/ice7g.py` repeats it for the catalogue.
