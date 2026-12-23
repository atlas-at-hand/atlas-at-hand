# People before written history

The human groups of 20,000 to 3000 BCE and their migrations, written by hand. World at War (`world-at-war/content/peoples/`) takes over at 3000 BCE. `pipeline/src/atlas/derivations/early_peoples.py` reads these files, checks them, and turns them into the map's soft areas and arrows.

One file per part of the world. Each entry:

```yaml
- id: magdalenian                # unique here, lower case with hyphens
  name: Magdalenian culture
  kind: culture                  # culture: known from finds. ancestry: known from old DNA. languages: speakers of related languages
  known_from: [archaeology, genetics]   # any of archaeology, genetics, language, writing
  note: >-                       # 2 to 6 short, plain sentences in the present tense, for any reader
    Hunters of reindeer and horse in western Europe. ...
  sources:                       # works that say it, never invented. An empty list says that nobody has looked yet
    - {title: "Magdalenian (Wikipedia)", url: "https://en.wikipedia.org/wiki/Magdalenian"}
  ranges:                        # each shape holds from its date until the next one
    - from: 17000 BCE
      shape: [[-1.5, 43.5], [0.5, 43.2], [2.5, 45.0]]   # [longitude, latitude]: one ring, or a list of rings
  until: 12000 BCE               # not included
  moves:                         # migrations: each arrow shows from its date until its end
    - from: 13500 BCE
      until: 12500 BCE
      known_from: [archaeology, genetics]
      note: Follows the reindeer north as the ice melts.    # optional
      path: [[2.0, 47.0], [5.0, 49.5], [9.5, 51.0]]
```

## Rules

- **Dates** are calendar years with their era: `9500 BCE`, never uncalibrated radiocarbon years. "Before present" (cal BP) counts from 1950, so 11,500 cal BP is 9550 BCE. Round them as the sources do.
- **Shapes are rough on purpose.** The map blurs their edges by about 60 km and hides what lies on the sea of that date. Give 8 to 40 points that follow the land where the group lived. Do not trace a published map.
- **Land and ice were different.** The sea stood up to 120 metres lower, so people lived on Doggerland, Beringia, Sundaland, Sahul and the northern Adriatic plain. No area may lie on an ice sheet. `check` (below) says where an area lies on ice or in the sea of its time.
- **What is not known is said.** The note tells what the evidence is, and names a debate where there is one: the first people in the Americas, how farming spread, where a language family began. Prefer what most scholars hold, and say when others disagree.
- **No area without evidence.** A place without an area says nothing about whether people lived there. But where people are known to have lived and no culture has a name, a plain entry is right, such as "Hunter-gatherers of the Congo basin".
- **After 3000 BCE** World at War shows the peoples and states. An entry that it also has ends at `3000 BCE` under the same name. One that it lacks, such as Corded Ware, may go on until its own end, or until World at War's peoples or states hold its ground.
- **Respect.** Living descendants read this. Use the names that peoples use for themselves where a link is known, and the present-day names of places.

## Check

In `pipeline/`:

    uv run python -m atlas.derivations.early_peoples check [file.yaml]

It reads every file and lists faults, and areas on ice or in the sea. `... check --links` also asks Wikipedia whether each cited article exists.
