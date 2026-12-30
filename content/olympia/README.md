# Olympia and its valley

Olympia from the first pots of the 4th millennium BCE to today's village, with the valleys of the Alpheios and the Kladeos around it. `uv run atlas derive olympia`, after fetching `openstreetmap-greece-2026`, `overture-olympia-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`.

`geography.yaml` has the `floor` that people of antiquity walked on, the year from which mud `buried` it, the beds of the Kladeos, the changes of the Alpheios (`water`), the walls, the streets, the `towns` and `farms`, the fields where the crowd may have camped (`camps`), the grove (`altis`), the area that `burned` in 2007 and the names on the map.

In `derivations/olympia/`, `relief.py` makes three grounds: that of antiquity, that under the mud from 640 to 1878, and today's with the hollow of the dig. `camp.py` sets up the tents, `fabric.py` lays out the houses before ours, `modern.py` takes today's from Overture, and `trees.py` plants the grove, the hill of Kronos and the woods.

A landmark's phase can have a fifth entry, `every`: the camp shows in every fourth year only, the years of games. A phase that uses it starts in such a year. The games of 65 were held in 67, so that year has a phase of its own.

The shapes made for Olympia are in `web/src/city/olympia.ts`, all of the kind `olympian`. Its forms are the altar of ash, the tracks with their banks, the tunnel to the stadium, the council house, the guest house, the fountain house, the temple of Zeus without its ceiling, the Victory of Paionios, the pillar of Oenomaus, the houses with a round end and the camp.

## Sources

- The places of the ruins are those that OpenStreetMap's mappers drew, right to a few metres.
- Sizes and dates: the building pages of the Perseus Project; Wikipedia's articles on Olympia, its buildings, the games, the museums, the villages and the fires of 2007 in German, English, French and Greek.
- What stood where, and the customs of the games: the fifth and sixth books of Pausanias (theoi.com). The battle of 364 BCE is told after Xenophon, Hellenica 7.4 (Project Gutenberg, no. 1174).
- People: the censuses of the village are Greek Wikipedia's. Everything earlier is our own guess.

## Debates, and how the texts tell them

- 776 BCE is the year from which Greeks counted. The wells of the crowds begin about 700 BCE, and the stage says so.
- Whether the enslaved could watch the games. They could not compete. German Wikipedia says that only free men and unmarried women were let in, and the text gives that as one account.
- Whether the Heruli came here in 267, and whether the late wall is from that year.
- When the games ended: 393, 426, or later on a small scale.
- What buried the place: floods of the Kladeos, or also waves from the sea, as one group of researchers thinks and others reject.
- Which treasury belongs to which city. Pausanias gives the order from west to east, but more foundations than names were found. The row follows his order, and the texts say that the names between Sicyon and Selinus are uncertain.

## Not checked or estimated

- The altar of Zeus left no trace, and the hippodrome was washed away. Their places are guesses, and so are those of the pillar of Oenomaus, the precinct of Hippodameia, the Taraxippus, the Zeus of Plataea and the tower of the late fort. The hippodrome's length follows one reading of a medieval text, and other readings differ by hundreds of metres.
- The lines of the first two stadiums, and the heights of nearly all ancient buildings.
- The levels of the old floor outside the dig, the depth of the mud, and the year 640: the floods took centuries, and the map shows them at once.
- The old beds of both rivers and the years in which they moved. The Kladeos is drawn with water all year.
- Where the tents stood and how many there were. The map has about 2,000 at the most, for a crowd of tens of thousands, so each stands for many.
- From 437 to 431 BCE the temple of Zeus is drawn without its ceiling, to show the statue. It had one.
- Every house before about 1975, the village of the Christians, the farms, and every tree. The outline of the fire of 2007 is rough.
- What the wars of the 1940s did to the village. No source that we could read tells it.
- The sizes of the smaller baths, the Heroon and the club house, which follow the map and not a plan. The baths beside the Leonidaion are not drawn.
- The stele of Coubertin is not on OpenStreetMap, so its place is right to some hundred metres only.
