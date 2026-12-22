# Varanasi

The city of Varanasi: `uv run atlas derive varanasi` (2 minutes), after fetching `openstreetmap-india-central-2026`, `overture-varanasi-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap has few of today's houses, so they come from Overture.

The middle of the square lies west of the old city, so that Sarnath in the north, the plateau of Rajghat, the university in the south and the fort of Ramnagar across the river are all inside it.

`content/varanasi/geography.yaml` lists every ghat from south to north with the year it was built in stone. It also has the `lakes` that were drained in the 1820s, the bank of `sand` across the river, the towns with how full each was in each year, the outlines of the `later` city, the `shrines` (how many small temples stood in an area between two years, which are placed by rule), the villages, the old streets and the `avenues` of the cantonment and the university.

In `landmarks.yaml` a landmark can have `ghat`, the name of a ghat from that list, instead of a place and a size, or `above`, the ghat over whose steps it stands.

In `derivations/varanasi/`, `river.py` makes the Ganges, the lakes and the sand. `ghats.py` shapes the high bank and lays a flight of steps from halfway to one neighbour to halfway to the other, with plain palaces by rule over those that are not in the list `open`. `fabric.py` lays out the houses before ours, `modern.py` gives today's houses their years and heights, `temples.py` makes the lesser temples and `trees.py` plants the trees. `__init__.py` puts it all together. Much of it uses the code of Agra, Delhi and Cairo.

The shapes made for Varanasi are in `web/src/city/varanasi.ts`: the steps (`ghat`), the palaces on their blank walls over the river (`mahal`), the temples under clustered spires (`nagara`), and Sarnath's Dhamek stupa (`dhamek`), terraced mound (`chaukhandi`) and pillar (`lat`), and the bridge of flat steel trusses (`trussed`).
