# Palenque

The Maya city of Lakamha' at the foot of the mountains of Chiapas, Mexico, from the first villages by its streams to the park, the town and the railway of today: `uv run atlas derive palenque`, after fetching `openstreetmap-mexico-2026`, `overture-palenque-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. In December 2026 the server of the two GHS sources was closed and answered every file with a web page, so take their stored tiles.

The middle of the ground lies between the ruins and the town of Santo Domingo de Palenque, so that both are on the finer part of it.

`geography.yaml` has the `levels` of the plazas against the Great Plaza, the floors of plaster (`plazas`), the 32 groups of houses with the number that the survey counted (`settled`) and how full they were by year (`ages`), the farms around them (`rural`), how much of the forest was cut (`clearing`), what is kept `open` today, the town and when it had grown how far (`towns`), and the streams, paths, trail and airfields (`streets`; a stream has `surface: water`). `landmarks.yaml` draws the buildings with six kinds of their own (`web/src/city/palenque.ts`): `mansard` (a stepped base with a broad temple of thin walls, doors, a sloping roof and a pierced comb), `casa` (a long vaulted house, alone or around a court), `basamento` (the platform of the Palace, with stairs of their own width on each side), `torre` (the tower), `conduit` (a vaulted channel for a stream, in part fallen in) and `corbel` (a bridge with a pointed vault). Four are borrowed from other cities. `whole` is painted red, `grass` is a mound under the forest, and `ruin` is bare stone. With `kept` a building's vaults never fell.

In `derivations/palenque/`, `relief.py` makes the ground, `fabric.py` the houses of the city and of the old town, `trees.py` the pastures and their single trees, and `modern.py` today's houses. The forest, the floors and the looks come from Tikal's code.

## What is estimated

- Every house of the people. The survey of 1998 to 2000 (Barnhart) counted 1,481 buildings. Its map is under copyright and nothing was copied from it. The groups in the west and the east are placed from its words, which can be a hundred metres off, and so are the temples in them and most streams.
- The ground under the forest. `relief.py` takes 14 metres off the park, which two measurements support, but single places can be wrong by ten metres. Plazas and platforms are set by hand. The ground is the same in every year.
- How many storeys today's houses have. GHS-BUILT-H gives the town a mean height of 10 metres, more than such a town can have, so it only tells the dense quarters from the hamlets.
- How much forest the city cut, and when each part of the plain became pasture.
- The years of many temples. Their texts say so.

## What is left out

The terraces outside three groups, quarries, caves and most graves. The canals of the farmland are not drawn either.
