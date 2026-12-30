# Shores and river arms through time

The map adds a coarse change in height to the ground of today, so at every date it draws today's coast at the sea level of that date. That is right for rocky coasts and wrong where rivers have built the land, where people have drained or dug it, where hollows lie below the sea, or where an inland sea has a level of its own. Each file here says for one such region where its water was. `pipeline/src/atlas/derivations/shores.py` turns it into images of the distance to the shore, which the map lays over its terrain, and into lines for the arms of the river.

```yaml
id: nile-delta
name: Nile delta
box: [28.9, 29.1, 33.6, 32.6]           # west, south, east, north. The changes fade out towards its edge. No two regions may overlap, but they may touch
sea: [north]                            # every side of the box that the open sea touches. North if left out, and [] for an inland sea
note: ...                               # short, plain sentences in the present tense
method: ...
uncertainty: ...
sources: [{title: ..., url: ...}]       # works that say it, never invented
attribution: ...                        # the credit on the map
openstreetmap: [openstreetmap-egypt-2026]   # the extracts with today's water, as ids of sources/
cells: 64                               # optional: cells of the images to a degree, 250 if left out
cut_rivers: true                        # Natural Earth's rivers that go on outside end at the box, and `rivers` below has them inside it
natural_earth: {rivers: [Syr Darya], lakes: [...]}   # only these rivers, and the lakes that lie in this area, make way for the file. `reeds: true` where the green around the lakes is marsh, not shallow water
wide_rivers: true                       # today's water also holds the rivers that OpenStreetMap draws as areas, for rivers some kilometres wide
reconstruction_until: 8000 BCE          # until then the sea of the terrain's own reconstruction shows

coasts:                                 # in order of time
  - year: 2500 BCE
    line: [[28.9, 30.83], ...]          # the shore from west to east, or from south to north where the first side of `sea` is east or west
    islands: [[[...], ...]]             # land before it, if there is any
    creeks: [[[...], ...]]              # ground in which today's water, if wider than 600 metres, cuts into the land. For `today` too
  - year: 1800
    today: true                         # OpenStreetMap's coast
    moved: [[30.28, 0], [30.37, 1.5]]   # kilometres out to sea from today's, at some longitudes, or latitudes beside an eastern or western sea
  - {year: 1500, map: rce-1500nc}       # all water of a published map: a name in MAPS of derivations/shore_maps.py. `today` is OpenStreetMap's water with its lakes

changes:                                # places between two coasts that changed in one year
  - {name: Grote Waard, year: 1421, area: [...]}      # the coast before shows here until then, and the next one after
  - {name: Haarlemmermeer, year: 1852, area: [...], drained: true, full: 1740}   # a lake that grew to the bed on the next coast's map, by 1740 if `full` says so
dams:                                   # land across the water from a year on, drawn 660 metres wide
  - {name: Afsluitdijk, year: 1932, line: [[5.041, 52.933], ...]}
known: [[3.2, 51.40], ...]              # optional: the ground the file knows. Outside it the terrain's own shore shows

waters:                                 # lakes, lagoons and bays
  - name: Lake Mareotis                 # with `open: true` for a bay without a beach before it, and `traced: true` for outlines traced from a map, which then get no made-up bends
    shapes:
      - {year: 1200 BCE, area: none}
      - {year: 600 BCE, area: [[29.51, 30.90], ...]}   # with `islands: [[[...], ...]]` for land inside it
      - {year: 1990, today: true, area: [...]}   # OpenStreetMap's water inside the area

levels:                                 # lakes that fill a hollow up to a level, in metres above today's sea
  - {name: Lake Moeris, area: [...], levels: [[8000 BCE, 12], [600, -25], [1950, today]]}   # `steps: 3` draws the shore for every 3 metres on the way

rivers:                                 # from the parting to the sea, cut where the water of the time begins
  - {name: Canopic arm, lines: [[[31.24, 30.12], ...]], periods: [[5450 BCE, 900]]}
  - {name: Rosetta arm, openstreetmap: [Rosetta Branch], periods: [[600 BCE, now]]}
  - {name: Lower Tigris, openstreetmap: [Tigris River], area: [...], periods: [[1550, now]]}   # only its course inside the area
```

