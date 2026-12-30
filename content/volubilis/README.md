# Volubilis (Walili) in Morocco

The town on its hill above the Khoumane, from the Mauri to the ruins, with Moulay Idriss Zerhoun beside it: `uv run atlas derive volubilis`, after fetching `openstreetmap-morocco-2026`, `overture-volubilis-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies between the ruins and Moulay Idriss, so that both stand on the finer ground. The fort of Tocolosida is on the coarser one.

Places of the ancient houses, streets and walls were read by eye off the clickable plan of the Volubilis project (https://sitedevolubilis.org/) and the plans on Wikimedia Commons, and fitted to the few outlines that OpenStreetMap has in the ruins. The plans have no open licence for copying their lines, or an unclear one, so only corners of houses were read and the lines are our own. Sizes are those of the texts where they give one.

What the sources disagree on, the texts say: whether the mound is a grave, whether Juba had a palace here, whether the wall of 168 and 169 was built out of fear, the year of the earthquake (before about 425), whose court lay by the river, and whether the quarter by the west gate was an Arab garrison's. The archaeologists found three courts by the river, and two are shown. The places of the Sentissi mosque and of the Jews' house of prayer are uncertain or unknown, and the forts of Aïn Schkor and Sidi Moussa and the old wall of Moulay Idriss are left out for want of a place.

`geography.yaml` has some keys of its own. The `towns` have an `age` (`mauretanian`, `roman`, `walila`, `merinid`, `idriss`), since they lie over each other: quarters of one age share out the ground, and those of another are laid over them. `dug` on a block is the year of its dig, when the feet of its walls come back. The levels of Moulay Idriss end with `now`. `river.brook` is the bed of the Fertassa, which has too little water to show, so only the bushes along it are drawn. `site` is the ground of the ruins, where programs took old walls for houses, so only the visitors' buildings of today count there. `olives` has the share of today's groves that stood in each age, and groves beside them that are gone.

In `landmarks.yaml`, `minor: true` leaves out the name of a landmark. The arcades of the main street are several pieces, of which one has the name. A shape with `level: true` stands on levelled ground.

In `derivations/volubilis/`, `river.py` takes the Khoumane and the Rdom from OpenStreetMap, `fabric.py` lays out the houses before ours, their heaps and the wall feet in the dug blocks, `modern.py` takes today's houses from Overture Maps, and `trees.py` plants the groves, the woods and the bushes by the streams. Houses of Moulay Idriss are laid out by rule between today's lanes, because the outlines hold whole blocks there or nothing.

The shapes made for Volubilis are in `web/src/city/volubilis.ts`, all of the kind `volubilitan`: `basilica`, `arch` (Caracalla's, with its chariot), `capitol`, `arcade`, `gate`, `press` (an olive press), `yard` (low rooms around a paved yard) and `mound`. `standing` is the share of the columns that stand in a ruin.
