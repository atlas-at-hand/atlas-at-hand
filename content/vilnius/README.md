# Vilnius

The city of Vilnius: `uv run atlas derive vilnius`, after fetching `openstreetmap-lithuania-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Lithuania's own terrain model from airborne laser scanning is sold or given out only on request through geoportal.lt, so the bare ground comes from the Copernicus DEM, taken down from the roofs and treetops by `city/terrain.py`. Its cells are 30 metres wide, which smooths the steep slopes of the castle hill and the river banks.

`content/vilnius/geography.yaml` has the `growth` of the town by year, the `eras` of today's houses by district, the blocks of the 1950s on German Street in `stalinist`, where houses were of brick in `stone`, the fires and the Russian sack of 1655, the settlements before the town in `early`, the villages outside it, the ramparts and walls of the castles and the town wall with its towers, squares, bridges and the Green Bridge's forerunners. Today's rivers hold for every age.

In `derivations/vilnius/`, `modern.py` gives today's houses their years and looks, `fabric.py` the houses along today's streets from the year the town reached them and the settlements before the town, `waters.py` the Neris and the Vilnia, and `trees.py` the pine forests, parks, avenues and yards.
