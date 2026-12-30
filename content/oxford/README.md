# Oxford

The city of Oxford: `uv run atlas derive oxford` (about 5 minutes on a busy machine), after fetching `openstreetmap-oxfordshire-2026`, `ea-lidar-composite-2022` and `ghs-built-s-r2023a`. OpenStreetMap gives today's houses, streets, parks and rivers. The ground and the heights of today's roofs are England's laser survey at 2 metres. GHSL gives the years of each hectare built after 1975.

`content/oxford/geography.yaml` has the `zones` where today's buildings take their years by rule, the settlement before the burh in `early`, the `districts` with the share of their lots built on in each year, what fires, the sack of 1009, Stephen's army, the Civil War and the clearing of St Ebbe's `destroyed`, the villages, the waters `dug` later, the walls and the bridges. Some keys are Oxford's own:

- `streets_since` gives a year and a width to the streets of the town by their names in OpenStreetMap, within `streets_near` metres of Carfax, and `roads_since` to the roads of the 20th century. `old_roads` are country roads that suburbs lie along today. Outside the suburbs every road down to `unclassified` counts as old and is a track of earth from 1200 to 1880.
- `streams` are the narrow arms of the rivers, by name, drawn as strips of water, because the map draws its water in cells of 13 metres. Water narrower than 12 metres is taken out of those cells.
- `pits` is the year from which every still water not listed in `dug` counts, since nearly all of them are gravel pits.
- `mound` is the foot of the castle's mound. A second ground without it shows until 1071 (`ground_before`).
- `bridge_years` and `bridge_widths` give the bridges of OpenStreetMap their years and widths by name, or by number where the map gives no name. The rest take the width of their kind of road.
- `railway` is the year from which the lines show.

`dated.yaml` has the years of single buildings by their OpenStreetMap number, and the `grounds` of the colleges and other large owners with the share of their buildings from the years `since` and `later`.

In `landmarks.yaml`, `parts` joins several buildings of OpenStreetMap into the one that `osm` names. The kind `quad` draws a college, hall, chapel or church on its outline with battlements, buttresses, tracery, courts with grass and towers, and `camera` the Radcliffe Camera (`web/src/city/oxford.ts`).

Heights of spires need care, because the laser of 2 metres misses a thin tip. The survey sees 49 m at St Mary's, whose article says 58, and 33 m at Nuffield, whose flèche reaches 46. It sees 38 m at Tom Tower and at All Saints, drawn 43 and 45, and 40 m at the cathedral, drawn 44. The spires of Exeter's chapel (45 m) and of St Philip and St James (44 m) are estimates. Magdalen Tower's article says 44 m, its parapet lies at 36 in the survey, and the pinnacles make up the rest.

In `derivations/oxford/`, `lidar.py` reads the survey, `waters.py` makes the water of each age, `ways.py` the streets, country roads, streams, bridges and the lawns between today's buildings with their years, `modern.py` today's houses, `fabric.py` the houses before them and `trees.py` the trees.

Most texts rest on the Victoria County History of Oxfordshire, volume 4 (1979), on British History Online, and on Wikipedia. The Victoria County History's maps are under copyright and were not copied.
