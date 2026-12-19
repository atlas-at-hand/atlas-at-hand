# Alexandria

The city of Alexandria, from 1000 BCE to today: `uv run atlas derive alexandria` (a little over 2 minutes), after fetching `openstreetmap-egypt-2026`, `overture-alexandria-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Its codes for old years have steps of 12 years (`old_years`), so that the houses of the walled town, which emptied by 1860, fit.

`content/alexandria/geography.yaml` has:

- `grid`, the streets of Deinocrates as Mahmoud el-Falaki measured them in 1866: a middle, the bearing of the Canopic Way, the distances between the streets and their widths.
- `walls`: the Ptolemaic walls, the Arab walls of about 870 with the stretch that stands in the Shallalat Gardens, Qaitbay's fort, and the Heptastadion as a causeway.
- `shores`: the changes to today's water, in order. Each is an area that was water in some years (`water`) or land (`land`), or a canal as a line of points with widths. A later change wins over an earlier one. They draw the sea between the city and Pharos that silted up into the isthmus, the royal quarter, Antirrhodos and the Timonium that sank in 365, the Corniche and the quays of the western harbour built out over the water, Lake Mareotis and Lake Hadra, and the canals of Schedia and of Muhammad Ali.
- `ancient`: the quarters of the ancient and medieval city with the share of their lots that was built on. Those marked `grid` lie on the blocks of the street grid inside the Ptolemaic walls.
- `villages`, `later` (the modern city's outlines by year, which give today's houses their years), `brick`, `squares`, `gardens`, `streets` and `quarters`.

In `derivations/alexandria/`, `waters.py` makes the water of each age from the changes, raises the land that sank to 2 metres above the sea of its time, and takes away the years in which a house or a tree would stand in water. `fabric.py` lays out the street grid, the houses before ours on its blocks and in the quarters, the villages and the farmsteads. Where the city of the 19th century had reached a lot and today's house came later, `predecessors` puts an older house there until it. Today's houses and lesser mosques come from Cairo's `modern.py` and `mosques.py`, with Overture's file for Alexandria. `web/src/city/alexandria.ts` has the lighthouse and the tilted roof of the Bibliotheca Alexandrina.

The Copernicus tile east of 30 degrees east is not in the shared source, so the ground in the eastern strip, from Sidi Bishr to Montaza, takes the heights of its western edge (`waters.filled`). Heights are relative to the sea of today (EGM2008). The ancient remains in the Eastern Harbour lie 5 to 7 metres under it, and the land they stood on is drawn at 2 metres above the sea of its time, which is an assumption.
