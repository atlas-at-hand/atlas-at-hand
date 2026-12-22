# Hebron

The city of Hebron, al-Khalil in Arabic, from the first people on Tell er-Rumeideh about 3300 BCE to today: `uv run atlas derive hebron`, after fetching `openstreetmap-israel-and-palestine-2026`, `overture-hebron-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. The server of the last two closed in December 2026, so their stored files are needed.

The square is 26 kilometres wide, from the desert in the east to Dura in the west, and from Tekoa and Beit Ummar in the north to al-Karmil in the south. Its middle lies east of the city, because the stored heights end at 35 degrees east, and the finer ground lies under the old town, the tell and Mamre (`City.fine`). The town has been lived in nearly all the time, so its older cover has codes up to today (`OLD_YEARS`).

`geography.yaml` has the walls of the tell, the quarters with how full each was in each year (`towns`), the villages, the old country roads and main lanes (`streets`), open grounds (`squares`), gardens and the hills with terraces (`groves`). The pools are landmarks. A quarter with `burned: 1948` is the old Jewish quarter, whose houses of today the settlers built from 1981 on (`RESTORED` in `modern.py`).

In `derivations/hebron/`, `fabric.py` makes the houses before ours and the graves, `modern.py` today's from Overture, and `trees.py` the vineyards and olive groves on the hills. Lesser mosques come from `baghdad/mosques.py`. `web/src/city/hebron.ts` has the walled places of Herod's time (`haram`): the mosque over the Cave of the Patriarchs through its ages, and Mamre with its tree. It draws the oak of Mamre too.

## Even-handed

Jews, Christians and Muslims hold these tombs holy, and Israelis and Palestinians share and dispute the city. Tell what each side says and did in the same plain words. Give both names where they differ. Tell scripture and tradition as such. For every killing say who killed whom, when, and how many died. Take no side on whose land it is, and say how the international community and Israel describe the status of a settlement. Keep it so.

## Sources

- English, German, French, Hebrew and Arabic Wikipedia on Hebron, its old city, the Cave of the Patriarchs, the Ibrahimi pulpit, Tel Rumeida, the tombs of Jesse and Ruth, Abner and Othniel, Mamre, the oak, Beth-zur, the Sultan's Pool, the castle, the table of Abraham, Hebron glass, the Jewish community, Beit Romano, Beit Hadassah, Beit Schneerson, Beit HaShalom, the massacres of 1929 and 1994, the attacks of 1980 and 2002, the killing of 2016, the Hebron Protocol, TIPH, Kiryat Arba and the villages and settlements around.
- Quarters, pools and cemeteries: the map of the Survey of Palestine of the 1940s, Conrad Schick's plan of 1898 and the map of the United Nations (OCHA) of the centre in 2011, all in the public domain, from Wikimedia Commons.
- The Arabic article on the Sultan's Pool mixes in facts of the pool of the same name in Jerusalem. Only its square of 40 metres and its building under Qalawun are used here.
- The population figures and their ranges are in `population.yaml`, each with the article that gives it.

## Not checked or estimated

- The walls of the tell were seen at a few spots. The rings between them, the number of houses and the years in which the hill lay empty are guesses. Scholars argue over the Late Bronze Age and the time of David, and nothing found tells of Abraham.
- What stood inside Herod's walls before the crusaders, the size of the castle and of the table of Abraham, the ribat, the khan and the glass kilns are plain reconstructions. The sultan's stair with the seventh step stands at its known corner.
- The years of the small mosques, the bathhouse, the zawiya, the shrines of the villages and most houses of today are guesses, and their texts say so. When two of the four minarets fell is not known to us.
- The places of the first cave, the potter's workshop, the baths, the houses of Slonim and of the yeshiva, the checkpoints, the churches of the villages, al-Karmil's tower and the camps' schools can be wrong by tens or hundreds of metres.
- The maps of the 1940s and of 2011 were laid on the ground by a few points, so the edges of the quarters can be wrong by some 40 metres.
- Country roads follow the shortest way over today's roads, and stay until 1990, when today's roads, dated by the houses beside them, have taken over. That the main ones were surfaced about 1935 is a guess. Vineyards and groves are laid out by chance, with fewer and larger plants than real ones.
- Springs and the pool of al-'Arrub are drawn full in the years they were in use; no water is drawn in pools that are dry today.
