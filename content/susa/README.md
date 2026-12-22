# Susa and Shush

The city of the Elamites and of the Persian kings, and the town beside it: `uv run atlas derive susa`, after fetching `openstreetmap-iran-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes two to four minutes.

The middle of the square lies between the Acropolis and the Royal City. The four mounds, the tomb of Daniel, the Shaur, today's town and the plain from the hills beyond the Karkheh to the Dez are inside it. Chogha Zanbil, Haft Tepe and Ivan-e Karkheh lie outside or on its very edge, so they are only told of.

The ruins of the Persian palaces, the castle and the tomb of Daniel stand where OpenStreetMap has them. The outlines of the mounds, the temples of the Acropolis, the digs in the Royal City and the edge of Darius' terrace follow plans by Zunkir on Wikimedia Commons (CC BY-SA 4.0), set on the ground by those ruins within some 15 metres. The edge of the eastern mound was compared with a map by Udimu (CC BY 3.0) and the Copernicus model. Every ordinary house, nearly every street, the walls of the Elamites, the wall of the Arab town and the gardens are estimates.

`geography.yaml` has the quarters (`towns`) with the share of their lots built on in each year, the villages of the plain, and the `river` with the lines of OpenStreetMap that ran at all dates. `derivations/susa/river.py` makes the water from them: canals from 1963, when the dam on the Dez was finished, and ponds later. `pits` and `levelled` say where `__init__.py` fills the pits of the excavators and makes the terrace of the palace flat (`mended`).

`fabric.py` lays out the houses. Those that ended in 647 BCE, in 339 and in the 13th century become heaps (`FIRES`). `modern.py` makes most of today's houses by rule between today's streets, as around Isfahan and Persepolis, because OpenStreetMap has few of their outlines. `trees.py` plants thickets along the Karkheh and the Dez.

No shape was made for this city. The columned halls are Persepolis's (`apadana`), the temples Babylon's (`babylonian`), the houses that were dug `hittite`, and the cone of Daniel's tomb Baghdad's (`muqarnas`).

The ground is today's at all dates. The mounds grew by 10 metres and more while people lived on them, so the first town stands too high.

Debated points are told in the texts and not settled here: whether people from Uruk took or settled the town, where and whether a temple tower stood, whether the hall with six columns was a temple of Mithras, what Shapur II did in 339, and in which year the Arabs took the city. The tomb of Daniel and the story of Esther are Scripture and tradition, and the texts say so.
