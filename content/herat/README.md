# Herat

The city of Herat: `uv run atlas derive herat` (70 seconds), after fetching `openstreetmap-afghanistan-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap has nearly all of today's houses, so none is laid out by rule.

The middle of the square lies in the south-east of the old city, so that the shrine of Gazurgah in the hills and the Malan bridge over the Hari Rud are both well inside it.

`content/herat/geography.yaml` has the watered `valley`, the Royal Canal of 1469 (`river`), the walls of the first town on Kuhandiz, the earthwork and the walls of the square city with gaps at its five gates, the `towns` with how full each was in each year, the bazaar streets that fill first (`spines`), the directions of the lots (`turns`), the `pools` of the quarters, and the villages of the valley. OpenStreetMap names few villages, so many stand where its houses are dense and are called after the way they lie from the city.

Herat uses the rules of Samarkand for most of what it has: `samarkand/fabric.py` lays out the houses before ours, the pools, the ruins and the villages, and `samarkand/trees.py` the orchards. In `derivations/herat/`, `__init__.py` levels the mound of the citadel up to its walls and leaves out the stream beds of the hills, which are dry most of the year (`ravine`). `modern.py` gives today's houses their years and looks. Satellites saw most of the ground built on in 1975 already, because mud brick looks like bare earth, so the number of houses in each year follows the population instead (`GROWTH`). The west of the old city loses most of its houses in 1983 and gets them back after 1993.

The shapes made for Herat are in `web/src/city/herat.ts`: the citadel with round towers along its walls (`arg`) and the tiled minarets that stand alone (`manar`), as a stump where they are ruins. The mosques, schools, tombs and cisterns are Isfahan's `iwan`, the gates and the crossing of the bazaars Bukhara's `darvoza` and `toqi`.
