# Lyon

The city of Lyon: `uv run atlas derive lyon` (about 5 minutes), after fetching `openstreetmap-rhone-alpes-2026`, `ign-bd-topo-lyon-2026`, `ign-rge-alti-lyon` and `ghs-built-s-r2023a`. OpenStreetMap gives today's streets, parks and rivers. IGN's BD TOPO gives today's houses with their heights and, for two in three, a year. IGN's RGE ALTI gives the bare ground.

`content/lyon/geography.yaml` has the oldest part of the town (`old_town`), the `zones` with the oldest year that a house of today can have there, the places before the medieval streets in `early`, the `districts` with the share of their lots built on in each year, what fires, sieges and works `destroyed`, the villages, the arms and islands of the two rivers through time, the walls, the aqueduct, the bridges with the houses on the old one over the Saône, the Roman streets and those of the 19th century that were `opened` through older blocks.

In `derivations/lyon/`, `fabric.py` lays out the houses of `early`, the houses along today's streets in the years their district had them, and the villages. The weavers' houses of the Croix-Rousse get their height there. `modern.py` gives today's houses their years from BD TOPO, the zones and GHSL, and their looks. `trees.py` plants the parks, woods, vineyards and gardens. The rivers come through `derivations/moscow/waters.py`, the opened streets and the houses on the bridge through `derivations/paris/fabric.py`, and the bridges through `derivations/budapest/`.

Estimates:

- The Rhône's arms and islands before the maps of the 18th century, and how far north the rivers met. Eleven states stand for a river that moved all the time. The water of Perrache is filled between 1770 and 1826 in one step.
- The Roman streets are a grid at even distances, laid along the few that were dug up. How full each quarter was is a guess at every date.
- The forum, which nobody has found, and the temple beside it. Both stand where the older books put them.
- The heights and forms of nearly all buildings that are gone.
- The years of today's houses. The tax office's years are rounded and often too late in the old quarters, so `modern.py` spreads the round ones and lets no zone be older than its own first year. A third of the houses have no year and take one from their neighbours' zone and from GHSL.
- The dome of the Hôtel-Dieu is missing from 1944 to 1970. The article only says that the money for the new one came in the 1960s.
- The lakes of Miribel-Jonage and the dam of Pierre-Bénite appear together in 1968.
- The Halle Tony Garnier stands from 1914, as the article on the exhibition has it. The article on the hall says 1928.

The city also publishes a model of its buildings, and IGN one of the ground from lasers with points every few centimetres. They would give better roofs and are not used, because of their size.
