# Teotihuacan

The city of Teotihuacan in Mexico: `uv run atlas derive teotihuacan` (about a minute, and three more the first time, to read Mexico's map), after fetching `openstreetmap-mexico-2026`, `overture-teotihuacan-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap has hardly any of today's houses, so they come from Overture.

The middle of the square lies on the Avenue of the Dead by the San Juan, so that the ancient city lies on the finer ground, and Otumba, Acolman, Tepexpan and the old shore of Lake Texcoco are inside it.

`content/teotihuacan/geography.yaml` has the ancient city in `city`: its `grid`, the parts of it (`grounds`) with the share of their squares that had a compound, and the shares of `compounds`, of `houses` before them and of houses `after` them that stood in a year. No map of single compounds was used, since the published ones carry no open licence. How far the city reached and how dense it was is read by eye from the overview map in Sugiyama and others (2021), PLOS ONE, CC BY 4.0. Only compounds with an outline on today's map, or a description of where they lie, are landmarks. The file also has the `rivers`, wider than they are so that they can be seen, the `waters` that came and went, and the villages and towns of every age with how full each was, the `fields` by age, of which a later line counts over an earlier one, and the `site`, whose middle is grass and no fields today.

Dates before 1400 follow the newer of the two chronologies that scholars use, with the great fire about 550. The older one puts the end of the city at 750.

In `derivations/teotihuacan/`, `fabric.py` lays out the compounds and the houses before and after them on the grid, and leaves ruined walls where a compound was given up. `water.py` makes the rivers, their bed before the city led them into its grid, and the lake. `modern.py` gives today's houses their years and looks, through the `dated` of `hanoi/modern.py`. `trees.py` plants the hills and the banks, and `__init__.py` puts it all together. Villages build as Mexico City's do.

The shapes made for Teotihuacan are in `web/src/city/teotihuacan.ts`: `talud`, a platform in steps, plain or with the upright panels called `tablero`, with a stair, a temple (`shrine`), a platform before its front (`front`) and serpents' heads (`heads`); `compound`, a walled block of rooms around `patios`, some under sheet roofs today (`cover`); and `balloons`. As `grass` a platform is a mound, which all of them were for a thousand years.
