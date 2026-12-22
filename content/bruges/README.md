# Bruges

The city of Bruges: `uv run atlas derive bruges`, after fetching `openstreetmap-belgium-2026`, `openstreetmap-zeeland-2026`, `dhmv-2-bruges`, `onroerend-erfgoed-bruges-2026` and `ghs-built-s-r2023a`. OpenStreetMap gives today's houses, streets, woods and waters, on both sides of the Dutch border. The height model of Flanders gives the ground, the heights of the roofs and whether they slope. The inventory of built heritage gives the centuries of listed buildings, and GHSL gives the years of the houses beyond the first suburbs.

The middle of the square lies in the polders 6 km north of the Burg, so that Zeebrugge, Blankenberge and the ports on the Zwin are inside it. Geography that counts from the old town names it: `old_town` in `geography.yaml`, `BURG` in `waters.py`, `MIDDLE` in `modern.py`, and `denseAround` in `web/src/city/grounds/bruges.ts`.

`content/bruges/geography.yaml` has the `growth` of the town from about 900 to 1938, the creeks, the Zwin and the canals through time (`rivers`, `dug`, `fills`), the walls of the castle, of 1127 and of 1297, the bridges with their years, the streets that were cut later (`cut`), how full the lots were in each century (`occupied`), the quarters and ports that are gone (`lost`), the villages, and the limewashed houses of the Beguinage (`white`).

In `derivations/bruges/`, `ground_dhmv.py` reads the ground, `waters.py` makes the water of each of its twenty ages, `modern.py` gives today's houses their years, heights and looks, a listed house with an old core and a later front twice, `fabric.py` lays out the houses before them on the same lots and the lost ports, `roads.py` finds the old streets and the ways to the villages, and `trees.py` plants the ramparts, the canals and the woods. The derived pickles `data/derived/bruges-osm-*.pickle` hold the OpenStreetMap features of the square: delete them after moving its middle.

The shapes made for Bruges are in `web/src/city/bruges.ts`: the belfry and halls in five ages, the town gates, the town halls, the churches of Flanders with their towers, the crane and the post mills.
