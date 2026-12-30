# El Tajín

The city of niches and ball courts in the hills of northern Veracruz, Mexico, from the first villages between its two streams to the ruins, Papantla and the oil town of Poza Rica today: `uv run atlas derive el_tajin`, after fetching `openstreetmap-mexico-2026`, `overture-el-tajin-2026`, `inegi-mdt-5m-el-tajin`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. In December 2026 the server of the two GHS sources was closed and answered every file with a web page, so take their stored tiles.

The middle of the ground lies 1 km north-west of the Pyramid of the Niches, so that Papantla and Poza Rica are on it too.

`geography.yaml` has the `levels` of the plazas and terraces above the sea, the floors of plaster (`plazas`) and the ground worn bare around them (`trodden`), the first village (`first`) with the forest cut around it (`early`), the hills where people lived with the largest number of homes on each (`hills`), the hamlets around the city and those of the Totonacs after it (`rural`), how much of the forest was cut (`clearing`), what archaeologists cleared again (`open`), Papantla, Coatzintla and Poza Rica before today's outlines (`towns`), the villages of today with their houses by year (`villages`), the retaining wall of Tajín Chico with the height of its `top`, and the streams, ways, trail and railway (`streets`; a stream has `surface: water`).

`landmarks.yaml` draws nearly all buildings with one kind of its own, `tajin` (`web/src/city/tajin.ts`), in five forms. A `pyramid` has tiers, whose walls carry `niches` so many metres apart, stairs with frets, and on top a `temple`, or a `hall` with `piers` under a slab of concrete as in Tajín Chico. A `court` is a ball court with its two long walls and its `panels`. `fret` is the wall of the Great Xicalcoliuhqui, `stalls` a market and `volador` the pole of the voladores. `early` is earth and palm leaves, `whole` is painted, `ruin` is bare stone, for some generations after the fall and again since the excavations, and `grass` is a mound under the forest. `lift` puts a building on a platform that is a landmark of its own.

In `derivations/el_tajin/`, `relief.py` makes the ground, `fabric.py` the homes and the old towns and `modern.py` today's roads. The forest is Tikal's, and the pastures and today's houses are Palenque's.

## What is estimated

- Every house of the people. The sources say that homes stood on terraces and low hills beyond the streams, one to three rooms around a yard, most of them in the south. No list or open plan of them was found.
- Who lived here and when each building was raised. Sources differ by a century or more, and the texts say so.
- Heights of the buildings but for the Pyramid of the Niches, and all their upper parts. INEGI's ground has no pyramids.
- The places of the mounds outside the park that OpenStreetMap does not have, read by eye from a sketch map: the north-east, the north of Tajín Chico, the balconies, the southern quarter.
- The streams between the great buildings, all paths of the city, the stalls of the market.
- How much forest the city cut, when the land became pasture, and the size of the towns before 1975.
- The course of the narrow railway from Cobos to Furbero, which follows only its known stops.

## What is left out

The low walls of the terraces on the hills, the small buildings inside the Great Xicalcoliuhqui, the drains, the quarries, the graves and six of the 20 ball courts, whose places were not found in an open source.
