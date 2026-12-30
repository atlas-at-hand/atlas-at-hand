# Marseille

The city of Marseille: `uv run atlas derive marseille` (5 to 7 minutes on a busy machine), after fetching `openstreetmap-provence-2026`, `ign-bd-topo-marseille-2026`, `ign-rge-alti-marseille` and `ghs-built-s-r2023a`. OpenStreetMap gives today's streets, parks and coast. IGN's BD TOPO gives today's houses with their heights and, for more than half, a year. IGN's RGE ALTI gives the bare ground.

`content/marseille/geography.yaml` has the oldest part of the town (`old_town`), the water that later became land in `fills` and the land that became water in `dug`, the `zones` with the years that most houses of today have there, the Greek and Roman town in `early`, the `districts` with the share of their lots built on in each year, what sacks, street works and the war `destroyed`, the villages, the walls, the aqueduct, the ancient streets and those of the 19th century that were `opened` through older blocks.

In `derivations/marseille/`, `waters.py` makes the sea of every age from `fills` and `dug`. `fabric.py` lays out the houses of `early`, the houses along today's streets in the years their district had them, and the villages. `modern.py` gives today's houses their years from BD TOPO, the zones and GHSL, and their looks. `trees.py` plants the parks, pines, oaks, vineyards and olives. `web/src/city/marseille.ts` builds the eight landmarks whose forms no other city has.

Estimates:

- The shores before 1700. They are drawn by hand through the places where digs met them: Place Jules-Verne, Place Villeneuve-Bargemon and the horn at the Bourse. Five states stand for a harbour that silted up over 2,000 years, and the line between two digs is a guess.
- The coast north of Fort Saint-Jean before the ports of 1844. No old map was used, so it can be wrong by hundreds of metres.
- The arsenal of the galleys, laid out from the description in the article and not from a plan.
- The line of the Greek and medieval walls, except at the Bourse and the Jardin des Vestiges, and all towers but those that were dug up.
- Every house before today's, and how full each quarter was. How many houses the sack of 1423 and the bombs of 1944 took is a guess as well.
- The place of Trebonius's ramp and tower. Caesar says only that they stood on the landward side.
- The heights and forms of nearly all buildings that are gone.
- The years of today's houses. The tax office's years are rounded and often too late in the old quarters, so `modern.py` spreads the round ones.

Left out on purpose:

- The temples of Artemis and Apollo. Strabo names them, but nobody knows where they stood.
- Houses on the islands of If and Frioul but for the castle, the forts, the Hôpital Caroline and what BD TOPO has today. The city's square ends west of Pomègues, and the lighthouse of Planier stands at its edge.
- The harbours of Fos and the airport at Marignane, which lie outside the square.
