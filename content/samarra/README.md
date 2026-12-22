# Samarra

The caliphs' city of Samarra and the town around its shrine: `uv run atlas derive samarra`, after fetching `openstreetmap-iraq-2026`, `overture-samarra-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes 2 to 3 minutes.

The Abbasid city ran for more than 40 kilometres along the Tigris, and the drawn square is 26 kilometres wide. Its middle lies so that the Great Mosque with the Malwiya, the palace of the caliphs, the shrine, today's town and al-Mutawakkil's mosque of Abu Dulaf are all inside. That leaves out al-Ja'fari in the north, by one kilometre, and Balkuwara, Tell es-Sawwan and the octagon of al-Qadisiyya in the south, by 2 to 6. The stages say so where they name them.

`landmarks.yaml` follows the catalogue of A. Northedge and D. Kennet, *Archaeological Atlas of Samarra* (2015), which the British Institute for the Study of Iraq offers as a PDF. All rights in it are reserved, so it is only a reference for single facts: where the south-western corner of a site lies, how long its sides are, its date and what was found. No plan of it is traced. Its points are the south-western corners of the sites, not their middles. The direction in which most buildings are turned, and what stood inside their walls, is estimated after the few that were dug.

`geography.yaml` has the river before the barrage of 1956 (`river.lake.bed` and `arm`), the canals, the racecourses (`tracks`), the quarters with their share of lots lived on in each year, the walls, gardens and streets. The catalogue gives the lengths of the racecourses, and the lines drawn here come within 4 per cent of them. `site` keeps the ruins free of the houses that programs saw in their banks.

In `derivations/samarra/`, `river.py` makes the water of each age, `fabric.py` the houses before ours, the low banks they left and the banks of the racecourses, `modern.py` today's houses from Overture Maps, and `trees.py` the palms. The shapes made for Samarra are in `web/src/city/samarra.ts`: the spiral tower (`malwiya`), long walls with half-round towers around halls, courts and mosques (`samarran`), the Public Gate (`amma`), the tomb with eight sides (`sulaybiyya`) and the mound at the racecourses (`viewmound`).

Told and not settled in the texts: which ruin belongs to which name, whether the Qubbat al-Sulaybiyya is al-Muntasir's tomb, whether al-Huwaysh is Sur-marrati, how the imams died and whether al-Askari had a son, who bombed the shrine, and whether the town wall is of 1785 or 1834. Where Sunni and Shi'a Muslims disagree, the text says who holds what.

Guesses about the houses, beside the levels: when al-Mutawakkil's northern city was left in 861, its houses stand empty on the map until the 870s. The banks of the caliphs' houses end where the pilgrim town took the ground from 944 on, and where three houses of today stand close by. Around the shrine today's outlines are few, so the older houses there go one by one between 1960 and 2014; which year each went is not known.

Two figures were read only in the summary a search engine showed, because the pages refuse automated requests: the highest estimate for the caliphs' city (A. Northedge, "Calculating the population of Samarra", 2022, and the volume at doi.org/10.1007/978-3-031-48561-9), and the fifteen sides and four gates of the town wall (*Handbook of Mesopotamia*, vol. III, 1917).
