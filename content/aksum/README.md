# Aksum

Aksum in Tigray, Ethiopia, from farmers on a hillside before 700 BCE to today: `uv run atlas derive aksum`, after fetching `openstreetmap-ethiopia-2026`, `overture-aksum-2026` and `copernicus-dem-glo-30`.

The middle lies just north of the church of Maryam Tsion, so that the stelae, the mansions in the west, Beta Giyorgis and today's town are on the finer ground, and the quarries of Gobedra, the university, the reservoir of Mai Nigus and the airport on the rest. The town lies about 2,130 m up, and the ground is stored from 1,450 m (`City.low`, `City.base`).

`geography.yaml` has the settled ground of each period (`towns`), the homesteads and villages of the country around, the reservoirs with their years, the walls, the old ways (`streets`), the years of today's roads (`ways`), trees and names. `landmarks.yaml` explains the shape `aksumite` at its top; `web/src/city/aksum.ts` draws it.

In `derivations/aksum/`, `fabric.py` builds the houses of earlier times: of stone and clay under flat roofs or thatch in the ancient city, and mostly round from the Middle Ages on. `modern.py` takes today's buildings from Overture and draws their years by chance. `farmland.py` makes the fields of each age from the slope of the ground. `ways.py` has the streams, the footpaths and today's roads, and `trees.py` the open woods, the sycamore figs and the eucalyptus.

## Sources

- S. Munro-Hay, "Aksum: An African Civilisation of Late Antiquity" (1991), for the mansions, tombs, stelae, coins and travellers.
- D. W. Phillipson, "Aksum: An African Civilisation in its World Contexts" (2001), and his report of the dig of 1995 in Nyame Akuma 46, for the giant stelae, the Mausoleum, Kidane Mehret and the houses of common people.
- R. Fattovich and A. Manzo in Nyame Akuma 55 (2001), for Beta Giyorgis.
- B. Poissonnier, "The giant stelae of Aksum in the light of the 1999 excavations", Palethnologie 4 (2012), for the other view of how the stelae fell.
- Isaac Samuel, "The complete history of Aksum", for the Middle Ages and later centuries.
- Amnesty International (February 2021) and the Ethiopian Human Rights Commission (March 2021), for November 2020.
- Wikipedia's articles on the town, the church, the stelae and the persons.

Ruins that OpenStreetMap lacks were placed after the map of the German expedition of 1906 as N. Chittick redrew it, fitted to five places that both maps have. No drawing was copied.

## Not checked or estimated

- Nearly every house before our time, the homesteads, fields, woods, footpaths and old ways. The city has some 4,400 houses at its largest, for the 20,000 people that are often repeated.
- The years of today's houses. The satellite measurements of built-up ground that other cities use could not be fetched, so the years are drawn by chance, the later the farther a house lies from the old town.
- Ruins placed after the map of 1906 can be wrong by some 35 metres. The way the mansions face is an estimate, except for Dungur, and so are all heights above foundations. Only the pavilions of Enda Sem'on and Enda Mika'el were measured.
- The years of the giant stelae inside the 4th century, and when most stelae fell.
- Which church came first. The small one of the 4th century is a guess.
- The rough stelae stand by chance inside their fields. The Mausoleum, the Tomb of the Brick Arches and the tombs under the churches lie below the ground, which the map cannot show, so only their doors and upper parts are drawn.
- The church of Arba'etu Ensesa, where many of the dead of November 2020 were buried, has no landmark, because its place was not found in the sources. The same goes for Abba Liqanos.
- What the town lost in the war of 2020 to 2022 is told but not drawn.
