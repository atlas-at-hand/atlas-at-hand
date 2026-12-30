# The ground of battles

One file per battle, named after its happening in `content/happenings/`. It says what the ground was like on that day: what grew there, and which waters, villages, roads, woods and works there were. `pipeline/src/atlas/derivations/battlegrounds.py` adds the relief and draws it all as a map, on which the camera may come close. A battle without a file is seen from 60 km up, on the landscape.

The 15 battles that World at War told first have their ground from there (`atlas derive battlefields-2026`), and no file here.

```yaml
id: austerlitz-1805
box: [16.64, 49.06, 16.92, 49.22]        # west, south, east, north. A margin of a quarter round the fighting is enough
cover: ploughland                        # what most of it was: COVERS in battlegrounds.py
cover_basis: December, and Stutterheim writes of ...
openstreetmap: openstreetmap-czech-republic-2026   # the source with today's shapes, if the file uses any
interval: 10                             # optional: metres between contours
smooth_m: 60                             # optional: over how many metres today's heights are smoothed
relief: false                            # optional: draws no heights, where people have dug the hills away since
levelled:                                # optional: younger heaps, pits and tall roofs, taken out of today's heights
  - {name: the waste heap of Seehausen, polygon: [[12.39, 51.404], ...]}
areas:                                   # other covers, in the order in which they are drawn
  - {kind: woods, name: Turas wood, across_m: [2500, 1200], at: [16.68, 49.14], estimate: true, basis: "..."}
features:
  - {kind: water, name: Gulf, sea: true, plus: [[[22.4, 38.8], ...]], minus: [], basis: "..."}
  - {kind: stream, name: Goldbach, osm: ["Říčka"], width_m: 4, basis: "..."}
  - {kind: village, name: Telnitz, at: [16.717, 49.101], across_m: [900, 250], turn: 20, basis: "..."}
  - {kind: road, name: The Olmütz road, line: [[16.6, 49.19], ...], width_m: 9, basis: "..."}
  - {kind: hill, name: Santon, at: [16.765, 49.183], basis: "..."}
notes: ["What was different from today, and what nobody knows."]
sources: [{title: ..., url: ...}]
```

## Rules

- **The ground is that of the day.** Leave out motorways, railways, reservoirs, dykes, harbours and suburbs of later times. A village, road or wood is there only if a source or a named estimate puts it there.
- **`basis` says how each thing is known,** and `estimate: true` marks what is a guess. The panel lists the estimates, and what is drawn as it lies today.
- **One way of saying where:** `at` for a point, `at` with `across_m` for a rough area (`turn` in degrees clockwise), `line`, `polygon`, `osm` for OpenStreetMap's features by name or number, or `sea: true` for the sea beside today's coastline.
- **Old shores:** `plus` adds areas to a water or a wood, as sea that is land today, and `minus` takes some off, as a harbour that was land. Contours and shading stop at the water. Where the coast itself is missing, as beyond a border, `coast` adds lines to it with the land on their left.
- **`from` and `until`** let a thing or a cover come or go during the battle, with times as in the happening.
- **Whose a siege line is** stands in the happening (`lines` there), which takes its place from here by its name.
- **`settlement`** names the town of a `block` of houses. A town of more than 12 blocks gets closed rows of houses along its streets.
- **Kinds** are in `AREAS`, `LINES` and `POINTS` of `battlegrounds.py`. `hill`, `cape`, `sector` and `island` are names alone.
- **A hard winter** has the cover `snow`, or `snow` with its times in the happening if it came or went during the battle. It has the kind `ice` for a frozen sea or lake, and `frozen-river` for a line. Ice is drawn over `water`, so give both `sea: true` and take the open water off the ice with `minus`. How far it reached is nearly always an estimate.
- **Order counts.** `areas` lie below `features`.

## Commands

In `pipeline/`, with the source of the shapes and `copernicus-dem-glo-30` fetched:

    uv run python -m atlas.derivations.battlegrounds check [id]
    uv run python -m atlas.derivations.battlegrounds near <id> [word]     # what OpenStreetMap has in the box, with names and numbers
    uv run atlas derive battlegrounds --release <release>

The first reading of a large extract takes some minutes. After that it is kept in `data/derived/battlegrounds/`. A battle on new ground may need its height tile in `TILES` of `importers/copernicus_dem.py`.
