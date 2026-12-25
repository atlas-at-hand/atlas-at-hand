# Shores and river arms through time

The map adds a coarse change in height to the ground of today, so at every date it draws today's coast at the sea level of that date. That is right for rocky coasts and wrong where rivers have built the land, where people have drained or dug it, or where hollows lie below the sea. Each file here says for one such region where its water was. `pipeline/src/atlas/derivations/shores.py` turns it into images of the distance to the shore, which the map lays over its terrain, and into lines for the arms of the river.

```yaml
id: nile-delta
name: Nile delta
box: [28.9, 29.1, 33.6, 32.6]           # west, south, east, north. The changes fade out towards its edge
note: ...                               # short, plain sentences in the present tense
method: ...
uncertainty: ...
sources: [{title: ..., url: ...}]       # works that say it, never invented
reconstruction_until: 8000 BCE          # until then the sea of the terrain's own reconstruction shows

coasts:                                 # in order of time
  - year: 2500 BCE
    line: [[28.9, 30.83], ...]          # the shore from west to east, with the sea to the north
  - year: 1800
    today: true                         # OpenStreetMap's coast
    moved: [[30.28, 0], [30.37, 1.5]]   # kilometres to the north from today's, at some longitudes

waters:                                 # lakes, lagoons and bays
  - name: Lake Mareotis
    shapes:
      - {year: 1200 BCE, area: none}
      - {year: 600 BCE, area: [[29.51, 30.90], ...]}
      - {year: 1990, today: true, area: [...]}   # OpenStreetMap's water inside the area

levels:                                 # lakes that fill a hollow up to a level, in metres above today's sea
  - {name: Lake Moeris, area: [...], levels: [[8000 BCE, 12], [600, -25], [1950, today]]}

rivers:                                 # from the parting to the sea, cut where the water of the time begins
  - {name: Canopic arm, lines: [[[31.24, 30.12], ...]], periods: [[5450 BCE, 900]]}
  - {name: Rosetta arm, openstreetmap: [Rosetta Branch], periods: [[600 BCE, now]]}
```

## Rules

- **Between two years** a shore moves evenly. A change within one year, such as a cut dyke, takes two entries a year apart.
- **From `none` or to `none`** a lake grows from its middle or shrinks to it.
- **A beach** stays between the sea and a lagoon drawn by hand. Today's water comes as it is.
- **What is an estimate is said** in `uncertainty`, or in a comment at the entry.
- Natural Earth's undated rivers and lakes that lie wholly inside the box no longer show, so the file needs every river the map should have there.

## Check and derive

In `pipeline/`:

    uv run python -m atlas.derivations.shores check           # and --links for its Wikipedia articles
    uv run atlas derive world-at-war                          # after a new region, whose rivers it hides
    uv run atlas derive shores --step today                   # 3 minutes, after a change of box or of OpenStreetMap names
    uv run atlas derive shores --step shores

It needs `openstreetmap-egypt-2026` and `atlas.gebco_stream`. Then look at every age in pictures: tests do not see a lake that is missing.
