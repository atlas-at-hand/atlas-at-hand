# Tyre

The city of Tyre, today's Sour in Lebanon: `uv run atlas derive tyre`, after fetching `openstreetmap-lebanon-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies on the coast plain south-east of the city, so that the old island, the isthmus, al-Bass, Tell Mashouk and Rashidieh are on the finer ground, and Ras al-Ain, Hiram's Tomb, Qana and the mouth of the Litani on the rest.

The sea is the heart of the city. `shores` in `geography.yaml` first floods everything between the open sea and the mainland, and then adds the land of each age, in this order: the island with its islets, Hiram's new ground, Alexander's mole, the isthmus as it widened, the ground of the Roman baths, and the ground that sank. The last change ends in 1920, when today's coast of OpenStreetMap takes over. The forms before and after 332 BCE follow what de Graauw, Brocard and Goiran wrote about their drilled cores in 2024 (<https://archeorient.hypotheses.org/26907>) and what ancient writers say about distances. None of their figures was copied.

`geography.yaml` has besides the usual parts:

- `towns` in two layers. `ancient` quarters end in 1291 at the latest. The `later` town of 1750 on lies between today's lanes. `style` is `city` (high houses), `shore` (low ones) or `other`.
- `camps`: the refugee camps, with the years of their tents (`tents_until`).
- `valley`: the plain, for fields, orchards and groups of farms.

`fabric.py` makes the houses before today's, with heaps after each siege and earthquake (`FALLS`), `modern.py` gives today's from OpenStreetMap their years and looks, and `trees.py` plants gardens, orchards and olives. The sea of each age is made by `derivations/alexandria/waters.py`.

The shape made for Tyre is `tyrian` in `web/src/city/tyre.ts`. Its `form` is one of these: `temple` (a Phoenician temple in its court, with `pillars` of gold and emerald for Melqart), `engine` (a siege tower), `dyeworks` (vats for purple), `tomb` (Hiram's), `cistern` (a spring held in by eight walls), `urnfield` and `arena` (seats on four sides).

Told in the texts and not settled here: where the southern, "Egyptian" harbour lay, how and when the ground in the south sank, how the city's end in 1291 went (the English article tells of a flight by sea, the French one of killing and slavery), who blew up the headquarters of 1982, and how many people died in 1982. No article was found on Abbas al-Nasrallah, so the return of the town in the 18th century is told with Nasif al-Nassar.
