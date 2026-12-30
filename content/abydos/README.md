# Abydos in Upper Egypt

The cemetery of the first kings, the city of Osiris and the temples of Seti I and Ramesses II, from about 4000 BCE to today: `uv run atlas derive abydos`, after fetching `openstreetmap-egypt-2026`, `overture-abydos-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies between the ruins and the Nile, so that it holds el-Balyana and Bardis. The ground drawn finely (`fine` in `derivations/city/place.py`) lies under the ruins, from Kom es-Sultan to the pyramid of Ahmose.

**Dates.** Kings before 664 BCE are dated some years to a century differently by different scholars. The landmarks and stages keep to one set: Narmer about 3100 BCE, Khasekhemwy about 2690, Senusret III about 1850, Ahmose about 1530, Seti I from 1290 to 1279. Keep new entries in step with these.

**Licence.** The pages of the excavators (abydos.org) and of the Penn Museum are free to read but carry no open licence. No plan or picture of theirs was copied or traced. Sizes and descriptions in words were used, and each entry links its page.

**Places.** OpenStreetMap has Seti's temple, the temple of Ramesses II, the Shunet el-Zebib and the wall of Kom es-Sultan. The pyramid of Ahmose, the tomb and temple of Senusret III and the open royal tombs show in satellite pictures. The other tombs at Umm el-Qa'ab, the enclosures, the boats and the chapels were placed by eye, from descriptions and small published maps, and can be off by tens of metres. The brewery is known to lie in the north of the desert strip and can be off by hundreds. In which of the two houses in the desert the excavators live was read from a satellite picture.

`landmarks.yaml` gives each royal tomb as it was built, robbed, covered with pots by the pilgrims (`sherds`), dug out (`floor`) and filled in again. `geography.yaml` has the towns, walls and ways. In `towns` the names matter: `HEAPS` in `derivations/abydos/fabric.py` says by name how long the ruins of each quarter lay. `pit` is the year in which the Osireion was dug out; until then the map uses a second ground, without the pit. `watered` holds the fields that pumps water on the desert today, drawn by eye, and `site` the ruins, inside which no house of today is taken from Overture Maps.

In `derivations/abydos/`, `fabric.py` lays out the houses with Memphis' rules, `river.py` makes the Nile, the canals of today and the canal of Strabo, and `modern.py` takes today's houses. The trees are planted as at Memphis. The desert keeps the model of heights as it is, and the valley is smoothed, as at Amarna.

The shapes made for Abydos are in `web/src/city/abydos.ts`, all of the kind `abydene` with a `form`: the tomb of a king with small graves around it (`royal`), a walled enclosure (`fort`), `boats`, the `osireion`, the `brewery`, fields of `chapels` and the monastery (`deir`). Thebes' `papyrus` and `bekhen` make the temples and their gates.

**Estimates.** The town of Osiris lies under the village or was dug away, so its edges, its streets and how full it was in each century are estimates, and so is each house but for the plan of Wah-Sut. So are the canal and its harbour, most heights, how the tombs looked above the ground, the forms of the temple of Osiris, how much of each ruin stood in each century, and the population before our time. The Nile has its bed of today at all dates, because its older beds are not known here.

**Disputes.** Whether the people around the kings of the First Dynasty were killed for the burial, and how many, is debated. So is where Senusret III lies and whether an Abydos Dynasty ruled. The Osireion is dated to Seti I by his name in its joints and by its plan; that some hold it to be far older is told with it. The "helicopter" is a beam on which the titles of Ramesses II were cut over those of Seti I. The Life of Moses of Abydos tells of a demon Bes and is doubtful as a record of events.
