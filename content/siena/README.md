# Siena

Siena in Tuscany: `uv run atlas derive siena`, after fetching `openstreetmap-centro-2026`, `tinitaly-1.1`, `istat-census-2011-toscana` and `ghs-built-h-r2023a`. OpenStreetMap gives today's houses, streets and parks, TINITALY gives the bare ground at 10 metres, Istat's census of 2011 gives the periods in which the homes of each census section were built, and GHSL gives the mean heights of houses built after 1935.

The middle of the square lies on the Campo. Monteriggioni, Montaperti, Cuna, Belcaro, Pontignano and Lecceto are inside it.

`content/siena/geography.yaml` has, besides what every city has:

- `old`: the ground inside the last walls, and `growth`: ten outlines of the town from the colony to 1940.
- `occupied`: the share of the lots that was built on in each century. It drops after the plague of 1348.
- `early`: the Etruscan settlements on the two hills.
- `emptied`: quarters inside the last walls and at the gates that were lived in before the plague and are gardens now. Articles name the quarter of Santa Maria, the valley of Follonica and the suburb of Camollia. The rest, and all the numbers, are estimates.
- `cleared`: the blocks of the old ghetto that were torn down in the 1930s.
- `walls`: the rings of the walls. The last one follows OpenStreetMap, and the older ones are placed by the gates and streets that articles name. No Roman wall is drawn, because its course is disputed.
- `drawn`: areas of OpenStreetMap that a landmark draws as a part of itself, such as the bell towers.

The ponds of the hills are drawn from 1955 (`PONDS` in `derivations/siena/__init__.py`), an estimate, because the map has no years for them. Car parks, garages and market halls without a year are drawn from a year between 1930 and 1990 (`HALLS_FROM` in `modern.py`).

In `derivations/siena/`, `modern.py` gives today's houses their years from the census and lays out the houses before them on the same lots, some of them towers that lose their tops around 1549. `fabric.py` lays out the Etruscan settlements, the quarters that emptied, the villages and the farms, and `trees.py` plants the gardens inside the walls and the hills. `__init__.py` puts it all together and lays the floor of the Campo on the ground. The lesser churches are those of Florence, the census is that of Rome, and the villages are those of Naples.

The shapes made for Siena are in `web/src/city/siena.ts`: the striped cathedral, the nave that was given up, the town hall and its tower, the brick shell of the Campo, the gates and the fountain houses. The churches of brick and the palaces with merlons are those of Florence with `brick: true`.
