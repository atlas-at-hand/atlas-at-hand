# Palmyra

The ancient city of Palmyra and the town Tadmur beside it: `uv run atlas derive palmyra`, after fetching `openstreetmap-syria-2026`, `overture-palmyra-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes 20 to 30 seconds.

The middle of the square lies on the great street by the theatre, so that the ruins, the spring Efqa, the valley of the tombs, the castle and the new town are on the finer ground, and the oasis, a part of the salt flat and the airfield on the rest.

The places of most ruins, tombs and buildings are OpenStreetMap's. The late Roman wall, the known stretches of the outer wall, the village around the Temple of Bel, the first new town, the palm groves and the gardens were read from the map "Palmyre", 1:10,000, that the Bureau topographique des troupes du Levant printed in 1939 (Bibliothèque nationale de France, public domain; on Wikimedia Commons as "Palmyre - btv1b530577789.jpg"). It was set on the ground by places that OpenStreetMap has too.

`content/palmyra/geography.yaml` has besides the usual parts the `oasis`: its spring, its `groves` of palms and gardens, and `levels`, the share of them that was planted in each year. `valley` is a point in the Valley of the Tombs, which OpenStreetMap has as a cemetery and which would else be drawn as a park. `site` are the ruins, where OpenStreetMap has ancient walls as buildings, so only houses with a use of our time are kept there. A quarter with `inside: bel-court` lies in the court of the Temple of Bel, which was a village from about the 10th century to 1932.

`fabric.py` lays out the houses of the quarters. Those that ended when the city was sacked in 273 or when it emptied after 745 become low heaps (`FALLS`). `modern.py` takes today's houses from Overture Maps with a year from the map of 1939 or from satellites. `trees.py` plants the oasis.

The shape made for Palmyra is `palmyrene` in `web/src/city/palmyra.ts`. Its `form` is one of these: `bel` (the Temple of Bel), `temple`, `street` (between two rows of columns; `slope` is how much the ground rises from its front to its back), `court`, `row`, `tower` (a tower tomb), `hypogeum` (the stair of a tomb under the ground), `tetrapylon`, `arch` (with two fronts at an angle), `theatre` and `market`. In a ruin `standing` is the share of the columns that stand. The look `floor` is rubble, for what was blown up in 2015.

Debated points are told in the texts and not settled here: whether Solomon had anything to do with Tadmor, how much Aurelian destroyed in 273, how many people lived here under Zenobia, and whether Ayyubids or Mamluks built the castle.
