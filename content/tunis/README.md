# Tunis and Carthage

Carthage and Tunis: `uv run atlas derive tunis` (3 minutes), after fetching `openstreetmap-tunisia-2026`, `overture-tunis-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It starts in 850 BCE, before Carthage, and the medina of Tunis has been lived in since 698, so the older cover has codes up to today (`OLD_YEARS`).

The two cities lie 15 km apart, on either side of the Lake of Tunis. The middle lies over the lake, halfway between the Zaytuna and the Byrsa, so that both lie 7.5 km from it, with the Bardo in the west and Sidi Bou Said, La Marsa and Gammarth in the north-east inside the 13 km. Neither city wins: the finer ground in the middle falls on the lake, which costs little, since the ground model has cells of 30 m.

`content/tunis/geography.yaml` has:

- `fills`, land won from the water, which was water until its year: the bay of Ariana that the Medjerda's silt closed (an estimate), the Marine quarter, the port of Tunis, the banks of the canal across the lake, a dike in the north lake, Les Berges du Lac and the quays of La Goulette. Where an entry has `widen`, the land won is a strip that wide along today's shore.
- `dug`, water that was land until its year: the two harbours of Carthage, dug about 200 BCE.
- `grid`, the streets of Roman Carthage from 29 BCE to 698, drawn from their crossing on the Byrsa, their turn and the size of the blocks.
- `walls` and `aqueducts`, drawn by hand where they are gone, and OpenStreetMap's where they stand.
- `towns` in three `layer`s that lie on the same ground in turn: `punic`, `roman` and `tunis`. Each has a `style`, which `fabric.py` turns into houses, and a share of its lots built on in each year.
- `villages`, `later` (the ground with houses by 1881, 1910, 1935 and 1956), `ville`, `villas`, `crowded`, `squares`, `gardens`, `orchards`, `olives` and the names on the map (`quarters`).

In `pipeline/src/atlas/derivations/tunis/`:

- `waters.py` makes today's sea and lakes from OpenStreetMap, and the water of each age from `fills` and `dug`.
- `fabric.py` lays out the houses before ours: Punic Carthage, Roman Carthage on its grid, the medina between today's lanes, wall to wall around their courts and filling from the middle by patches, the Hara, the Kasbah, the graves of the Jellaz and the villages.
- `modern.py` gives today's outlines from Overture their years and looks. Inside the medina only outlines with a name or a use are kept, and the houses there come from `fabric.py`, standing until today.
- `trees.py` plants the parks, the avenues, the gardens, the orchards, the olive groves and the trees in the courts of old houses.
- `__init__.py` joins it all and draws the Roman streets.

The lesser mosques of today come from `fez/mosques.py`, under flat white roofs. `web/src/city/grounds/tunis.ts` holds the fields, the marsh and the paving through time.
