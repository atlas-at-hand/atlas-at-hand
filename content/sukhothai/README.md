# Sukhothai

The first great kingdom of the Thais, its ruins, and the new town on the Yom 12 km east: `uv run atlas derive sukhothai` (about 4 minutes), after fetching `openstreetmap-thailand-2026`, `overture-sukhothai-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. The middle lies between both towns, and the finer ground around the old one.

The heart of this city is its temples. They come in three kinds:

- 101 landmarks in `landmarks.yaml`. `web/src/city/sukhothai.ts` has the shapes: the tower under a lotus bud (`phum`), the bell-shaped stupa, with elephants or without (`lankan`), the hall of columns (`wihan`), the shrine around a great Buddha (`mondop`), rows of Khmer towers (`prangs`), kilns, gates and single images.
- The lesser temples (`derivations/sukhothai/ruins.py`): the ruins that OpenStreetMap has as outlines, and 143 points of `ruins.yaml` where it has only a point. That file was made once from the points of the extract that lie away from the landmarks; a point beside an outline is left out.
- The crowd of some 200 small stupas at Wat Mahathat, laid out by chance where no outline shows one.

Hardly any temple has a year, so most get one by rule. No source says when each fell to ruin. Landmarks outside the walls fall in 1584, when the people were led away, and those inside in 1793, when the town moved. The lesser ones fall by chance around those years.

The city of wood is an estimate from edge to edge: `towns` in `geography.yaml` has its quarters and how full each was, and `streets` the lanes between the gates and temples. The houses follow Bangkok's rules (`derivations/bangkok/fabric.py`) with the turns of this city. The banks and moats follow OpenStreetMap; the gap in the outer bank at its north-eastern corner is closed by hand. `village_levels` holds for the villages beyond both towns, which lie where today's do.

`derivations/sukhothai/waters.py` lays ponds level into a plain that falls 30 metres to the river, and lets moats follow the ground. `later`, `old` and `burnt` hold the new town: its size in 1938 and 1965, and the market that burned in 1968. A house of today there cannot be older than the fire.

The sources that worked: the English article on the historical park for the great temples, the Thai articles for sizes, the dam, the new town and its fire, and the German one for the restoration. Many English titles of single temples only lead to the article on the park, and "Wat Chetuphon" leads to Bangkok's Wat Pho. The population of 80,000 that guides give for the old city has no source, so it is left out.
