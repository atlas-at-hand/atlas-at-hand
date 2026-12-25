# How to save what you find

The atlas shows the roads of the world at any date from 20,000 BCE to today. Its rule is historic accuracy: a road is drawn only where a
source says it ran, from when it was built until it stopped being used. What nobody has documented is written down as unknown, never guessed.

Each researcher writes three files in this folder, named after the topic:

1. `<topic>.md`: the notes, with a link to the source after every claim.
2. `<topic>-datasets.yaml`: every dataset or map series with the lines of roads that the atlas could use.
3. `<topic>-roads.yaml`: the roads and road networks themselves, one entry each.

```yaml
# <topic>-datasets.yaml
- name: Michelin Roads 1910-1930
  what: Roads of France and Great Britain, traced from Michelin maps
  area: France, Great Britain
  years: [1910, 1930]           # the years the data speak of, BCE as negative
  dates_per_road: no            # yes, some or no: does each line have its own years?
  form: vector lines (GeoPackage)   # or: scanned maps, georeferenced; scanned maps; printed map; list of stops
  url: https://...
  licence: CC BY 4.0            # in the source's own words, or "not stated"
  licence_url: https://...      # where you read it
  size: 120 MB                  # if stated
  opened: yes                   # did you open the page of the dataset itself? yes or no
  note: What it leaves out, and how good it is.
```

```yaml
# <topic>-roads.yaml
- name: Göta landsväg
  other_names: []
  kind: main road               # track, main road, paved road, turnpike, post road, military road, motorway, network ...
  stops: [Stockholm, Södertälje, Nyköping]      # places in order, as the source names them; [] if it does not say
  built: {year: 1660, words: "the source's own words about when"}       # year: null when no source says
  out_of_use: {year: null, words: null}         # and the same for when it stopped being used, or was replaced
  replaced_by: null             # and in which year, if a source says
  course_known: archaeology, maps of 1702       # how anyone knows where it ran
  sources:
    - {title: "...", url: "https://...", says: "which of the claims above it backs"}
  confidence: high              # high, medium or low, and why, if not high
  note: null
```

Rules:
- Every year and every course has a source that you opened yourself. A search result's summary is not a source.
- Copy the words about dates exactly. Where sources disagree, give both.
- `null` is a good answer. A year worked out by yourself is not.
- The best source is a scholarly work, an archive, a road authority or the map itself. Wikipedia may point the way; if it is all there is, say so.
