# Florence

The city of Florence: `uv run atlas derive florence`, after fetching `openstreetmap-centro-2026`, `tinitaly-1.1`, `istat-census-2011-toscana` and `ghs-built-h-r2023a`. OpenStreetMap gives today's houses, streets, parks and river, TINITALY gives the bare ground at 10 metres, Istat's census of 2011 gives the periods in which the homes of each census section were built, and GHSL gives the mean heights of houses built after 1935.

`content/florence/geography.yaml` has the `growth` of the city in eleven steps from the colony in 15 BCE to 1940, the `old` city inside the last walls, the ground of the Old Market with its houses since Roman times (`lost`) and the new blocks there (`cleared`), the streets that the German army blew up in 1944 (`mined`), the village at the ford and Faesulae in `early`, how full the city's lots were in each century (`occupied`), the villages around, the walls of six ages, the bridges with every fall and rebuilding, and the main streets.

In `derivations/florence/`, `modern.py` gives today's houses their years from the census and the growth outlines, and lays out the houses before them on the same lots, some of them towers that lose their tops in 1250. `fabric.py` lays out the first village, Faesulae, the Old Market, the villages and the farms. `churches.py` draws the lesser churches of OpenStreetMap, and `trees.py` plants the parks, the gardens and the olives and cypresses of the hills. The census sections come from Rome's `Census`, and the villages from Naples' `fabric.py`.

The shapes made for Florence are in `web/src/city/florence.ts`: the cathedral, the baptistery, the bell tower, the palaces with merlons and a tower, the churches with a marble, bare or plastered front, the chapel under an eight-sided dome and the Ponte Vecchio.
