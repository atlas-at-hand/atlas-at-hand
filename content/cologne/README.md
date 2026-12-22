# Cologne

The city of Cologne: `uv run atlas derive cologne` (about 5 minutes), after fetching `openstreetmap-koeln-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap gives today's houses, streets, parks and the Rhine, and the lines of the Roman and medieval walls that were found or still stand. The Copernicus model of roofs gives the ground, which has no better free model under a licence the atlas takes yet. GHSL gives the years and mean heights of each hectare built after 1975.

`content/cologne/geography.yaml` has the outline inside the wall of 1180 (`old_town`), nine `zones` with the share of today's houses that is older than the war, the quarter around Great Saint Martin that was `rebuilt` with narrow fronts, the farmers' village, the Roman town, its suburbs and forts and the Frankish town in `early`, the `districts` with the share of their lots built on in each year, what the sieges, the fire of 1150 and the war `destroyed`, the villages around, the arms, harbours and old `banks` of the Rhine, the walls, the aqueduct, the bridges, the Roman streets and the roads out of the town.

In `derivations/cologne/`, `fabric.py` lays out the houses of `early`, the houses along today's streets in the years their district had them, and the villages. `modern.py` gives today's houses their years by zone, floors and GHSL, and draws the houses around Great Saint Martin twice, before the bombs and after. `trees.py` plants the parks, woods, vineyards and gardens. What the raids ended leaves ruins through `derivations/warsaw/war.py`, and the bridges come through `derivations/budapest/`. The river's wider banks before the quays are made in `waters()` of `__init__.py`.

Estimates:

- The Roman grid is known at some places and drawn at even distances between them. The streets of the eastern half stay until the year 1000, because nobody knows when each was given up.
- Which arm of the Rhine was where, how fast the harbour silted up and how far the banks reached before the quays. The arm behind the Roman island lies under Alter Markt and Heumarkt, as the articles say.
- The shares of houses, the areas of the raids and the years when single ruins were cleared. The articles give the whole: about 95 percent of the Old Town, and 262 raids.
- The rampart of 1106, the earthworks before the medieval wall, the rampart of the New Town and that of Deutz follow today's streets and the descriptions, not a survey. The gates stand where the old roads cross the wall.
- The years of the pits for gravel and brown coal that are lakes today: 1960 stands for all of them.
- The starts of ruins in 1943, 1944 or 1945 where an article only says that a building was destroyed in the war, and the heights and forms of most buildings that are gone.

North Rhine-Westphalia and the city publish models of buildings and ground under the licence "Datenlizenz Deutschland – Zero – Version 2.0". They would give better heights and a finer ground. They are not used.
