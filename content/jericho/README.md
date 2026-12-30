# Jericho

The oasis of Jericho, er-Riha or Ariha in Arabic, from the camps of hunters at the spring about 10,000 BCE to today: `uv run atlas derive jericho`, after fetching `openstreetmap-israel-and-palestine-2026`, `overture-jericho-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. The server of the last two closed in December 2026, so their stored files are needed.

The square is 26 kilometres wide, from the Inn of the Good Samaritan in the west to the Jordan in the east, and from Auja in the north to the Dead Sea in the south. Its middle lies between the mound and the town. The finer ground lies under both, the winter palaces and Hisham's Palace.

All of it lies below the sea. The shared code takes heights below zero as they are, but `City.low` has to be under the lake (-450 here), and code that takes "above zero" for land has to be fed lifted heights, as `relief.py` does.

`geography.yaml` has the mounds with their height in each age and the trenches of the diggers (`ground`), the levels of the Dead Sea, the springs and how much land they watered (`oasis`), the balsam garden, the quarters (`towns`), the outlines of the town of the 1940s, the camps and the settlements (`later`, `dated`), walls, streets and water channels. A year before 3000 BCE is a round ten, because the date's dial goes by tens there.

In `derivations/jericho/`:

- `relief.py` makes the ground of nine ages. Only pieces around the two mounds differ, and the index names them as patches of the finer ground (`patch` in `ground_before`).
- `oasis.py` gives each place its nearness to a spring. `web/src/city/grounds/jericho.ts` repeats the shares of `oasis.levels` as `withered`, and a test compares the two.
- `fabric.py` makes the houses before today's. A house on the mound stands on the ground of its age (`Building.ground`).
- `modern.py` makes today's houses from Overture, `waters.py` the lake, the river and its thicket, and `trees.py` groves, balsam and plantations.

`web/src/city/jericho.ts` has the shapes that no other city has (kind `ariha`): the tower, the house with the plastered skulls, the sunken garden, the bath hall and its shelter, the sugar mill and the monasteries on their cliffs.

## Even-handed

Jews, Christians and Muslims hold places here holy, and Israelis and Palestinians dispute the land. Tell scripture as scripture, and what was dug as what was dug. For the walls of Joshua, name who reads the finds how: Sellin and Watzinger, Garstang, Kenyon, Wood, Nigro. Say who fled, was driven out or was killed, and by whom. Give both names where they differ, and say how most states and Israel describe the status of a settlement. Keep it so.

## Sources

- English, German, French, Hebrew and Arabic Wikipedia on Jericho, Tell es-Sultan, the tower, the plastered skulls, the battle of Jericho, John Garstang, Kathleen Kenyon and Bryant Wood, the winter palaces, Kypros, balsam, Dok and the Mount of Temptation, the monasteries, the synagogues of Jericho and Na'aran, Hisham's Palace, Nabi Musa, the Allenby Bridge, the camps, the earthquakes of 749 and 1927, the war of 1918, Musa Alami, the casino and the settlements.
- The sugar mill: the catalogue page of Loyola University Chicago that its entry links.
- The population figures are in `population.yaml`, each with its article.

## Not checked or estimated

- UNESCO's pages on the mound could not be read, and neither could the published plans of the excavations. The articles describe where a building lay but give no plan, so places inside a site are read from the description and can be wrong by tens of metres.
- The mound's height in each age, the ditch, the line of the first wall between the spots where it was found, and the lines of all later walls are estimates. So is the number of houses.
- The house of the skulls, the room with the niche, the balsam garden, the churches of Byzantine Ericha and the old small mosque stand at guessed places.
- The sizes of the hippodrome, the great pool, the sunken garden, Kypros, Hisham's Palace and the mill are estimates. Those of the Hasmonean palace, the twin palaces, the pavilion, Herod's first two palaces, his joined pool and the bath hall are published.
- How far the water reached in each age is a guess, apart from today's green land and Strabo's hundred stadia of palms. The channels follow the slope and are not surveyed.
- The Dead Sea before 1935 is drawn at one level for all ages. In truth it rose and fell, and about 10,000 BCE the end of Lake Lisan may have stood higher.
- The trench of 2001 around the town, the military bases and most of the thousands of old tombs are left out.
