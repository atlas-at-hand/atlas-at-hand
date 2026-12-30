# Dubrovnik

The city of Dubrovnik, once Ragusa: `uv run atlas derive dubrovnik`, after fetching `openstreetmap-croatia-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies between the old town and Gruž, so that both are on the finer ground. Lokrum, Daksa, the Ombla up to Rožat, Kupari, Cavtat (the old Epidaurum) and the islets of the first quarantine lie inside the square.

`geography.yaml` has besides the usual parts:

- `shores`: the shallow water between the rock of Laus and the wooded slope, in three parts that fill from the west, and the sea where the Kaše, the piers and the quays of Gruž now stand. `derivations/alexandria/waters.py` makes the sea of each age from them.
- `relief`: ground that the model of the surface does not show, with its height in metres. The model has 30 metre cells and counts roofs as ground. `relief.py` takes the roofs off and then lays these patches on.
- `walled`: the ground inside the walls. Each outline of OpenStreetMap there is cut into lots, and each lot has its own story since 1296 (`old_town` in `modern.py`).
- `placa`: the middle of the main street. Houses along it get the even height that the Republic ordered after 1667.
- `towns` in layers. The town on the rock and the suburb on the slope end with the fire of 16 August 1296.
- `quays`: paved ground that keeps its houses, which a square would clear.
- `left_out`: outlines that are walls or that a landmark draws.

The shape made for Dubrovnik is `ragusan` in `web/src/city/dubrovnik.ts`. Its `form` is one of these: `rondel` (Minčeta and Bokar), `lovrijenac`, `fountain`, `sponza`, `rector`, `chapel`, `church` (baroque, with a `transept`, a `dome` or two `towers`), `house`, `lazaret`, `orlando`, `cross`, `liner`, `boats` and `tram`. The style of its houses is `ragusan` too.

## What the sources disagree on

- **The rock.** Older books make it an island behind a channel. Prelog argued for a peninsula (<https://hrcak.srce.hr/file/327864>), and Rapanić weighed both (<https://hrcak.srce.hr/file/241898>). The map shows a cove open to the east with marsh at its western end. When it was filled is not known. The map does it in steps in 1000, 1150 and 1250, after Krekić, who puts the last filling in the second half of the 13th century.
- **The church under the cathedral.** Its finders dated it to the 6th or 7th century, others to the 9th or 10th. Light dating of its sand in 2025 gave years between the 3rd and the 7th century (<https://www.nature.com/articles/s40494-025-01990-7>), which its authors do not call final. The map starts it in 560.
- **The fort on the rock.** One reading puts its wall in the 5th or 6th century, another in the 9th. Its outline here is a guess.
- **The dead of 1667.** Books give between 3,000 and 5,000. The share of the houses that fell, 72 in 100, is the atlas's own estimate.
- **The siege of 1991 and 1992.** UNESCO's survey found 56 in 100 buildings of the old town damaged and 11 in 100 heavily. The Croatian Red Cross counts 114 dead civilians, and other counts give 82 to 88. The map opens the roofs of 11 houses in 100. Which ones is chance, so an open roof is not evidence about that house.
- **The architect of the Jesuit church** is Andrea Pozzo in most books and Ignazio Pozzo on the town's own pages.

## Years that are estimates

The year of nearly every house, and of the hotels Excelsior, Argentina, Belvedere, Libertas, Lapad and Pelegrin, the bus station, the port office and several bastions, whose texts say so. Pictures of the ghetto, the orphanage and the Hotel Imperial show today's outlines, not those of their first years.
