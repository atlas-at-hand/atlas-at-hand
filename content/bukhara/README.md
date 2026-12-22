# Bukhara

The city of Bukhara: `uv run atlas derive bukhara` (2 minutes), after fetching `openstreetmap-uzbekistan-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Overture Maps has no houses here that OpenStreetMap lacks.

The middle of the square lies 1.5 km east of the old city, so that Kagan, with its railway and palace, is inside it as well as the shrine of Chor-Bakr in the west.

`content/bukhara/geography.yaml` has the watered `valley`, the Shahrud canal and its lost course (`river`), the walls of the inner city, of about 850, of the Timurids and of the 16th century through its eleven gates, the `towns` with how full each was in each year, the Ark and the quarters that burned in 1920 among them, the bazaar streets that fill first (`spines`), the directions of the lots (`turns`), how the `pools` of the quarters lie and when they were dug and filled, and the villages of the oasis.

Bukhara uses the rules of Samarkand for most of what it has: `samarkand/fabric.py` lays out the houses before ours, the pools, the ruins and the villages, and `samarkand/trees.py` the orchards. In `derivations/bukhara/`, `__init__.py` levels the mound of the Ark up to its walls and ends what burned in 1920 (`burned`), and `modern.py` gives today's houses: the mapped ones, and where none are mapped, houses laid out by rule as in Isfahan.

The shapes made for Bukhara are in `web/src/city/bukhara.ts`: the walls of the Ark, which reach down from the top of its mound (`ark`), gates between round towers (`darvoza`), the Samanid tomb, the Kalan minaret, Chor Minor and the trading domes (`toqi`). The mosques and madrasas are Isfahan's `iwan`, many of plain brick (`bare`).
