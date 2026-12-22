# Troy

Troy on the mound of Hisarlık, from the fishers of Kumtepe about 4800 BCE to the museum of 2018: `uv run atlas derive troy`, after fetching `openstreetmap-turkey-2026`, `overture-troy-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The site is small, so most of the square is the plain of the Karamenderes (the Scamander), the coast with its tumuli and lost towns, and the tip of Gallipoli with the battlefields of 1915.

`geography.yaml` has the `bay` that the rivers filled: for each age a line where their flats ended and the height below which the ground beyond it was water. It has the `ridge` that kept the Aegean out, Beşik bay (`besik`), the widths of today's streams (`rivers`), the walls of each citadel, the ditches (as banks among the `walls`, and as closed ground in `ditches`), the streets, the names on the map, the towns with how full each was in each year, the areas that were `excavated`, and the ages of the younger villages (`later`).

In `derivations/troy/`, `water.py` makes the sea of each age from those lines and from the height of the ground, and smooths today's dykes out of the plain. `fabric.py` lays out the houses. The Bronze Age town and the Greek city had other streets, so their lots are laid out apart, before and after 800 BCE. The houses that stood in one of its `FIRES` become heaps. `modern.py` takes today's houses from Overture and `trees.py` plants oaks, olives and orchards.

The shapes made for Troy are in `web/src/city/troy.ts`: `megaron` (a long hall with an open porch), `ramp`, `trench` and `horse`. The houses, towers and gates of Troy VI use Hattusa's `hittite`.

## Sources

- The citadel is traced from "Plan Troy-Hisarlik-en.svg" by Bibi Saint-Pol on Wikimedia Commons (public domain), after Dörpfeld, Blegen and Korfmann. It was set on the ground by the walls that OpenStreetMap's mappers drew, which it fits to between 1 and 6 metres. The scale bar in the plan is wrong, so do not use it.
- Dates and finds: Wikipedia's articles on Troy, Hisarlık, Kumtepe, Wilusa, Sigeion, Achilleion, Rhoiteion, Elaeus, Priam's Treasure, the castles and the landings, in English, German and Turkish; Jeremy Rutter's lessons 7, 23 and 27 of Dartmouth College on the prehistory of the Aegean; Livius on the tumuli.
- The debate about the lower city: Jablonka and Rose, and Kolb, both in the American Journal of Archaeology 108 (2004), and German Wikipedia on the Troja-Debatte.
- The shores: what Kayan writes about his cores (the bay was largest 7,000 to 6,000 years ago and Troy I to III lay at its shore), Kraft, Kayan and Erol (1980 and 1982) and Kraft, Rapp, Kayan and Luce (2003), who put the shore some 3 kilometres north-west of Troy about 2,000 years ago, and Strabo. Their figures are not open, so no line was copied. J. M. Cook doubted that the bay reached so deep in the Bronze Age.

## Not checked or estimated

- The shore of every age can be wrong by a kilometre. The bay lies on today's ground, which the silt raised, so its water is drawn up to 9 metres too high at its southern end. The streams keep today's courses.
- The palisade of Troy II, the ditches beyond the traced 600 metres, the whole outer ditch, and most of the Greek city's wall and streets are estimates.
- The places of the theatre, the water mine, the church, the bath of the lower city, the two Roman halls, the wooden horse and the north-east gate are right to between 20 and 100 metres. The palace of Troy VI, the first temple of Athena, the stoa on the agora, the south gate of Ilion, the temples of Sigeion and Elaeus, the church of Yenişehir and the Byzantine chapel are guesses.
- The sizes of the tumuli come from the map or the shape of the ground. İn Tepe, Sivri Tepe and the mounds at Sigeion are not named on the map, and their places are read from bumps in the ground. Hardly any of the tumuli has a date.
- The outlines of the forts of Kumkale and Seddülbahir are simplified, and the bridge of Kemerdere is drawn as a wall without its arch.
- How full each town was in each century is a guess.
