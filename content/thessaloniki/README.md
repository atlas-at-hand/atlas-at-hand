# Thessaloniki

Thessaloniki from the village on the mound of Toumba about 2000 BCE, through Cassander's foundation in about 315 BCE, to today: `uv run atlas derive thessaloniki`, after fetching `openstreetmap-greece-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

The middle lies south-east of the old town, so that Toumba, Karabournaki, Therme, the hills of Chortiatis, Sindos and the plain that the rivers made in the west are inside the square.

`geography.yaml` has the shores through time, the walls, streets, the straight streets of the first city and the Roman one as `grids` (direction, spacing and the ground they covered), the `towns` with how full each was in each year, the `graves` of the Jewish cemetery, the ground of the two great `fires`, ground that is `bare` or paved without houses, the villages, and the ages of today's quarters (`later`).

In `derivations/thessaloniki/`, `fabric.py` lays out the houses, the rubble after the fires and the rows of graves. `modern.py` gives today's houses their years and draws what stood on their lots before. `trees.py` plants the trees. `__init__.py` puts it all together, keeps the mound of Toumba as high as it is and ends each old street at the sea of its time.

## Sources

- **Walls that stand, churches, baths, streets and houses of today:** OpenStreetMap (ODbL).
- **Walls that are gone, the sea walls and Constantine's harbour:** the lines of the published plans of Georgios Velenis and Adolf Struck, read off to about 30 metres. Struck's plan of 1905 also gives the streets of the lower town before the fire, Antonio Vitali's plan of 1871 the shore before the quay, and the plan of the commission of 1917 the ground that burned.
- **The bay in the west:** the borings of Matthieu Ghilardi and others, as retold in articles on them.
- **Dates and events:** Wikipedia's articles on the city, its buildings, wars and people in English, Greek and French. `stages.yaml` and `landmarks.yaml` name the one used for each.
- **People:** the figures and who gives them are in `population.yaml`.

## Not checked or estimated

- No single house before about 1920 is evidence of a house in that place. How full each quarter was in each century is a guess.
- Where Therma lay is not known. The map draws the villages that were dug out, and a few houses under the later city.
- How large the first city was is debated. The map draws a walled upper town that grew down to the sea. The other view gives it the whole ground of the later walls.
- The walls of about 300 BCE and of the 3rd century CE are drawn on the line of those that stand.
- The shore in the west can be wrong by a kilometre or more, and the shape of Constantine's harbour, its mole and the years in which it silted up are estimates. The sea stands at today's height in every age.
- The hippodrome, the sea side of Galerius's palace, the synagogues, the Talmud Torah, the small mosques and the gates stand roughly in their places with guessed shapes. Eight small mosques stand for more than forty minarets.
- The graves of the Jewish cemetery are rows laid out by rule. Its outline is drawn by hand around the campus of today, at about the 35 hectares that are told. The map takes them all away at the end of 1942, though parts lasted until 1947.
- The heights of today's houses come from their floors where OpenStreetMap has them and are guessed elsewhere, and so are most of their years.
- The villas along the eastern shore and the houses of the refugees stand on today's lots.
