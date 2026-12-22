# Cahokia and St. Louis

Cahokia, the largest Native city north of Mexico, and St. Louis across the Mississippi, from the villages of about 600 to today: `uv run atlas derive cahokia`, after fetching `openstreetmap-missouri-illinois-2026`, `overture-cahokia-2026`, `usgs-3dep-13-cahokia-2026`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle lies between the two, nearer to Monks Mound, so that the mounds are on the finer ground. Downtown St. Louis is 8 kilometres west of the middle, and Forest Park lies outside. So does the Old Chain of Rocks Bridge in the north, where the city's ground fades into the coarse landscape of the map.

`geography.yaml` has the quarters of the Native city (`early`) and the villages around it with how full each was in each year, the outlines of the towns since 1766 (`growth`), the great fires, and the quarters of St. Louis that were cleared (`lost`, laid out as grids between four corners, and `estates` for the blocks of Pruitt-Igoe). Its waters are the old river, creeks and ponds (`fills`), today's waters that are `natural`, and the years of those that were `dug`. It also has the floods, the palisade and other walls, the streets that are gone, and the names on the map.

In `derivations/cahokia/`:

- `relief.py` takes the mounds and landfills out of the ground model, because the map draws them as landmarks with years.
- `waters.py` makes the water of each age. A pond with `below` fills the low ground of its area.
- `fabric.py` lays out the thatched houses by rule, the houses along today's streets and the cleared quarters.
- `modern.py` takes today's buildings from Overture and gives them years. `roads.py` has the years of the interstates, and `trees.py` plants woods, orchards and parks.

The shapes made here are in `web/src/city/cahokia.ts`: `earthwork` (mounds: platform, ridge, cone or terraced, with a hall on top), `henge`, `thatched`, `post`, `catenary` (the Arch), `deckarch` (the Eads Bridge), `steamboat` and `bottle`.

## Sources

- Dates, sizes and events: Wikipedia's articles on Cahokia, Monks Mound, Mound 72, the Cahokia Woodhenge, the Mississippian culture, the Osage, East St. Louis, St. Louis, its history by period, and one article for nearly every landmark. Each entry links its own.
- The places of the mounds that are left: OpenStreetMap and the shape of the ground in the USGS's elevation model.
- Today's buildings: Overture Maps and OpenStreetMap. The open data site of the City of St. Louis refused our requests, so its years of building are not used.

## Not checked or estimated

- The people of Cahokia left no writing. All names are later ones, and "chief" or "temple" for what stood on a mound is an archaeologist's word.
- Every house, field and wood before 1764, how full each quarter was, and the outlines of the quarters.
- Which mounds stood when. Only a few have years in the articles, and the others take the years of the city's height.
- The places of the mounds of East St. Louis, St. Louis and Mitchell that are gone, to a few hundred metres. Fewer are drawn than there were.
- The western line of the palisade, the old courses of the river and of Cahokia Creek, and the size of Horseshoe Lake. The ponds are today's low ground.
- The water of the floods of about 1200 and of 1844 follows today's ground, with its levees and road banks.
- The growth of the towns, the plans of the cleared quarters and most years of today's buildings. A house that is gone is drawn where houses stood, not as it was.
- Years marked as estimates in `landmarks.yaml`, where no article gave one.
- The interstates' opening years in Illinois are rough, and the streetcars are not drawn.
