# Persepolis

Persepolis and its plain: `uv run atlas derive persepolis`, after fetching `openstreetmap-iran-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies in the fields 2.5 kilometres west of the terrace, so that Naqsh-e Rostam, Istakhr, Tol-e Bakun and Marvdasht are all inside it. The ground is drawn finely within 3.2 kilometres of the middle, which holds the terrace, the lower town, Firuzi and Bakun.

`landmarks.yaml` gives the terrace as a landmark of its own (`takht`): its walls, the parts of its top that lie higher, and its stairs, with a shape of its own for the years before Xerxes moved the way in. The satellites' heights have the terrace in them, so `derivations/persepolis/__init__.py` first takes it out (`before_terrace`) and draws the slope that may have been there before 518 BCE. What stands on the terrace or is cut into a cliff has its height above the sea in `level`. `geography.yaml` has `cuts`, the ground before the cliffs of Naqsh-e Rostam and before the tombs above the terrace, which the satellites smear.

`geography.yaml` also has the rivers, the canal from Sayedan, the walls of Istakhr, the `towns` with how full each was in each year and how their houses looked (`style`), the villages, the gardens of the kings, the streets, and `digs`, where no outline on today's map counts as a house. The lower town is known from surveys and a few digs, so its quarters are drawn by hand from descriptions.

In `derivations/persepolis/`, `fabric.py` has the houses before ours: wall to wall at Bakun, mansions and small houses among gardens at Parsa, houses around courts at Istakhr, and hamlets in the plain (`HAMLETS`). `modern.py` has today's. OpenStreetMap has only a part of them, so the rest are laid out by the rules of Isfahan (`isfahan/modern.py`), and the number in Marvdasht in each year follows its population (`GROWTH`). `trees.py` plants the gardens, the orchards and the wild pistachios of the hills.

The shapes made for Persepolis are in `web/src/city/persepolis.ts`: halls of columns under flat roofs (`apadana`), which as ruins keep so many columns `standing`, the terrace (`takht`), cliffs (`crag`), royal tombs (`cruciform`), reliefs of kings (`relief`), the Cube of Zoroaster (`kaba`) and the tents of 1971 (`tentcity`). Rows of storerooms are Hattusa's `hittite`. The places in `trace` and `path` are latitudes and longitudes in the content and metres in the release.
