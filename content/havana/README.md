# Havana

The city of Havana: `uv run atlas derive havana` (about 3 and a half minutes), after fetching `openstreetmap-cuba-2026`, `microsoft-buildings-havana-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

Today's houses have three sources, and `modern.py` takes them in this order:

1. OpenStreetMap has nearly every house of the old city, Vedado, Miramar and Marianao, but few in Regla, Guanabacoa, San Miguel del Padrón and the south.
2. Microsoft's outlines, which programs drew from pictures of 2014 to 2024, stand where OpenStreetMap has none (`traced`). Those that share more than an eighth of the smaller one's ground with a mapped house are the same house and are left out, as are those under 30 square metres and those on streets, water, parks and squares. The parts in `zones` are mapped in full and take none. Large ones among many others are rows of houses and are cut into lots.
3. Houses by rule stand where satellites see built ground and neither source has a house in the hectare or the eight around it (`laid_out`): 285 of them. Where the two have a few houses, the rest of what satellites count as built lies on wharves, at the refinery and in yards of factories, so it is taken for paving.

Microsoft shares its outlines under CDLA Permissive 2.0, whose text must go along with them (`NOTICE.md`).

The middle of the square lies west of the Capitolio, so that the Morro, Vedado, Miramar, the art schools, Regla, Guanabacoa, Cojímar, Alamar and Santa María del Rosario are all inside it.

`content/havana/geography.yaml` has the `fills`: land that was water until its `year`, such as the wharves and the strip of the Malecón, where a `band` keeps only what lies within that many metres of today's sea. All lakes are reservoirs or quarry ponds and are dry ground before the year `lakes`. It also has the `towns` with how full each was in each year and the `style` of its houses (`old`, `out`, `villa` or `village`), the villages, the walls with their nine bastions, the first railway, the Zanja Real, the `calzadas`, which are old roads along today's streets of these names, and the `zones` that were full before 1960.

In `pipeline/src/atlas/derivations/havana/`, `water.py` makes the shore of every age, `fabric.py` the houses before ours, `modern.py` the years and looks of today's houses, `trees.py` the trees of the walks and gardens, and `__init__.py` puts it all together.

The stone forts are the `bastions` of Saint Petersburg. Each of their `faces` stands in the middle of one side and looks outwards, as Saint Petersburg's do. `facing: limestone` gives every side the grey of the coral rock instead of that city's granite and brick. They were measured from OpenStreetMap's outlines once.

What nobody checked against a second source: the years marked as estimates in the landmarks' texts, and the year in which the short name Havana took over from San Cristóbal de La Habana, which is a guess.
