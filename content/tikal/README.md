# Tikal

The Maya city of Tikal in Petén, Guatemala, from the first farmers about 1000 BC to the national park of today: `uv run atlas derive tikal`, after fetching `openstreetmap-guatemala-2026`, `overture-tikal-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`content/tikal/geography.yaml` has the `levels` of the plazas and acropolises against the Great Plaza, the reservoirs with their years (`waters`), the floors of stucco (`plazas`), how densely the rings around the centre were lived in by year (`settled`), how much of the forest was cut (`clearing`), what is kept `open` today, the earthworks (`walls`), the `causeways`, and the trail and airstrip of later times (`streets`). Plazas and causeways are drawn as low floors of plaster. `landmarks.yaml` draws the buildings with five kinds of their own (`web/src/city/tikal.ts`): `peten` (a steep pyramid with a stair, a shrine and a roof comb, or a stair on each side), `vaulted` (long houses with vaulted rooms, also around a court), `twins` (a twin-pyramid group), `estelas` (stelae with their altars) and `platform`; the ball courts are Mexico City's `ballcourt`. The look `whole` is painted red, `grass` is a mound under the forest, and `ruin` is bare stone. A building that was built over an older one has the older shape in its phase.

In `derivations/tikal/`, `relief.py` makes the ground, `fabric.py` the houses of the people around their courts, `trees.py` the forest before, during and after the city, and `modern.py` the camp and the villages of today.

## The ground is an estimate

Copernicus measured the tops of a forest that covers nearly the whole picture, so there is no open ground to measure the trees against, as at Angkor. `terrain.bare`, which takes roofs off a model, finds none here and would leave the canopy as it is. `relief.py` smooths the surface and takes off one height for the ridges (30 m) and one for the flat swamps (8 m), and cuts the temples off near the centre. What is left:

- Heights above the sea can be wrong by twenty metres. The bedrock under the Central Acropolis is published as 253 m, and its floor here lies at 274 m. How much of that is trees and buildings left in the model, and how much the zero of the old survey, is not known, so nothing was moved. Heights against the Great Plaza are set by hand in the centre and are better.
- Gaps and giant trees leave humps and hollows of a few metres, some tens of metres wide, that are not in the ground.
- Terraces, quarries, house platforms and small ravines are missing.
- The ground is the same in every year, so the platforms of the acropolises are there before anybody built them.

## What is left out

The map of the University of Pennsylvania (Carr and Hazard, 1961) and the lidar data of 2018 are not under an open licence, so nothing was copied from them. The house groups follow published counts only. No causeway, temple or reservoir is drawn that is known only from those maps.
