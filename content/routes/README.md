# Trade routes and long roads

The great routes of history, written by hand: caravan roads, sea lanes, river routes and roads that states built. `pipeline/src/atlas/derivations/trade_routes.py` reads these files, checks them, and finds a likely way over the land or the sea between the stops. The Roman roads and the roads of northern Europe come from data sets instead (`derivations/roman_roads.py`, `derivations/viabundus.py`).

One file per part of the world. First the places that its routes share, then the routes:

```yaml
places:                          # longitude, latitude
  chang-an: {name: Chang'an, at: [108.95, 34.27]}
  dunhuang: {name: Dunhuang, at: [94.66, 40.14]}

routes:
  - id: silk-road                # unique over all files
    name: Silk Road
    goods: [silk, horses, glass, paper]      # the main ones, in lower case
    note: >-                     # 2 to 6 short, plain sentences in the present tense, for any reader
      A web of caravan roads between China and the Mediterranean. ...
    sources:                     # works that say it, never invented. An empty list says that nobody has looked yet
      - {title: "Silk Road (Wikipedia)", url: "https://en.wikipedia.org/wiki/Silk_Road"}
    legs:
      - name: Hexi Corridor      # optional
        way: road                # road: built or kept by a state. track: caravans, herders, porters. railway. river. canal. sea
        periods: [[130 BCE, 23], [73, 150], [640, 760]]   # when it was in use. "now" for today
        certainty: conjectured   # certain: the way itself is known. conjectured: the stops are known. hypothetical: only that there was trade
        stops: [chang-an, [103.8, 36.06], dunhuang]       # ids of places, or points the way passes
```

A leg by `river` may take `arm: Canopic arm` in place of `stops`. It then follows that river of `content/shores/`, for deltas whose arms moved. A leg by `sea` with `straight: true` runs in straight lines from stop to stop, for bays of `content/shores/` that are land today.

## Rules

- **Dates** are strings with an era before year 1 (`130 BCE`) and plain numbers after it (`760`). A leg shows for as long as it was used, not until the state that built it fell. When use stopped and began again, give several periods. Where no source gives a year, estimate it, and let the note say so.
- **Stops are enough.** The program finds the way between them: over land around high ground and water, over sea around the coast, and along the river for `river`. So give the stops the sources name, and extra points only where the way would otherwise go wrong: a pass, an oasis, a strait, the open ocean crossing with the monsoon. For a river, give a point about every 200 kilometres, and for a canal about every 30, since its line runs straight from stop to stop.
- **Every part of the network.** A route with a gap misleads more than an estimate does. Branches are legs of their own.
- **Say what was traded in people too.** Slave trades are named as such, in plain words.
- **What is not known is said.** The note names a debate where there is one, such as how much of a route any one merchant travelled.

## Check

In `pipeline/`:

    uv run python -m atlas.derivations.trade_routes check [file.yaml]

It reads every file, lists faults, and names legs whose stops lie far from land or water. `... check --links` also asks Wikipedia whether each cited article exists.
