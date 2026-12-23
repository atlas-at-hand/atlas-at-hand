# Genoa

Genoa in Liguria: `uv run atlas derive genoa`, after fetching `openstreetmap-nord-ovest-2026`, `tinitaly-1.1`, `istat-census-2011-liguria`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap gives today's houses, streets, parks and coast, TINITALY gives the bare ground at 10 metres, Istat's census of 2011 gives the periods in which the homes of each census section were built, and GHSL gives the mean heights of newer houses.

The middle of the square lies above the old port. The port, the hills with their forts, Sampierdarena, Cornigliano, Sestri Ponente with the airport, Pegli, the port of Prà, the valleys of the Polcevera and the Bisagno, Boccadasse and Nervi are inside it.

`content/genoa/geography.yaml` has, besides what every city has:

- `fills`: the land won from the sea, step by step, from the Old Mole of 1134 to the port of Prà. The coast before each step is today's without it, drawn by hand. Many years stand for a whole programme of works.
- `old`: the old town, and `growth`: nine outlines of the town from the first walls to 1930.
- `occupied`: the share of the lots that was built on. It drops after the destruction of 205 BCE, the raid of 935, the plagues of 1348 and 1656.
- `lost`: the quarters that were torn down: Via Giulia, Ponticello, Piccapietra and Via Madre di Dio. `rebuilt` has the years of what stands there now.
- `fires`: the bombs of 1684 and of 1941 to 1944, with a share of the houses each, a guess.
- `walls`: six rings. Those with `osm` follow the map, the others the streets that articles name.
- `streets`: a street that is `whole` has the year it was laid out and takes the place of today's line. The lanes of the old town follow today's map, with one estimated year for each quarter.

In `derivations/genoa/`, `modern.py` gives today's houses their years from the census and lays out the houses before them on the same lots, some of them towers that are cut to 20 metres in 1196. `fabric.py` lays out the first town, the lost quarters, the villages and the farms, `churches.py` the lesser churches, and `trees.py` the woods and terraces of the slopes. `__init__.py` puts it all together. The quays are those of Lisbon, the census is that of Rome, and the villages are those of Naples.

The shapes made for Genoa are in `web/src/city/genoa.ts`: the Lanterna, the cathedral, the churches in stripes, Porta Soprana, Morandi's viaduct and the bridge that followed it, the raised road along the port, the Bigo, the glass ball, the Matitone, the cranes and the fountain of De Ferrari.
