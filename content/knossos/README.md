# Knossos

Knossos with Heraklion, from the first farmers on the hill of Kephala about 7000 BCE to the city of today: `uv run atlas derive knossos`, after fetching `openstreetmap-greece-2026`, `overture-knossos-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

The palace is small, so most of the square is the valley of the Kairatos, the plain and the harbour of Heraklion four kilometres north, the ridge of Juktas with its peak sanctuary, Archanes with Phourni and Anemospilia in the south, and the shore east to Amnisos and Nirou Khani.

`geography.yaml` has the `waters` that people built into the sea (the Venetian mole, the port of 1928, the ferry quays and the marinas), the widths of the streams (`rivers`), the walls of Chandax and of Candia, the remains of the aqueduct, the paved squares, the old streets and the Minoan roads, the fenced ground of the dig (`site`), the names on the map (`quarters`), the towns with how full each was in each year, the ground that was `excavated`, and how far the modern city had grown by a year (`later`).

In `derivations/knossos/`, `water.py` makes the sea of each age: today's coast without the harbour works, and with a strip of land along the shore for the lower sea of the Bronze Age. `fabric.py` lays out the houses of the towns, in the style of their year, leaves heaps where a fire ended them, and keeps the footings of the Bronze Age houses on the ground the excavators cleared. `modern.py` takes today's houses from OpenStreetMap, and where it has none from Overture (`athens/gaps.py`), and gives them years from the growth of the city and from satellites, and heights from the floors the map gives them. `trees.py` plants the olives, vines, pines and cypresses.

The shapes made for Knossos are in `web/src/city/knossos.ts`: `minoan` (walls of plaster and timber under flat roofs, with red columns, as rooms that can be rebuilt in concrete or left as footings), `kouloura` (a walled pit of the west court), `theatral` (the stepped place by the north entrance), `horns` (horns of consecration) and `lobed` (the Morosini fountain). The house style `minoan` is in `city/buildings.py` and `web/src/city/tiles.ts`.

## Sources

- The palace: English, German, Greek, French and Italian Wikipedia on Knossos and the palace of Knossos; the pages of minoancrete.com on the palace, the Little Palace, the Unexplored Mansion, the Royal Villa, the Royal Road, the Caravanserai, Juktas, Anemospilia, Amnisos, Phourni, Vathypetro, Tylissos, Nirou Khani, Poros and Prassa; Jeremy Rutter's lessons 2, 4, 8, 10, 12, 13, 14, 15 and 18 of Dartmouth College on the prehistory of the Aegean; James Baikie, *The Sea-Kings of Crete* (1910, Project Gutenberg 19328), for the sizes Evans published.
- The rooms were placed from the plan that OpenStreetMap's mappers drew over the excavation. Its central court measures 55 by 31 metres against the 53 by 28 of the published accounts, so the blocks here are right to a few metres at best. No copyrighted plan was traced.
- Heraklion: English, German, Greek, French and Italian Wikipedia on Heraklion, the fortifications, the Koules, the siege of Chandax, the siege of Candia, the Kingdom of Candia, the emirate of Crete, Ottoman Crete, the Cretan State, the massacre of 1898, Saint Titus, Saint Mark's, Saint Minas, the Loggia, the Morosini and Bembo fountains, the Archaeological Museum, Nea Alikarnassos and the battle of Heraklion; the city's own history page (heraklion.gr).
- The population figures and their ranges are in `population.yaml`, each with the article that gives it.

## Not checked or estimated

- No Minoan building stands to its old height, so every height here is a guess, and so is every upper floor. The parts drawn in concrete are those Evans rebuilt; where the rebuilt height is itself debated, such as the South Propylaeum, the texts say so.
- The wall of Arab and Byzantine Chandax, the fort of Saint Demetrius, the Sabbionara bastion, the Dermata Gate and the Little Koules are drawn by hand and can be wrong by tens of metres or more. Only the Venetian enceinte, its bastions and the Koules come from the map.
- The Minoan roads to the harbour, to Archanes, to Amnisos and to Tylissos are estimates between their known ends; only the Royal Road is dug out, and only for its first hundred metres.
- The Royal Villa, the Caravanserai, the viaduct, the stepped portico, the Temple Tomb, the tombs of Isopata and Zapher Papoura, the cemeteries and the harbour town of Poros-Katsambas are placed from published distances and directions, so they can be wrong by tens of metres. Each cemetery is drawn as one patch of cleared ground, not as single graves.
- The older coast is a strip of land 70 to 120 metres wide along today's shore. The sea stood some metres lower in the Bronze Age, but the model of the ground holds nothing below the water, so the strip is a token, not a measurement.
- How full each town was in each year is a guess, and the population of the Minoan town is debated by a factor of ten.
- The rivers keep today's courses in every age, and the Kairatos and the Vlychia are drawn as water although they run dry in summer.
- The ground is a model of the surface, so in the old town of Heraklion it is the height of the roofs, and the walls and bastions stand on it.
