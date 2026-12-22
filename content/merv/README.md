# Merv

The cities of Merv, side by side from Erk Kala to Bayramaly: `uv run atlas derive merv` (2 to 3 minutes), after fetching `openstreetmap-turkmenistan-2026`, `overture-merv-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies in the south of Gyaur Kala, so that all the ramparts, the manors in the west, the tombs, Bayramaly and the oasis around them are inside.

`content/merv/geography.yaml` has the ramparts and walls with the years they stood, first as walls and then as banks of earth, the canals of each age (`river.canals`), the `towns` with how full each was in each year, the streets, the pools, the villages of the oasis, the older town of Bayramaly (`later`) and the ground of the ruins (`site`), where no house of today is drawn. The gates of Sultan Kala and Abdullah Khan Kala stand in the gaps of their banks. Those of Gyaur Kala, its crossing streets, the canals Razik and As'adi, Shaim Kala and the villages are estimates.

Merv uses the rules of Samarkand for most of what it has: `samarkand/fabric.py` lays out the houses before ours, the pools, the ruins and the villages, and `samarkand/trees.py` the orchards. In `derivations/merv/`:

- `relief.py` takes the ramparts out of the model of heights, which has them as hills at all dates, so that they can be drawn as lines with years.
- `water.py` gives each age its canals. Those of the old city end in 1221, when the dam was broken, Shah Rukh's in 1788, and today's begin in 1895, with the Karakum Canal in 1959.
- `__init__.py` lets most trees of the oasis die after 1221 and after 1789 (`oasis`), and leaves patches of salt and the ruins without fields (`sown`), so that they are bare in the years that `withered` in `web/src/city/grounds/merv.ts` gives.
- `modern.py` gives today's houses their years and looks. Satellites cannot tell mud brick from bare earth, so the number of houses in each year follows the population (`GROWTH`).

The shapes made for Merv are in `web/src/city/merv.ts`: the corrugated manors (`koshk`), the tomb of Sultan Sanjar (`sanjar`), the ice houses in steps (`icehouse`), the two tiled arches of the Askhabs (`portals`) and camps of felt tents (`yurts`). The ramparts are `joined` lines, so that their sides meet at the bends. Mosques, colleges and courts are Isfahan's `iwan`, and the gates Bukhara's `darvoza`.
