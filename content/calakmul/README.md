# Calakmul

The Maya city of Calakmul in Campeche, Mexico, from the first houses of about 550 BCE to the ruins in the forest of today: `uv run atlas derive calakmul`, after fetching `openstreetmap-mexico-2026` and `copernicus-dem-glo-30`.

`geography.yaml` has the `levels` of the plazas against the northern half of the Great Plaza, the reservoirs (`waters`), the floors of plaster (`plazas`), how densely the land was lived in by year and distance (`settled`), how much of the forest was cut (`clearing`), what is kept `open` today, the long wall in the north (`walls`), the raised ways that lead out of the city (`causeways`), and a canal and a trail (`streets`). `landmarks.yaml` draws the buildings. The kinds are Tikal's (`web/src/city/tikal.ts`), the ball court of Mexico City and one of its own, `triada` (`web/src/city/calakmul.ts`): a broad pyramid with one or three stairs and several temples on top, for Structure II. The look `whole` has its roof and red paint, `grass` is a mound under trees, and `ruin` is the bare stone that archaeologists dug out.

`derivations/calakmul/` takes the ground, the houses around courts and the forest from Tikal's derivation. It lists the six buildings of today itself, because nobody lives here and neither Overture Maps nor the satellite pictures of built-up ground are needed. The streams and the road come from OpenStreetMap.

## The ground is an estimate

Copernicus measured the tops of the trees. The forest is taken to stand 14 m high on the dry land and 5 m in the swamps, which puts the Great Plaza at 239.5 m above the sea. A survey gives 240.5 m. The ground can still be wrong by some ten metres in places, and it is the same in every year.

## What is an estimate, and what is left out

- **No plan was traced.** The survey of Folan and his team and the lidar data of 2022 are not under an open licence. The places of the numbered structures I to VIII, XIII to XV, XVII and XX, of Chan Chi'ich, the painted pyramid of Chiik Nahb and the Northeast Group are OpenStreetMap's. The plazas have the sizes that Enríquez and Rodríguez (2005) give and lie between those buildings.
- **Placed by descriptions:** the 17 courts of the nobles and the 12 of the Small Acropolis, whose number is known but not their places, the courts of the Southwest Group, the rows of the market, the painted walk, Structure XII and the ends of the long wall. Structures X, XVI and XVIII are missing because their places or shapes are not told well enough.
- **Structure II:** sources give 120 to 140 m a side and 45 to 55 m of height. 122 by 130 m and 50 m are drawn. The first temples and the pyramid with three temples are known only from tunnels.
- **Water:** 13 reservoirs are known and five are drawn. Two have OpenStreetMap's outlines, one is a hollow in the heights, and two are placed by description. When they were dug is not known. The stream that runs around the city in the rains is OpenStreetMap's. Where the Maya turned it into a canal is not mapped openly.
- **Causeways:** eight are described and four are drawn (Sacbe 3 to 6), as straight lines in the direction that Folan and others (1995) give. Their years are estimates.
- **Houses:** 975 buildings were counted on the 1.75 square kilometres of the centre and 6,250 on 30 square kilometres. The house groups are laid out by chance at about that density, and thinner farther out, where no count is published.
- **People:** Folan's 50,000 is the figure most often given. The low figure of 22,000 is this atlas's own reckoning from the 6,250 buildings. The team that flew the lidar in 2022 calls the density of building astonishing, but gives no new number.
- **Dates:** the stelae have dates, and most buildings do not. Their first years are rounded or estimated, and their texts say so.
- **What is debated is told as such:** whether Chiik Nahb was a market, whether the Kaanul king took part in the war of 562, and why the people left.
