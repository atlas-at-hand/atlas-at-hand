# Syracuse

Syracuse in Sicily: `uv run atlas derive syracuse`, after fetching `openstreetmap-isole-2026`, `tinitaly-1.1`, `istat-census-2011-sicilia`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`.

The middle of the square lies on the plateau about a kilometre west of the theatre, so that Ortygia lies on the finer ground, and Euryalus, Plemmyrion, the Olympieion, the spring of the Ciane, Thapsos, Priolo and Cassibile are inside it. Megara Hyblaea lies just outside.

`content/syracuse/geography.yaml` has, besides what every city has:

- `canal`: the canal of 1552 with the island in its middle. It is water since that year, land before it, and water again before the Greeks filled the isthmus.
- `fortress`: the ground of the Spanish works on Ortygia, without houses from 1552 to 1885.
- `occupied`: the share of Ortygia's lots that was built on in each century.
- `early`: the villages before the Greeks and the ancient quarters on the mainland. A quarter with `grid` gets straight streets in that direction, an estimate.
- `quarries`: the areas of the Greek quarries in OpenStreetMap, where no house stands.

In `derivations/syracuse/`:

- `harbours.py` makes the shore of each time with the canal.
- `modern.py` gives today's houses their years from the census, and on Ortygia the houses before them on the same lots since 733 BCE. The sack of 878 and the earthquake of 1693 end most of them. It also has the years of the railways.
- `fabric.py` lays out the ancient quarters, the first villages and the houses of the villages around, and `trees.py` plants trees.
- `__init__.py` puts it all together. The lesser churches, villages and quays are those of Naples and Lisbon.

The walls of Dionysius follow OpenStreetMap on the edges of the plateau. By the harbours, along the sea and round the siege works of 415 to 413 BCE they are drawn by hand and are estimates.

The ground is today's at all times. In antiquity the sea stood lower.
