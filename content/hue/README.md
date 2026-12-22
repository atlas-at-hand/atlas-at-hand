# Huế

The city of Huế: `uv run atlas derive hue` (3 minutes), after fetching `openstreetmap-vietnam-2026`, `overture-hue-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. OpenStreetMap has few of today's houses, so they come from Overture.

The middle of the square lies on the south bank across from the citadel, so that the tombs of Gia Long and Minh Mạng in the hills, the beach and fort of Thuận An by the sea and the ramparts of Hóa Châu are all inside it.

`content/hue/geography.yaml` has the `waters`: what is water today and was land (`dry`, by the ids of OpenStreetMap or an area, and `within` or `around` a wall), and what was water and is no more (`wet`), such as the mouths of the lagoon and the river beds under the citadel. It also has the walls, the `towns` with how full each was in each year (`inside` gives a town the ground of a wall), the French quarter, the areas the battles of 1947 and 1968 destroyed (`bombed`, with the `share` of houses lost), the villages, and one entry in `fields` for the rice within the later citadel before 1805.

Huế builds as Hanoi does. `hanoi/fabric.py` lays out the houses before ours, `hanoi/modern.py` gives today's houses their years and looks, and `hanoi/trees.py` plants the trees. Huế's own house styles there are `garden`, a low hall under tiles in a garden, and `villa`, a house of the French years. In `derivations/hue/`, `water.py` makes the sea, the lagoon, the river and the canals of every age, and `plain.py` finds the low and level ground, so that wet rice does not climb the hills. `__init__.py` puts it all together.

The shapes made for Huế are in `web/src/city/hue.ts`: the bridge of Trường Tiền with its six arches (`bowstring`, where `down` names fallen spans) and the nine urns (`urns`). The halls, gates and tombs use shapes of Hanoi, Beijing and Kyoto.
