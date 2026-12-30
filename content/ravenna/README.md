# Ravenna

Ravenna in Romagna with its port of Classe: `uv run atlas derive ravenna`, after fetching `openstreetmap-nord-est-2026`, `tinitaly-1.1`, `istat-census-2011-emilia-romagna`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap gives today's houses, streets, parks and coast, TINITALY gives the bare ground at 10 metres, Istat's census of 2011 gives the periods in which the homes of each census section were built, and GHSL gives the mean heights of newer houses.

The middle of the square lies at the railway station. The old town, Classe, the coast from Porto Corsini to Lido di Dante, the canal and the port, the lagoon of Baiona and the pinewoods of San Vitale and Classe are inside it.

`content/ravenna/geography.yaml` has, besides what every city has:

- `coasts`: the shore of eight years from 500 BCE to 1700. Between two of them it moves in a straight line, and from `coast_of_today` on it is OpenStreetMap's. The points come from the maps in Cirelli 2013 and Abballe, set on today's map by eye.
- `waters`: rivers, canals, moats and basins, each with its years, as a `line` with a width, an `area`, or the names of today's `canals` it follows.
- `marshes`: ground that is part water. `levels` says how much of it stands in pools in a year. Where the pools lie is drawn by rule.
- `streets`: old streets and roads. Their lines follow today's streets and roads between the places they joined. `bridges` stand wherever one of them crosses a river of its time.
- `old`, `growth` and `occupied`: the old town, how far the town reached in some years, and the share of its lots with a house. `early`: the village on piles, Classe, the houses by the fleet's camp and Caesarea, laid out by rule.
- `villages`: the places around the city, laid out by rule until today's houses. `quarters`: names on the map.
- `woods`: the pinewoods band by band, with the years in which each stood.
- `fires`: the bombs of 1944, with the share of the houses they took, a guess.

In `derivations/ravenna/`, `waters.py` makes the sea, rivers and pools of 30 years, `modern.py` gives today's houses their years from the census and puts the houses before them on the same lots, `fabric.py` lays out the village on piles, Classe, the villages and the farms, and `trees.py` plants the pinewoods. `__init__.py` puts it all together.

The shapes made for Ravenna are in `web/src/city/ravenna.ts`: the basilicas of bare brick with their bell towers, San Vitale, the mausoleum of Theoderic, the small churches in the shape of a cross, the round bell towers, the moored warships and the cooling towers.
