# Mycenae and the plain of Argos

The plain of Argos from the farmers of Lerna about 6000 BCE to today, with the four towns that led it in turn: Mycenae, Tiryns, Argos and Nafplio. `uv run atlas derive mycenae`, after fetching `openstreetmap-greece-2026`, `overture-mycenae-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`. It does not use the heights of GHS-BUILT-H: when the city was built the Commission's server was closed, and the file it gave for this tile was a web page.

The middle lies in the open plain, so that Mycenae in the north and Palamidi 19 kilometres south of it are both on the ground. The finer ground lies away from the middle, under Mycenae and the Heraion (`fine` of `MYCENAE` in `derivations/city/place.py`). The stages move between the towns, each with its own `view`.

`geography.yaml` has the `bay`, the shore of the gulf in each age, as a line from the western shore to Nafplio and the height below which the ground south of it was water; the ground that was won from the sea (`fills`); the widths of the streams (`rivers`); the bed of the stream that ran past Tiryns until the dam turned it away (`old_rivers`, `rivers_from`); the walls; the streets; the names on the map; the `towns` with how full each was in each year; the areas that were `excavated`; the fenced `sites`; and how Argos and Nafplio grew (`later`).

In `derivations/mycenae/`, `relief.py` makes the bare ground, which keeps the hills as sharp as the satellites saw them and takes the roofs off the towns. `water.py` makes the gulf of each age. `fabric.py` lays out the houses: those of the Bronze Age and those of the later towns have other lots, before and after 800 BCE, and what one of the `FIRES` ended becomes heaps. `modern.py` takes today's houses from Overture, and `trees.py` plants oaks, olives and the orange groves of the 20th century.

The shapes made for the plain are in `web/src/city/mycenae.ts`: `beehive` (a tomb under its mound, whole, fallen in or grown over), `liongate`, `shaftgraves`, `palatial` (a hall behind its court), `postern` (a vaulted passage in a wall) and `rundbau`.

## Sources

- The walls of Mycenae are traced from "Mycenae fortifications 1st enceinte.svg", "2nd" and "3rd" by Martin Leveneur and its tombs from "Late Bronze Age Tombs at Mycenae.svg" by UndercoverClassicist (both CC BY-SA 4.0), and the walls of Tiryns from "BurchtTiryns2.JPG" by Napoleon Vier (CC BY-SA 3.0), all on Wikimedia Commons. They are set on the ground by what OpenStreetMap's mappers drew.
- Dates and finds: the pages of the Ephorate of Antiquities of the Argolid (argolisculture.gr); Wikipedia's articles on each place in English, German, French and Greek; Jeremy Rutter's lessons 16 to 29 of Dartmouth College on the prehistory of the Aegean; visitnafplio.com on the churches and houses of Nafplio; Kim Shelton on Petsas House; Dickinson College on the citadel.
- The shore: German Wikipedia says that the sea came to about 300 metres from Tiryns for a time in the Early Bronze Age. The lines are drawn by hand from that and from the low ground of today. No published map of the shore was copied.
- People: English Wikipedia gives 30,000 for Mycenae about 1350 BCE, 10,000 for Tiryns about 1300 and 15,000 about 1150. The low figures are our own reckoning, for 100 to 200 people a hectare, and the notes say so. The censuses are from Greek Wikipedia.

## Legends

Perseus, Atreus, Agamemnon, Clytemnestra, Heracles and the Hydra, Danaus and the Trojan War are told as what later Greeks told. The names of the tombs are modern, and the texts say so.

## Not checked or estimated

- The shore can be wrong by a kilometre in every age. The old bay lies on today's ground, which the rivers raised, so its water is drawn up to 6 metres too high at its northern end. The streams keep today's courses and always have water, though they are dry for most of the year.
- Every house before our time, how full each town was, the city wall of ancient Argos, the lower walls of Nafplio, the lower town of Mycenae and the old roads are estimates.
- These places are guesses or right only to about 100 metres: the beehive tomb of Tiryns, the hall and gates of Midea, the stoas and temples of the agora of Argos, the temple of Apollo Lykeios, the gymnasium of Kylarabis, Paliokastro, the Fethiye Mosque, the military hospital, the hall of the national assembly, the Lion of Bavaria and the Kyknos works.
- Heights of buildings that stand only as foundations, and of the round building of Tiryns above all, are reconstructions.
- Sources differ on the Vouleftikon (1550 or about 1730), the dam of Tiryns (13th or 12th century BCE), the cistern of Mycenae, the bastion where Kolokotronis was held, and whether an earthquake or people brought down the palaces. The texts say so.
