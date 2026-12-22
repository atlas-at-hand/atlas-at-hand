# Bagan

The plain of Bagan: `uv run atlas derive bagan` (2 minutes), after fetching `openstreetmap-myanmar-2026`, `overture-bagan-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The heart of this city is its monuments, not its houses. They come in three kinds:

- 124 landmarks in `landmarks.yaml`, with sizes from their outlines on the map. `web/src/city/bagan.ts` has the shapes: a hollow temple (`gu`) and a solid pagoda (`zedi`).
- About 1,500 lesser monuments: most on OpenStreetMap's outlines, some two hundred on points without one (`derivations/bagan/points.py`). `derivations/bagan/monuments.py` builds them from simple buildings in the styles `pagan_white` (under stucco) and `pagan` (bare brick). An outline without any tag counts too where it lies in the `zone` of `geography.yaml` away from houses. Hardly any has a year, so `ages` in the geography gives each part of the plain the years when most of its monuments were built.
- 1,800 `lost` ones, laid out by rule beside the known ones, for the thousands of which nothing is left. They are not evidence of a monument in their place.

The royal city of wood is an estimate from edge to edge. `towns` has its quarters and how full each was, `derivations/bagan/houses.py` its houses of teak and bamboo. When the kings had gone, the same ground holds villages. Old Bagan's village ends in 1990, when its people had to move to New Bagan, and `later` keeps New Bagan's houses from being older.

The walls follow their remains on OpenStreetMap. The river took the west one, so its line, the ground it stood on and the year it went are guesses (`waters`). The river itself has today's course at every date. OpenStreetMap has next to no farmland here, so today's fields follow the same rule as the older ones: the level ground around each village.

To change the years of the lesser monuments, change `ages` and derive again. If OpenStreetMap gets their numbers and dates, `date_start` counts before the rule does.
