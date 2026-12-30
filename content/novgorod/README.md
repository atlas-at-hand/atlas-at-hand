# Veliky Novgorod

The town of Novgorod: `uv run atlas derive novgorod` (about 2 minutes), after fetching `openstreetmap-northwestern-russia-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It begins in 750 with the farms by Lake Ilmen and the hill of Rurikovo Gorodishche.

`geography.yaml` holds what is drawn by hand:

- `streets` are those of a plan of 1756, laid on today's map through churches and towers that still stand. They serve from the 10th century until 1785, since only the few streets that were dug are known for certain. `sides` are the town's two halves inside the ramparts.
- `town` says when the homesteads reached a place, and `lived` which share of them people lived on in each year. `large` is where the plots were of 1,200 to 2,000 square metres, as the digs found them.
- `fires` are the great fires of the chronicles and the war of 1941 to 1944, each with the share of houses it took. Where a chronicle names an end of the town, the outline is that end.
- `growth` draws the regular town of the plan of 1778 and what came around it, and `eras` when most of the houses without a year were built.
- `walls` has the Detinets of oak, stone and brick, the rampart with its ditch, the timber walls on it, the Small Earthen Town and the six bastions of 1701. A rampart's ditch always lies away from the town (`_outward` in `derivations/novgorod/__init__.py`).
- `bridges` has the Great Bridge in its two places, the bridge of boats of 1477 and the timber bridge on stone piers that was blown up in 1944.
- `lost_churches` are 26 churches of the plan of 1756 that are gone. Their size, look and years are estimates.

`derivations/novgorod/fabric.py` cuts the old town into fenced homesteads (`homesteads`) and lines the streets of the regular town with houses (`lined`). A fence is a thin ring in the dark style `tent`, which has no windows, and the houses inside it are `swedish_log`. `modern.py` gives today's houses their years. The Volkhov and Lake Ilmen lie as today in every age; only the canal of 1803, the rowing canal, the old arm of Lake Myachino and the Fyodorovsky brook change. Fires, villages and fields are Umeå's, the walls Moscow's, the blocks, bridges and trees St Petersburg's, and the trees are the northern mix.

The town has 127 landmarks and 33 stages. `web/src/city/novgorod.ts` draws three new shapes: the monument to the Millennium of Russia, a wall of bells and churches of logs. The Russian church of `web/src/city/moscow.ts` can now have three domes, domes like helmets, a middle dome of another colour and a tower for the stairs, as the oldest churches of the town have. Churches of the 12th to the 15th century have the look that restorers gave them back after the war.
