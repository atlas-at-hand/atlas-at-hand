# Sparta, Amyclae and Mystras

The valley of the Eurotas from the mansions of the Menelaion to today's town, with the slopes of Taygetos and the palace of Ayios Vasileios. `uv run atlas derive sparta`, after fetching `openstreetmap-greece-2026`, `overture-sparta-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`geography.yaml` has the `rivers` by the width of their beds, the `streams` too narrow for the map's water, the walls, the old `streets`, the area in which the map's paths are the lanes of Mystras (`lanes`), the `towns` with the share of their lots built on in each year, the ground of temples where nobody built (`sacred`), the fenced `sites`, how far the new town had grown by some years (`later`) and the names on the map.

In `derivations/sparta/`, `fabric.py` lays out the houses before ours: the hamlets of the five villages, the heaps of the earthquake and the shells of Mystras. `modern.py` takes today's houses from Overture, and `trees.py` plants the woods of Taygetos, the groves of the valley and the palms of the main avenue. The hill of the acropolis has a second ground until 30 BCE, without the hollow of the theatre (`whole_hill` in `__init__.py`).

The shapes made for Sparta are in `web/src/city/sparta.ts`, all of the kind `lakonian`: the throne of Apollo, his round altar, the terrace of the Menelaion and the round building. `crags` in `web/src/city/grounds/sparta.ts` says from which height Taygetos is bare limestone.

## Sources

- Ancient buildings: the third book of Pausanias (theoi.com, 3A and 3B), the guide of the Ephorate of Antiquities of Laconia to the acropolis (2017), the pages of the Amykles Research Project (amyklaion.gr) and of Diazoma on the theatre, and Wikipedia's articles on Sparta, its sanctuaries, its kings and its wars in English, French and German.
- Lakedaimon: The Byzantine Legacy's page on Sparta, and an excerpt from Sarantos Antonakos's book on Amykles for the Life of Nikon.
- Mystras: the French, English and German Wikipedia, which follow Runciman and Chatzidakis.
- The new town: Greek Wikipedia, the pages of Plytra and of the region on Sparta, and the Piraeus Bank Group Cultural Foundation on the olive museum. The census figures are Greek Wikipedia's.
- Where things stand: OpenStreetMap. The round building, the stoas, the basilica and the temple of Athena were placed by eye after the plan in the Ephorate's guide, which is not copied.

## Debates, and how the texts tell them

- Nearly everything about Spartan customs was written by strangers or centuries later. The stage of 650 BCE says so, and texts name the writer where a claim hangs on one.
- How many people died in the earthquake. Ancient writers say 20,000, and the text says that many doubt it.
- What the text of Xenophon about the cheeses at Orthia's altar has to do with the later floggings, and whether boys died. The text gives Cicero's report as hearsay.
- Whether newborns were thrown into the Kaiadas. The text gives Plutarch's claim and what the bones show.
- When the great basilica was built, and whether it is Nikon's church. Most scholars now say no.
- Whether the Lakedaimonians fled from the Slavs to Sicily, as the Chronicle of Monemvasia says.
- The throne of Apollo: about 560 to 550 or 530 to 520 BCE.
- The width of the theatre: 114 or 141 metres. The map takes the larger one, of the Ephorate's guide.
- The old figure of 40,000 people for Mystras. The panel says that it would hardly fit.

## Not checked or estimated

- Where the houses of the ancient villages stood and how many there were. The villages lie where French Wikipedia puts them after Cavanagh. Their hamlets are laid out by chance.
- The lines of the palisade, of the wall of Nabis and of the late wall but for its southern side, and every street of the ancient and the Byzantine town. Of the wall of Nabis only the length of 48 stades is known, and the line here is somewhat shorter.
- The places of the agora, the Persian Stoa, the council house and the older mansions of the Menelaion.
- The heights and looks of nearly all ancient buildings, above all of the throne, of which little more than foundations is left.
- How full Mystras was in each century, which ruins stand without a roof, the mosque on the palace square, and when churches and palaces were mended.
- When Magoula began. No source that we could read says it, so its houses before 1834 are a guess, like those of the other villages.
- The years of many buildings of the new town, which their texts mark as estimates.
- The Eurotas keeps today's bed, though it flooded Orthia and moved.
- The extent of the woods of Taygetos in each age, every orange and olive grove that OpenStreetMap does not have, and every tree before today.
- Gytheion and Sellasia lie outside the square.
