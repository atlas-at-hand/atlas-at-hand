# Pergamon

Pergamon, today's Bergama, from a village on a rock about 700 BCE to today: `uv run atlas derive pergamon`, after fetching `openstreetmap-turkey-2026`, `pergamon-digital-map-2-2025`, `overture-pergamon-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`geography.yaml` has the hill's `terraces`, each with one height, the `banks` of the theatres, the walls that hold the terraces (`retaining`), the `valley` of the Ketios as it was before the dam, the `mounds` whose bulges are taken out of the ground, rivers, walls, aqueducts, squares, streets, names on the map, and the towns with how full each was in each year. Places are in latitude and longitude, and heights in metres above the sea of the Copernicus model.

In `derivations/pergamon/`, `relief.py` makes the ground from the contour lines of the excavators' map and cuts the terraces into it. `water.py` makes the rivers and today's reservoir. `fabric.py` lays out the houses before ours and turns those that fell about 262 and in 716 into heaps. `modern.py` takes today's houses from Overture, and `trees.py` plants the rest. The valley under the reservoir is a second ground until 1988, also in the finer middle (`inner-before.webp`).

The shapes made for Pergamon are in `web/src/city/pergamon.ts`: the kind `pergamene` with the forms `altar` and `redhall`.

## Sources

- The places and plans of the ancient city: B. Ludwig, D. Stappmanns, F. Pirson, Digital Map of Pergamon 2.0, German Archaeological Institute, doi:10.34780/fkop9jry (CC BY 4.0), changed. The repository, its API and the README in the archive name that licence. A page of the institute's blog about an older version asked readers to write before publishing it.
- Dates and sizes: Wikipedia's articles on Pergamon, its altar, library, Red Basilica, bridge, Trajaneum, Asklepieion, Philetaerus, the Asiatic Vespers, Galen, the Karasids and Bergama, in English, German and Turkish; the city's page on its Ottoman buildings, <https://unesco.bergama.bel.tr/miras-alanlarimiz/osmanli-donemi/>; Appian, Mithridatic Wars 23; the culthernews.de page on the Red Hall; the abstracts of two papers on Yığma Tepe, doi:10.1002/arp.1762 and doi:10.1002/arp.1809.

## Not checked or estimated

- The contour lines carry no heights. Each takes the height that fits it best from the satellites' surface, and they are drawn from a coarse grid, so the ground is smoothed over some 20 metres. Terraces can be wrong by a few metres.
- The ground does not change with the years but for the valley of the Ketios, so terraces and the hollows of the theatres are there before they were built. The heights of the old valley floor fall evenly between two known ends, which is a guess.
- The walls between their dug stretches, the course of the two Byzantine walls, the grids of streets on the eastern slope and in the plain, the bridges over the Ketios and the lanes of the medieval and Ottoman towns are partly guesses.
- Debated, and named so in the texts: how old the first long wall is, where the library was, whom the altar was for, which god had the Red Hall, whether the stadium was a circus, and how many people lived here.
- Most heights of buildings are estimates, and so are the years of the baths, the octagon, the houses with courts and the small church on the hill. When each building fell is known for few.
- The temple of Augustus and Roma is not drawn, because nobody knows where it stood.
- The rivers keep today's beds in every age, and are drawn at least 20 metres wide so that they show.
- How full each town was in each century is a guess.
