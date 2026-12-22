# Babylon

The city of Babylon and its neighbour Hillah: `uv run atlas derive babylon`, after fetching `openstreetmap-iraq-2026`, `overture-babylon-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. It takes 80 seconds.

The middle of the square lies in Merkes, the quarter of houses that the German excavators dug, so that the old city, the mound Babil in the north and the whole of Hillah in the south are inside it. Borsippa and Kish lie just outside.

The walls, the gates, the moats, the bridge and the Processional Way were read from four plans on Wikimedia Commons, set on the ground by what OpenStreetMap has of the ruins: "Map of Babylon with major areas" by Projectstudy (CC BY-SA 4.0), "Babylone site fr.png" by Zunkir and "Babylon map.png" by Jona Lendering of Livius (CC BY-SA 3.0), and Robert Koldewey's of 1919 (public domain). The quarters are those of the old list of temples, called Tintir. Every ordinary house before our time is an estimate, and so are the canals and most streets.

`content/babylon/geography.yaml` has the `river`: its old bed with a width at each point (`old`), the year from which it runs in today's (`until`), the canals and moats that are gone, and the waters that were dug in our time. `derivations/babylon/river.py` makes the water of each age from them. The old bed joins today's south of the ruins. When the river moved is not known, so 700 CE is an estimate. An Achaemenid arm of the river east of the palaces, which some scholars suppose, is not drawn.

`fabric.py` lays out the houses. Those that ended in the Hittite sack, in Sennacherib's destruction or as the city emptied become heaps of clay (`FIRES`, `EMPTIED`), and those of the quarters that were dug keep the feet of their walls (`excavated`). `modern.py` takes today's houses from Overture Maps as Baghdad does. The programs that drew them took walls of the ruins for houses, so inside `site` only the houses named in `site_houses` stay. `trees.py` plants the palms near the water of their age.

The shape made for Babylon is in `web/src/city/babylon.ts`: buildings around courts with buttresses and battlements, the temple tower in steps, double gates, glazed walls with animals, and gardens on terraces (`babylonian`).

Debated points are told in the texts and not settled here: the years before 1000 BCE (middle chronology), how much Sennacherib destroyed, what became of the temple tower under Xerxes, how high it was, and whether the Hanging Gardens stood in Babylon at all. They are drawn, marked as doubtful, on the Western Outwork.
