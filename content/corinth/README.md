# Corinth

Corinth between its two seas, from the first farmers about 6500 BCE to today: `uv run atlas derive corinth`, after fetching `openstreetmap-greece-2026`, `overture-corinth-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

The middle lies between the ancient town and New Corinth, so that Acrocorinth, both harbours, the Isthmus with the canal, Isthmia, Loutraki, Perachora, Kleonai and Tenea are inside the square.

`geography.yaml` has the `canal` (its line, how wide and deep it is cut and its years), the basins and moles of the harbours (`shores`), the walls, streets, bridges and squares, the Roman streets as a `grid` (direction, spacing and the ground they covered), the `towns` with how full each was in each year, the areas that were `excavated`, the villages, and the ages of today's quarters (`later`).

In `derivations/corinth/`, `water.py` keeps the canal closed until 1893 and makes two grounds, one with its trench and one without, which the map shows until the digging began in 1882. `fabric.py` lays out the Roman streets and the houses. The houses that stood in one of its `FIRES` (146 BCE, 1822, 1858 and 1928) become heaps, and where the excavators dug, footings lie open. `modern.py` takes today's houses from Overture and `trees.py` plants olives, vines, cypresses and pines.

## Sources

- **City walls, Acrocorinth, the basin of Lechaion, the direction and spacing of the Roman streets, Hadrian's aqueduct and the plans of many buildings:** the geographic data of Corinth Excavations, American School of Classical Studies at Athens, by James Herbst, CC BY-SA 4.0, simplified. So is the plan of 1829 (Peytier and others), from which the streets of the Ottoman village were traced.
- **Dates and events:** the excavators' own history of the site on ascsa.edu.gr; Wikipedia's articles on the city, its buildings, wars and people in English, German, French, Italian, Finnish and Greek; Pausanias, book 2, for what stood where in the 2nd century.
- **People:** the figures and who gives them are in `population.yaml`. Donald Engels's 72,500 to 116,000 come from a review of his book in the Bryn Mawr Classical Review.
- The site with the finds (corinth.ascsa.net) refuses automated requests, so nothing was taken from it.

## Not checked or estimated

- No single house before about 1975 is evidence of a house in that place. How full each quarter was in each century is a guess, and so are the streets of the Greek city.
- The roads across the country are the easiest ways over a model of today's ground between places that are known.
- About 1,100 metres of the Diolkos are traced, near its western end. The rest of its line can be wrong by hundreds of metres.
- The Hexamilion is known at its fort and in pieces. The wall of 480 BCE is drawn on the same line, which is a guess. The long walls to Lechaion are partly inferred.
- The moles of both harbours, the storehouses and the ships in them are estimates. The sea stands at today's height in every age.
- Nero's trenches are drawn as banks of earth, not cut into the ground.
- The circus, the first temple on the hill, the shrine of Isis at Kenchreai and several of the villages' older churches have guessed shapes.
- The heights of today's houses come from their floors where OpenStreetMap or Overture has them and are guessed elsewhere.
- Several ruins are drawn as plain broken walls, because their shapes have no ruined look yet.
