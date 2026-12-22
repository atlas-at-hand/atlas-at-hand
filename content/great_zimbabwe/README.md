# Great Zimbabwe

Great Zimbabwe near Masvingo, from farmers on a granite hill about the year 300 to the return of the last soapstone bird in 2026: `uv run atlas derive great_zimbabwe`, after fetching `openstreetmap-zimbabwe-2026`, `overture-great-zimbabwe-2026` and `copernicus-dem-glo-30`. The branch and the source of today's houses are written with a hyphen, everything else with an underscore.

The middle lies 2 km north of the hill, so that the ruins lie on the finer ground and Lake Mutirikwe, the villages in the south and Morgenster on the rest. Masvingo, 19 km to the north, does not fit. The site lies about 1,100 m up, and the ground is stored from 700 m (`City.low`, `City.base`).

`walls.yaml` has the dry-stone walls as lines, in 15 groups. `geography.yaml` says in `stones` when each group was built, how high it stood, when its people left and what is left. It also has the settled ground of each period (`towns`), the clay pits that held water (`pits`), the rivers that the lake drowned (`rivers`, `dam`), the homesteads of each age (`homesteads`) and the villages of about 1902 (`villages`), the paths of the city (`streets`), the places where footpaths end (`hubs`), and the years of today's roads (`ways`).

In `derivations/great_zimbabwe/`, `stones.py` builds the walls: whole while people lived among them, and then as low uneven ruins. The Great Enclosure's outer wall keeps its height, which differs from place to place after Hall's list. `fabric.py` lays out the round houses in groups with yards between them, and the homesteads with their cattle pens. `ways.py` leads a footpath from each homestead to an older one or to the city, and gives today's roads their years. `water.py` fills the pits from 1050 to 1650, and the lake from 1960. `modern.py` takes today's houses from Overture and leaves out what computers took for houses inside the ruins. `trees.py` plants the open woods, thinner while the city stood.

The shapes made for this city are in `web/src/city/zimbabwe.ts`: `daga` (a round house of clay under thatch, whose floor is left as a ruin), `stonecone` (the solid conical tower), `monoliths` (standing stones, with soapstone birds or without) and `boulders`.

## Sources

- The walls and the pits: figure 6 of I. Pikirayi and others, "Climate-smart harvesting and storing of water: The legacy of dhaka pits at Great Zimbabwe", Anthropocene 40 (2022) 100357, CC BY 4.0. The figure has a grid of degrees, so a line can be put on the ground to about 3 metres. One pixel is 1.2 by 1.3 metres.
- The settled ground and the number of people: S. Chirikure and others, "What was the population of Great Zimbabwe (CE1000 - 1800)?", PLoS ONE 12 (2017) e0178335, CC BY 4.0. Its figure 2 is drawn on a distorted base, so its areas were moved by hand to the grid of the walls.
- Measurements: R. N. Hall, "Great Zimbabwe" (1905), in the public domain, from Project Gutenberg. He cleared the ruins from 1902 to 1904, and with them much of what later diggers needed. He believed that foreigners built the city, which is wrong; only his measurements and what people told him about the 19th century are used.
- The story: Wikipedia's articles on Great Zimbabwe, the kingdom, the birds, Khami, Mutapa, the Rozvi and the archaeologists, and news reports on the monument and on the bird that came back in 2026.

## Not checked or estimated

- Nearly every house is an estimate, and so are the homesteads, the pens, the footpaths and the woods. The city has about 1,800 houses at its largest, for some 6,000 to 8,000 people, between the low count of the study of 2017 and its upper limit of 10,000.
- The years of the walls are estimates inside the centuries that are published for each group. Hall's heights are of 1902, after some walls had lost their tops. The perimeter walls' first height is a guess.
- The clay houses that mark the named enclosures stand where there is room, not where a floor was found.
- The posts with birds stand in the eastern enclosure, where most were probably found, but nobody knows the place of each.
- The villages of about 1902 lie as many miles from the ruins as Hall says, so they can be wrong by half a kilometre.
- The rivers under the lake are drawn roughly, and the ground there is as level as the lake.
- Hardly any building of today has a year.
