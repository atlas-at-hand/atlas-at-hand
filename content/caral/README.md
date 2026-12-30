# Caral

The city of pyramids and sunken round plazas in the Supe valley of Peru, one of the oldest of the Americas, with the settlements around it: `uv run atlas derive caral`, after fetching `openstreetmap-peru-2026`, `overture-caral-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. The middle lies at Caral, which stands on the finer inner ground, and the 13 km around it reach Era de Pando down the river and Peñico up the river. Áspero, by the sea 25 km away, is only in the texts.

`geography.yaml` has the quarters of houses of each settlement with the share of the lots that had a house by year (`quarters_of_houses`), the quarters whose walls the excavators laid open (`excavated`), ground that stayed without houses (`open`), farms, groves and names. `mounds` lists the outlines in OpenStreetMap that the model of heights has as hills, which are taken out of the ground because landmarks draw them. `ruins` marks where only OpenStreetMap's houses are taken today, because the programs that find houses in pictures take ruined walls for houses, and `unclear` names a building there that no source explains.

In `derivations/caral/`, `water.py` makes the river and finds the valley's floor, `mounds.py` the ground under the pyramids and the holes of the round plazas, `fabric.py` the houses before ours, `modern.py` today's and `trees.py` the trees. The rest comes from `derivations/city/`. The desert plain north of the valley that pumps water today counts as woods in the land picture, so that it is bare before our time.

`web/src/city/caral.ts` draws the stepped platforms (`supe`): `parts` are their blocks (x, y, width, depth, height, terraces), `stairs` run out of the front, `rooms` says which parts carry rooms, and `plaza` is a round plaza (x, y, outer and inner width, depth, height of its ring). A phase looks `whole`, `early` (rooms of cane), `floor` (dug out today) or `ruin` (a hill of sand and stones).

**The dates are debated.** The excavators, led by Ruth Shady, give about 3000 to 1800 BCE. The radiocarbon dates of 2001 (Shady, Haas and Creamer, Science 292) run from 2627 to 1977 BCE after calibration. The phases follow the excavators' periods, and the stages name both.

A plaza is a hole in the ground, and the ground is the same in every age. So a shallow dip shows at Caral before about 2600 BCE, when the plazas were built, and after the sand filled them. Only the inner ground is fine enough for such holes, so the plazas of Era de Pando and Peñico are rings without a hole.
