# Philadelphia

The city of Philadelphia with Germantown, Manayunk, Frankford and Camden across the Delaware: `uv run atlas derive philadelphia` (6 to 6.5 minutes with 8 workers on a busy machine), after fetching `openstreetmap-pennsylvania-new-jersey-2026`, `usgs-3dep-13-philadelphia-2026`, `acs-housing-age-2024`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Its story begins in 1500 with the towns of the Lenape.

`content/philadelphia/geography.yaml` has the built-up ground for 16 dates from 1702 to 1945 (`growth`) and the roads out of town that had houses first (`ribbons`). It also has the old bank of the Delaware until 1700, 1768, 1800, 1840, 1897 and 1970 (`river`), the two islands before the city (`islands`), the covered creeks (`canals`), the reservoirs (`dug`), the quarters of works and mills with the share of their blocks that held works (`works`), the wharves of each of these ages (`wharves`), elevated railways and rail yards, the quarters that were cleared (`cleared`), the block burned in 1985 (`burned`), the ground that stayed open (`kept`), the forest of before Penn, the villages and the bridges that are gone. `piers` is the river beyond the bulkhead, where houses by rule never stand. Places are outlines and lines drawn by hand on the frame of today's streets.

In `derivations/philadelphia/`:

- `waters.py` finds today's Delaware and the tidal Schuylkill, and the pool above the dam at Fairmount, and makes the water of each age by London's rules (`london/waters.py`). Creeks narrower than 20 metres do not show in the masks, whose pixels are 13 metres, so they are drawn wider than they were.
- `modern.py` gives today's buildings their years. The census gives by decade when the homes of each block group were built (`importers/acs_housing_age.py`), and the buildings with homes take these decades in the order of the city's growth. All homes from before 1940 are one period, and inside it `growth` gives the year. Other buildings take theirs from satellites since 1975 or from the usual age of their kind. Row houses of a block are joined into rows.
- `fabric.py` lays out the houses before today's along today's streets inside `growth`, as Los Angeles's blocks and London's rows are. A place is reached later the nearer it lies to the edge of the outline that first holds it (Washington's `Reach`), so the town thins out to the west, away from the Delaware. It ends the houses of `cleared` and `burned`, and lays out the villages.
- `wharves.py` runs the wharves and piers out from a line on the bank with the river on its right, and draws the elevated railways and the tracks of the yards.
- `__init__.py` paves the ground between houses once a few of the nearest stand (`DENSE`), since the small streets between the rows are not drawn on their own.
- `trees.py` plants the parks, the squares, the Parkway and the closed forest. The forest stands from 1000 BCE on, so the years before the story begins have it too. Its trees are drawn 16 m apart, much wider than in a real wood, so `Woods` places its stands loosely (`loose`), or they would stand in rows.

The style `rowhouse` (`KINDS` in `derivations/city/buildings.py`, `STYLES` in `web/src/city/tiles.ts`) is the city's own: two or three storeys of red brick with white trim under one roof along the street.

The city publishes outlines of its buildings with heights, and property records with years. Neither is used. Their licence, the "City of Philadelphia License", reserves all rights in the database and does not allow passing it on. `sources/philadelphia.yaml` says so too.

The Lenape town Coaquannock stands on the Schuylkill, north of Center City, where the article `History of Philadelphia` has it. Its name is often given to the whole site of Penn's town, so the place is uncertain.
