# Delphi and its valley

Delphi from the cave on Parnassus about 4000 BCE to today, with Krisa, Kirrha, Amfissa, Itea, Galaxidi, Arachova and Desfina around it. `uv run atlas derive delphi`, after fetching `openstreetmap-greece-2026`, `overture-delphi-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`. It does not use the heights of GHS-BUILT-H, since the Commission's server was closed when the city was built.

The middle lies west of Delphi, so that Amfissa and Galaxidi are on the ground with it. The finer ground lies under the sanctuary and the village (`fine` of `DELPHI` in `derivations/city/place.py`).

`geography.yaml` has the `terraces` of the sanctuaries with their heights, the `retaining` walls that hold them up, the `fills` (the old shore of Kirrha), the `rivers`, the walls, the streets, the `sacred_plain` on which no tree stood, the `towns` with how full each was in each year, the areas that were `excavated`, the fenced `sites`, the old middles of the towns (`cores`), how they grew (`later`) and the names on the map.

In `derivations/delphi/`, `relief.py` cuts the terraces into the slope and makes the retaining walls. The bare ground, without the roofs of Amfissa and Itea, comes from `derivations/mycenae/relief.py`. `fabric.py` lays out the houses before ours, `modern.py` takes today's from Overture and draws today's lanes, and `trees.py` plants the woods, the olives and the bare holy plain.

The shapes made for Delphi are in `web/src/city/delphi.ts`: `treasury`, `peripteros` (a round building with columns), `votive` (a gift on a tall shaft), `exvoto` (a row of statues), `stadion` (a stadium on a slope), `castalia` (the springs and the round pool) and `grotto`.

## Sources

- The sanctuaries of Apollo and Athena and the gymnasium follow three plans by Tomisti on Wikimedia Commons (category "Plans of Delphi", CC BY-SA 4.0), set on the ground by what OpenStreetMap's mappers drew.
- Dates and finds: the pages of the Ephorate of Antiquities of Phocis (delphi.culture.gr); Wikipedia's articles on each place in English, German, French and Greek; the tenth book of Pausanias in the translation of the Loeb Library (theoi.com); Plutarch's Life of Alexander (Wikisource) for the lion hunt of Craterus.
- People: the censuses from 1951 on are Greek Wikipedia's. Everything earlier is our own estimate from the size of the ground that was built on.

## Debates, and how the texts tell them

- The First Sacred War is told only by later writers, and the text says that some scholars doubt it.
- Whether a vapour under the temple moved the Pythia: the stage of 325 BCE gives the French diggers who found no cleft, the geologists who found faults and gases, and those who doubt them. The same stage says that some think priests made verses of her words and others that she spoke clearly herself.
- Whether the Mycenaean figurines mean that people worshipped here in the Bronze Age.
- The dates of the treasury of the Athenians, of the altar of the Chians, of the stadium, and of the end of the games.
- The Delphians, Herodotus and Pausanias tell of heroes and falling rocks that drove off Persians and Galatians. The texts give these as tradition.

## Not checked or estimated

- The heights of the terraces, and most heights of buildings of which only foundations are left.
- Every house before our time, the village of Kastri and its lanes, the railways of the dig, the old roads, the shore of Kirrha, and the walls of Kirrha, Amphissa and Chaleion.
- These places are guesses: the hippodrome, the basilicas, Heroon Blum and the western cistern, Apollo Sitalcas, the temple of Athena in Amphissa, the monastery's church and cells, and the ships.
- The round house of Sicyon stands on the place of the later treasury, because nobody knows where it stood. The second small building whose blocks lay there is only named.
- The Mornos Canal, which carries water to Athens along these slopes, is not drawn.
- The ground is today's at all times, so the hollow of the theatre shows before the theatre was built.
- The rivers always hold water and are wider than in truth.