## Rules

- **A region without a shore**, for a river inland, has `coasts: [{year: 2000, today: true}]` and an extract without a coastline there. `indus-valley.yaml` is one.
- **An inland sea** has `sea: []`, no `coasts` and no `reconstruction_until`, and its water comes from `levels` and `waters` alone. `aral-sea.yaml` and `caspian-sea.yaml` are such seas. So are the lakes of `lake-chad.yaml` and `basin-of-mexico.yaml`. Keep all water of a lake high above the sea more than 0.15 degrees inside the box, because it fades out towards the edge. `openstreetmap` may be empty where nothing says `today`. The level may lie above or below the ocean's. The map shows these seas from any height, and the others only below 12,000 km.
- **Cells.** All images on the screen lie in sheets as large as the largest region's image, so a region wider than about 8 degrees needs fewer `cells`. With fewer than 120 a cell is wider than those of the terrain, and `levels` then follow its average.
- **`natural_earth`** takes out only what it names, also what World at War dates, where the other rivers and lakes in the box should stay.
- **A level** follows the ground of today. A sea floor that rivers have raised or the wind has moved since gives a wrong shore, so compare its area with a published one.
- **`steps`** matters where the ground is flat. Between two levels far apart the shore moves so far that pale ground shows halfway.
- **Between two years** a shore moves evenly. A change within one year, such as a cut dyke, takes two entries a year apart. The distances in the files stop at 30 km, so where a shore moves further than about 50 km, write one or two years in between. Otherwise pale ground that is neither land nor sea shows halfway.
- **From `none` or to `none`** a lake grows from its middle or shrinks to it.
- **A beach** stays between the sea and a lagoon drawn by hand. Today's water comes as it is.
- **Land that rises out of the sea**, as around the Baltic, has maps that `shore_maps_baltic.py` makes from heights and the level of each year. `baltic-1200` is that of 1200 and `baltic-500bce` that of 500 BCE. For a new year add it to `YEARS` there. They exist for the boxes of `malaren.yaml`, `kvarken.yaml` and `oulu.yaml` only.
- **Land below the sea** behind dykes needs nothing special. What these files call land the map draws as land, whatever its height.
- **The box cuts today's coastline** at both ends. An extract ends its coastline a little outside its country, and where the coastline ends inside the box, land and sea become one.
- **A map** needs an open licence, a source record and a reader in `shore_maps.py`. Name it in `attribution`. Rivers narrower than 400 metres are left out of its water, so draw them under `rivers`.
- **What is an estimate is said** in `uncertainty`, or in a comment at the entry.
- Without `natural_earth`, Natural Earth's undated rivers and lakes that lie wholly inside the box no longer show, so the file needs every river the map should have there. With `cut_rivers` that holds for the large rivers that go on outside too, and for the dated ones inside.

## Check and derive

In `pipeline/`:

    uv run python -m atlas.derivations.shores check           # and --links for its Wikipedia articles
    uv run atlas derive world-at-war                          # after a new region, whose rivers it hides
    uv run atlas fetch rce-paleogeography-2.1                 # the maps of the Rhine delta
    uv run atlas fetch sgu-shore-displacement-1.0             # 210 MB, for the Baltic, with nls-finland-dem-10m-2019 (700 MB)
    uv run atlas derive shores --step today                   # 3 to 8 minutes. Reads the regions that are new, or whose box, extracts or names of rivers changed
    uv run atlas derive shores --step shores
    uv run atlas derive shores --step roads                   # keeps the old ways and the modern roads of the release off the water of their time

It needs the extracts that the regions name, fetched, and `atlas.gebco_stream`. An extract ends near the border of its country or state. The coastline must run on to the edge of the box, or land and sea come out as one, so end the box before it stops or name the neighbour's extract too. Then look at every age in pictures: tests do not see a lake that is missing.
