# Ephesus

Ephesus and its bay, from the farmers of Çukuriçi Höyük about 6700 BCE to Selçuk today: `uv run atlas derive ephesus`, after fetching `openstreetmap-turkey-2026`, `overture-ephesus-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

The map holds four places that were the city one after another (Ayasuluk, the ground around the Artemision, the city of Lysimachus, and Ayasuluk again), Kuşadası, Şirince, Belevi and the coast at Pamucak.

`geography.yaml` has the `bay` that the Cayster filled: for each of 17 ages a line where its flats ended, and the height below which the ground west of it was water. It also has the `harbour` basin with its canal, the river's `old_river` until 1934 and the part `regulated` since, the lakes, walls, aqueducts, streets, names on the map, the towns with how full each was in each year, and the ages of the younger villages (`later`).

In `derivations/ephesus/`, `water.py` makes the sea of each age. `fabric.py` lays out the houses, before and after Lysimachus on other streets, and turns those that fell about 262 and 614 into heaps. `modern.py` takes today's houses from Overture, and `trees.py` plants the rest.

The shapes made for Ephesus are in `web/src/city/ephesus.ts`: `aedicula` (a front with columns in pairs and storeys: the library, the gates, the fountains and the stage of the theatre), `necropolis` (tombs along a canal or a road) and `crossdomes` (a church on the plan of a cross under six domes).

## Sources

- The city's plan: "Ephesos overall plan.svg" by Marsyas on Wikimedia Commons (CC BY 3.0), after P. Scherrer (ed.), Ephesos, The New Guide (2000). It was set on the ground by the monuments that OpenStreetMap's mappers drew, to about 10 metres.
- The shores: H. Brückner and F. Stock (2023), <https://mshbordeaux.hypotheses.org/4624> (CC BY-SA 4.0); F. Stock and others (2013), doi:10.1016/j.quaint.2013.03.002; F. Stock's dissertation (Cologne 2015), <https://kups.ub.uni-koeln.de/6368/>; H. Delile and others (2015), halshs-01099871. Their maps were not copied. The lines follow what the texts say.
- Dates and sizes: Turkish Archaeological News' pages on single buildings; Wikipedia's articles on Ephesus, its monuments, wars and councils in English, German and Turkish; the ministry of culture's pages on Selçuk; the town of Kuşadası's history; NASSCAL on the cave of Saint Paul; Hürriyet Daily News on the digs at Saint John's in 2026 and on the canal.

## Not checked or estimated

- The shores can be wrong by hundreds of metres near the city and by kilometres elsewhere. Cores say where the shore lay at the Artemision, at the harbours and near Belevi in some centuries, and the lines between are guesses. The bay lies on today's silted ground, so its water is drawn some metres too high. The river keeps the course of its last old arm in every age.
- The course and width of the harbour canal west of the marsh, the Byzantine harbour at Çanakgöl and the wall of Lysimachus on the northern hill are estimates. The Archaic wall, the wall of the Bronze Age on Ayasuluk and its hall are guesses, and so is the name Apasa for this place.
- Most heights are estimates. So are the forms of the harbour gates, the round and square monuments on the hills, the tank by the State Agora, the Temple of Serapis, the Olympieion and the first church of Saint John.
- The places of the bath of Saadet Hatun, the tomb beside İsa Bey's mosque, the small mosque that stands for many and the temple of Pygela are right to between 20 and some hundred metres.
- What is left of the dug buildings is drawn as low broken walls or a bare platform of a guessed height. Many shapes have no ruined look of their own, so their last phase names another shape (`hall`, `court` or `platform`).
- The houses between the theatre and the harbour are a guess: that ground is hardly known.
- When each building fell is known for few. Where the page used says nothing, it counts as a ruin from about 262 or 614.
- The years of the churches, the mosque and the school of Şirince, of the clock tower, the war memorial and the city museum are estimates.
- How full each town was in each century is a guess, and only for Roman times are there scholars' figures for the people, which lie between 33,600 and 225,000.
