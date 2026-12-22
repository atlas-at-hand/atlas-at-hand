# Antioch

The city of Antioch, today's Antakya: `uv run atlas derive antioch`, after fetching `openstreetmap-turkey-2026`, `overture-antioch-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes 2 to 3 minutes.

The middle of the square lies in the old town, so that the ancient city from the island to the ridge of Mount Silpius is on the finer ground, and Daphne (Harbiye), the monastery of St Simeon the Younger and the southern end of the drained Lake of Antioch on the rest. The harbour town Seleucia Pieria lies outside.

Hardly anything of the ancient city can be seen: mud covers it up to ten metres deep. OpenStreetMap has the wall on the mountain, the citadel, the Iron Gate, a piece of the hippodrome and Kurtuluş Avenue, which follows the great street. The island with its walls, the river's lost eastern arm, the walls in the plain, the public buildings and the aqueduct were read from the plan ["Antioch on the Orontes"](https://commons.wikimedia.org/wiki/File:Antioch_on_the_Orontes_en.svg) by UndercoverClassicist (CC BY-SA 4.0), set on the ground by 15 places that both show, and the medieval gates and the wall by the river from ["Antiochia 1098"](https://commons.wikimedia.org/wiki/File:Antiochia_1098.svg) by محک (CC BY-SA 4.0).

`geography.yaml` has besides the usual parts:

- `river`: the width of the Orontes before it got its bed of concrete, the `arms` that made the island (a wide one, then a silted one), and the `lake`. The river of the past keeps to today's middle line.
- `towns` in two layers. `ancient` quarters keep to a `grid` along the great street or to `island_grid`, and end in 1268. The `later` town lies between today's lanes.
- `antigonia`: one guess at the place of the town before Antioch, on a grid of its own.
- `quake`: the share of the houses that were gone within two years of the earthquakes of 6 and 20 February 2023, for each part of the city, and `elsewhere_gone`. These are estimates after published figures: 70 percent of the homes in the whole city and 80 percent of the old town.
- `containers`: words in the names of the container towns that OpenStreetMap maps, and `rebuilt`: sites where new flats are built.

`river.py` makes the water of each time, `fabric.py` the houses before ours, with heaps after each earthquake and sack (`FALLS`), and `trees.py` the gardens, the grove of Daphne and the olives. `modern.py` takes today's houses from Overture Maps. Its outlines show the city **before** the earthquakes, so a share of them ends in 2023 (with a heap) or by 2025 (taken down). Which ones is drawn by chance. When an open list of the lost buildings appears, put it in place of `after_the_quake`.

The shape made for Antioch is `antiochene` in `web/src/city/antioch.ts`. Its `form` is one of these: `octagon` (Constantine's Great Church), `cross` (a church with four arms), `dam` (the Iron Gate), `bust` (the Charonion), `cave` (the front of the cave church; the look `early` leaves the front out), `nymphaeum` (a fountain wall) and `fallen` (a building after an earthquake, of concrete floors, or of `stone`).

Debated points are told in the texts and not settled here: the years of Shapur's raids, 637 or 638, the numbers of dead of 115, 526 and 1268, how many people lived in the ancient city, where the Great Church, the palace, the church of Cassian and Antigonia lay, and the vote of 1939.
