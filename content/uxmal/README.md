# Uxmal

The Maya city of Uxmal in the Puuc hills of Yucatán, Mexico, with its neighbours Nohpat, Xcoch and Kabah, from the first villages to the museum of 2026: `uv run atlas derive uxmal`, after fetching `openstreetmap-mexico-2026`, `overture-uxmal-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`content/uxmal/geography.yaml` has the `levels` of the terraces above the ground around each, the great `ruins` whose pyramids are taken off the ground, the ponds that the Maya dug (`waters`), the floors of plaster (`plazas`), how densely each of the `towns` and the land between them was lived in by year, the `villages` after the Spanish conquest, how much of the forest was cut (`clearing`), the `pastures` of the cattle ranch, what is kept `open` today, the city wall with its gaps (`walls`), the white ways (`causeways`) and the paths and roads before the motor road (`streets`). `landmarks.yaml` draws the buildings, with four kinds of their own (`web/src/city/uxmal.ts`): `adivino` (the oval Pyramid of the Magician), `range` (a long Puuc house with a mosaic frieze, for the Nunnery, the Governor's Palace, the House of the Doves and most others), `portal` (a gate with a high vault) and `chultun` (the mouth of a cistern). The pyramids, low platforms and small ball courts are Chichen Itza's and Mexico City's shapes. The look `whole` has its roof and paint, `ruin` is bare stone, both in the first centuries after the city and after the excavations, and `grass` is a mound under trees.

In `derivations/uxmal/`, `relief.py` makes the ground. The house groups and the forest are Tikal's (`derivations/tikal/fabric.py`, once for each town, and `trees.py`), and the villages, the pastures, the strips of plaster and today's houses are Chichen Itza's.

## The ground is an estimate

Copernicus measured the tops of the trees and the ruins. `relief.py` takes low heights within some hundred metres as the ground, but keeps the hills, whose cones are not much wider than a pyramid. It can be wrong by a few metres. The terraces are plain rectangles, and they are there before anybody built them.

## What is an estimate, and what is left out

- **Places:** those in the middle of Uxmal and Kabah are OpenStreetMap's. The survey maps of Blom, Graham and the INAH are not under an open licence, so nothing was read from them. Nohpat, Xcoch and Cehtzuc are placed by mounds in the Copernicus heights that fit the distances in the articles. The Temple of the Phalli, the House of the Chimez, the arch of Uxmal, the Northwest Group, the old hacienda, the wells of Santa Elena, the new museum at Kabah and most small buildings of the neighbour towns are placed from descriptions.
- **Water:** hundreds of cisterns are known at Uxmal, and ten are drawn, to show what they were. A map of 1865 has six ponds north and west of the ruins besides the great one. It is not open to copy, so all the ponds are estimates in place and size. They were drained in the 19th century, and no water is drawn in them today.
- **Ways:** the white way to Kabah is 18 km long. Its ends are known, and the line between them is straight, over Nohpat. No paths of the city have been mapped, so the ones here join the groups as an estimate, and so do the roads before 1936. That year for the motor road is an estimate too. The streets of old Nohcacab are taken to run where those of Santa Elena, its successor, run today, and their asphalt is given to 1970.
- **The wall** is an uneven ellipse with 30 gaps. Articles give the number of gates, but not its course.
- **Dates:** only the ball court (901 or 905), the Nunnery (906 and 907), Temple I of the Magician, the Codz Poop at Kabah (859 and 873) and the courts of the Doves have dates. The other years are rounded to a century or half of one.
- **Every house of the people** before 1975, and how many there were. Articles give 18,000 to 25,000 people at the height.
- **The legend** of the dwarf and the league of Mayapan are told as what they are: a tale, and a story from colonial chronicles that most scholars now doubt.
