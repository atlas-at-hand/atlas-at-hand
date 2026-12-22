# Nineveh and Mosul

The Assyrian capital and the city that took its place across the river: `uv run atlas derive nineveh`, after fetching `openstreetmap-iraq-2026`, `overture-nineveh-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes about a minute and a half.

The middle of the square lies at the southern foot of the mound of Kuyunjik, so the walls of Nineveh, the old town of Mosul, today's city on both banks and the plain up to 13 kilometres away are inside it. Dur-Sharrukin (Khorsabad), Kalhu (Nimrud) and the aqueduct of Jerwan lie outside.

The walls of Nineveh follow their mounds on the Copernicus surface model and in OpenStreetMap. The gates come from a plan by Fredarch on Wikimedia Commons (CC BY-SA 3.0), set on the ground by those walls, and the palaces and temples from OpenStreetMap, compared with a plan by Zunkir (CC BY-SA 3.0). Mosul's wall follows the ring of streets that replaced it, compared with Carsten Niebuhr's plan of 1766. Every ordinary house before our time is an estimate, and so are the canal, the moat, most streets and the older walls of Mosul.

`geography.yaml` has the `river`: the old bed of the Tigris beside the western wall with a width at each point (`old`), the year from which it runs in today's bed (`until`), the `streams` of the Khosr, and the canals and moats that are gone. `derivations/nineveh/river.py` makes the water of each age from them. When the Tigris moved is not known, so 300 CE is an estimate.

`fabric.py` lays out the houses. Those that ended in 612 BCE, with the Mongols, or in the war of 2016 and 2017 become heaps (`FIRES`). `modern.py` takes today's houses from Overture Maps as Baghdad does, but on the mounds (`site`) only those that OpenStreetMap has too, because the programs took walls for houses. Where Overture joins a whole block of the old town into one building, it is drawn as low joined houses (`JOINED`). In the old town a share of them (`destroyed`) is built again after 2017. `__init__.py` takes the bridges over the Tigris away from 2016 to 2018 (`broken`). `trees.py` plants the banks and the gardens.

The shapes made for this city are in `web/src/city/nineveh.ts`: Assyrian palaces, temples and gates on a foot of dressed stone with winged bulls (`assyrian`, with Babylon's rooms), the leaning minaret (`hadba`), and tombs under a tall roof of eight or twelve sides (`mawsili`).

The city wall was some 16 metres high. The map draws it on the mounds that fell from it, so it is drawn lower.

Debated points are told in the texts and not settled here: how many people lived in Nineveh, whether the Hanging Gardens stood here, what the Medes did in 612 BCE, who blew up the Great Mosque in 2017 (Iraq and witnesses say the Islamic State, which blamed an air strike), and how many civilians died in the battle for Mosul. The story of Jonah is Scripture, and the texts say so.
