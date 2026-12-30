# Vijayanagara

The capital of southern India from about 1336 to 1565, today the ruins of Hampi in Karnataka, from painted rocks of about 1500 BCE to the villages of today: `uv run atlas derive vijayanagara`, after fetching `openstreetmap-india-south-2026`, `overture-vijayanagara-2026` and `copernicus-dem-glo-30`. No satellite record of built-up ground was used, because its server was down, so the years of today's houses are estimates.

The square's middle lies between Hampi and Hospet, so that Anegundi, the temples, the royal centre, Hospet and the dam are all inside. The finer ground lies around Hampi and the royal centre (`fine` in `place.py`).

`geography.yaml` has the `lakes` and the old `river` under the reservoir, the `canals` by their numbers on OpenStreetMap, the walls (`traced` names lines of the map, which `water.lines_of` reads), the quarters with how full each was, the villages, the `bazaar` and the `gaddi` whose people were evicted, the `later` outlines that date today's houses, the fields and the streets. Everything drawn by hand there is an estimate.

`landmarks.yaml` uses shapes made for this city (`web/src/city/vijayanagara.ts`): gate towers (`gopura`), pillared halls (`mandapa`), temples in their courts with `parts` (`koil`), rows of shops (`salu`), the platform of the Mahanavami (`dibba`), palaces of wood on stone (`aramane`, whose look `floor` leaves the stone), the Lotus Mahal (`kamal`), the stables (`gajashala`), baths (`snana`), watch towers (`kaval`), the stone chariot (`ratha`), figures cut from a boulder (`murti`) and stepped tanks (`kalyani`). A tank's year before it was built, or while silt hid it, shows grass over it.

In `derivations/vijayanagara/`, `water.py` makes the river, the lakes and the canals of each age, digs the tanks into the ground and draws the valley under the reservoir. `land.py` finds today's farmland, of which OpenStreetMap has little, by slope. `fabric.py` lays out the houses before ours and lets the city of 1565 stand empty and fall. `modern.py` gives today's houses their years, and `trees.py` plants the trees and lays the boulders, which are a kind of tree in the files.

## Sources

- Places and sizes of what stands are OpenStreetMap's. A. H. Longhurst's *Hampi Ruins* (1917, on the Internet Archive) gives the rest, by direction and distance.
- Robert Sewell's *A Forgotten Empire* (1900, Project Gutenberg) has the reports of Abdur Razzak, Domingo Paes and Fernão Nunes and passages from Conti, Barbosa and Federici.
- The English Wikipedia's articles on Hampi, Vijayanagara and their temples and kings, which cite Fritz and Michell, Verghese and Eaton.
- The evictions follow *Archaeology* magazine, HeritageDaily and UKClimbing, and the dam Wikipedia's article on it.

## Estimated or not checked

- The city walls between the stretches that OpenStreetMap has, and which stretches still stand.
- The place of the great tank of Krishnadevaraya, after Sewell, and its outline and end.
- The places of Ahmad Khan's mosque, the domed gate, the King's Balance, Jambunatha, Onake Kindi, the Ranganatha temple and the gate of Anegundi, and the single houses of the noblemen's quarter.
- What stood on the platforms of the palaces. Few buildings of the royal centre have a date.
- Longhurst and Wikipedia differ on the dates of the Hazara Rama temple (1513 or early 15th century) and the Krishna temple (1513 or 1515). The later research is followed, and the texts give both.
- Which villages are as old as the city, and how many people lived in the bazaar before 2011.
