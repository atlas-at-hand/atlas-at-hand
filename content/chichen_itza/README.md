# Chichen Itza

The Maya city of Chichen Itza in Yucatán, Mexico, from the first farmers about 500 BC to the museum and the railway of 2024: `uv run atlas derive chichen_itza`, after fetching `openstreetmap-mexico-2026`, `overture-chichen-itza-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`content/chichen_itza/geography.yaml` has the `levels` of the terraces above the plain around each, the cenotes (`waters`, with `dig` for the depth and `bank` for how steep the cliffs are), the floors of plaster (`plazas`), how densely the rings around the middle were lived in by year (`settled`), the `villages` after the Spanish conquest with their houses by year, how much of the forest was cut (`clearing`), the `pastures` of the cattle ranch, what is kept `open` today, the sacbes (`causeways`) and the roads before 1923 (`streets`). `landmarks.yaml` draws the buildings with seven kinds of their own (`web/src/city/chichen.ts`): `kukulkan` (a square pyramid with a stair and serpents on each side), `guerreros` (a wide temple with pillars on a broad pyramid, with a columned hall at its foot), `hypostyle` (halls of columns, also with a yard behind), `pelota` (the Great Ball Court), `dais` (low platforms, the skull rack), `caracol` and `puuc` (houses with a wall of stone mosaic and masks). The small ball courts are Mexico City's `ballcourt`. The look `whole` has its roof and white and red paint, `ruin` is bare stone, both in the first centuries after the city and after the excavations, and `grass` is a mound under trees.

In `derivations/chichen_itza/`, `relief.py` makes the ground, `fabric.py` the houses of the villages, `trees.py` the pastures in the forest, and `modern.py` today's houses. The house groups of the city and the forest that is cut and comes back are Tikal's (`derivations/tikal/fabric.py` and `trees.py`).

## The ground is an estimate

Copernicus measured the tops of the trees and the ruins. The plain has no hills, so `relief.py` takes the lowest heights within some hundred metres as the ground and keeps the dips of the sinkholes. What is left:

- It can be wrong by a few metres, and small steps in the rock are missing.
- Sinkholes are less deep than they are, because trees stand in them. Only the Sacred Cenote and the Xtoloc cenote are dug by hand. Their walls lean, because the ground has cells of 6 m.
- The terraces are plain rectangles, and they are there before anybody built them.

## What is an estimate, and what is left out

- **Places:** those of the centre are OpenStreetMap's. The survey maps of the Carnegie Institution and the INAH are not under an open licence, so nothing was read from them. The outer groups (Southwest, Three and Four Lintels, Northwest, Poxil, San Francisco, Chultun, Caritas, Bóvedas, Plazas, Far East, Cumtun) are placed from descriptions, with one building or a few standing for each. So are the houses inside the Initial Series Group.
- **Sacbes:** more than 70 are known. Thirteen are drawn, and those outside the ruins are straight lines.
- **Dates:** sources differ by up to three centuries on the last form of the Castillo and on the end of the city. The map follows the open papers of 2018 to 2025 (900 to 1000 for the pyramid, 1000 to 1100 for the end), and the texts give the others.
- **Every house of the people** before 1975, and how many there were. So is all of Ciudad Real, the Spanish town of 1533: about 40 thatched houses on the great terrace. Its place among the ruins is not known.
