# Washington

The city of Washington with Georgetown, Alexandria and Bladensburg: `uv run atlas derive washington` (7 minutes), after fetching `openstreetmap-dc-maryland-virginia-2026`, `dc-historic-buildings-2017`, `usgs-3dep-13-2026`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. Its story begins in 1500 with the villages of the Nacotchtank on the Anacostia.

`content/washington/geography.yaml` has the built-up towns for 8 dates from 1765 to 1900 (`growth`) and the suburbs for 4 more to 1970 (`later`). It also has the Potomac flats, Hains Point, the Anacostia flats, Columbia Island and Gravelly Point as water until they were filled (`river`), the Washington City Canal as a line with its width (`canals`), the basins, pools and reservoirs (`dug`), the quarters cleared for Union Station, the Federal Triangle, Foggy Bottom and Southwest (`lost`), the corridors burned in 1968 (`burned`), 23 forts of the Civil War (`forts`), the villages and the bridges that are gone.

In `derivations/washington/`:

- `waters.py` finds today's Potomac and Anacostia among OpenStreetMap's rivers and makes the water of each age by London's rules (`london/waters.py`), with the canal as a basin as wide as it was. It also counts the Reflecting Pool and the other large basins as water, which `city.land` leaves out, and lays the ground under the rivers flat at the tide's height, measuring each cell's distance to them on a finer grid, since London's levelling took minutes on the Potomac's banks.
- `modern.py` gives today's buildings their years. Inside the District most have one from the DC Historic Preservation Office's records, which `importers/dc_historic_buildings.py` reads: a permit year, or the year of the first map that shows a building, which it spreads over the years before. A building of the old city without a record is older than the permits of 1877, unless it is large, when it is the government's of 1900 to 1966. In Virginia and Maryland the year comes from `later` or from satellites after 1980.
- `fabric.py` lays out the rows of houses before today's along today's streets inside `growth`, of wood first and then of brick, as London's are. It ends houses in the corridors of 1968 and lays out the villages and the towns of the Nacotchtank.
- `forts.py` draws each fort as a bank of earth with a ditch, around a trace with its corners pushed out. The traces are estimates.
- `trees.py` plants the parks, the gardens of `gardens`, the elms of the Mall, the forest before the plantations and the trees of the suburbs.

The ground is USGS's 3D Elevation Program at 1/3 arc-second (`importers/usgs_3dep.py`), the bare earth. The C&O Canal and Rock Creek are narrower than the shore masks' pixels of 13 metres, so they do not show as water. The Washington Monument is an `obelisk` with `base: false`, which stands on the ground without a pedestal.
