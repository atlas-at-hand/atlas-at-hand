# Pompeii

Pompeii, Herculaneum, Oplontis, Stabiae and the towns under Vesuvius: `uv run atlas derive pompeii`, after fetching `openstreetmap-sud-2026`, `tinitaly-1.1`, `istat-census-2011-campania`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`, the same sources as Naples.

The middle of the square lies 1.6 km north of the ancient town, so that the town, Boscoreale and Oplontis lie on the finer ground, and Vesuvius, Herculaneum, Stabiae and Longola are inside it too.

`content/pompeii/geography.yaml` has the ancient wall, three parts of the town with how full each was (`built`), the parts that were dug out with their years (`digs`), the streets of the undug third (`undug_streets`, estimates), the other ancient places (`early`), the shore of 79 (`fills`), and 42 later towns with their radius by year and the eruptions that struck them (`towns`).

In `derivations/pompeii/`:

- `ancient.py` makes the ancient town. OpenStreetMap maps its streets, the outlines of some 300 houses and shops and 47 km of room walls. The outlines give the houses until 79, lots by rule fill the rest, and the walls stand as ruins (house style `roofless`) from the years of their dig. Where a dug part has no walls in the map, rooms are laid out by rule.
- `modern.py` gives today's houses their years from the census and the size of their town, and the houses before them on the same lots. It also has the years of the railways.
- `fabric.py` lays out the undug part of Herculaneum, Oplontis, Stabiae, Longola and the farms, and `trees.py` plants trees, none of which outlives 79.
- `__init__.py` puts it all together.

The landmark shape `domus` (`web/src/city/pompeii.ts`) draws a house or public building with its atria, gardens and paved courts. Its look `floor` draws only the columns of the courts, for houses whose walls the map has.

The ground is today's at all times: the ash over the town and the older shape of Vesuvius are only told of in the texts.
