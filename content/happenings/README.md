# Battles, events and voyages

What happened, moment by moment: who took part, where each was, and what the sources say. The atlas plays each file on the map, and in 3D where the place is one of its cities. `pipeline/src/atlas/derivations/happenings.py` reads and checks the files. A field that is not explained here has its rule there.

**Everything is written once.** One happening is one file, named after its `id`. It names the war and step, the city and the commanders it belongs to, and their panels then list it. So never write a battle again for a second war or a commander's story.

```yaml
id: ides-of-march
name: The Ides of March
kind: event                      # battle, siege, sea-battle, event, voyage
summary: >-                      # what a reader sees first, 1 to 3 sentences
  ...
city: rome                       # optional: a city of the atlas
war: caesars-civil-war           # optional: a war of World at War, with the number of its step, from 1
step: 3
clock: true                      # false for a voyage, which tells days and no hours
days: false                      # optional, with clock: false: only the years are known, roughly. The map then writes "c. 1003" for every date
hypothetical: true               # optional: no source tells the ways between the places. The map then draws them dashed and says so
streets: true                    # optional, in a city: its people keep to the streets of their year, see below
ways: false                      # optional: no lines behind or ahead of anybody, where a unit stands for many small groups over a country and years
frozen: true                     # optional, in a city: snow lies on it and ice on its water, out to some 4 km. The map draws a day in summer otherwise
passages:                        # with it: yards and alleys that the 3D city lacks, as lines
  - [[12.4760, 41.8950], [12.4762, 41.8953]]
start: -44-03-14T20:00           # -44 is 44 BCE. Dates before 15 October 1582 are Julian
end: -44-03-20T16:00
view: {center: [12.481, 41.8936], height: 1900, tilt: 48, heading: 20}   # or {center: [...], size_km: [6, 4]}
sides:
  - {id: plot, name: The conspirators, ink: blue}
units:                           # groups that move together
  - id: senators
    side: others
    name: Senators
    type: crowd                  # crowd: people on foot, as figures. Travellers go by ship, train or aircraft. TYPES in happenings.py has the rest
    commander: brutus            # optional: the id of a person of this file
    strength: 300
    figures: 400                 # optional, for a crowd: more than the usual 70 figures, up to 600. A phone draws 250 at most
    track:                       # where it was. Between two points it moves in a straight line, or along the streets, and its state holds until the next one
      - {t: -44-03-15T08:00, at: [12.4762, 41.8953], frontage_m: 40, depth_m: 25}
      - {t: -44-03-15T11:46, at: [12.4762, 41.8953], state: routed, note: "They run out without a word."}
      - {t: -44-03-15T12:10, at: [12.4772, 41.8943], state: gone}
people:
  - id: caesar
    name: Julius Caesar
    role: Dictator for life
    side: caesar
    commander: julius-caesar     # optional: an id of World at War's commanders
    track:
      - {t: -44-03-15T10:35, at: [12.48695, 41.89145]}
      - {t: -44-03-15T11:30, with: senators}      # goes where the unit goes
    later: "..."                 # optional, for a unit too: what became of them after the story. Their card tells it
    events:                      # killed, wounded and captured mark the person. leaves takes them off the map, with or without a text
      - {t: -44-03-15T11:46, kind: killed, text: "Killed with 23 wounds."}
lines:                           # optional: walls and trenches that people built, drawn in the ink of their side
  - id: siege-wall
    side: romans
    name: The Roman siege wall
    kind: wall                   # or trench
    from: 0070-06-03T08:00       # optional, as is until. Without them it stands all the while
    points: [[35.2270, 31.7806], [35.2305, 31.7840]]   # or ground: [The inner line], names in the battle's file in content/battlefields/
    estimate: true               # the default. false only where the line was measured
    basis: "How its place is known, without a full stop"
snow:                            # optional: snow on the ground around a place
  - {from: 1942-11-19T06:00, until: 1943-02-03T00:00, center: [44.3, 48.7], radius_km: 250, basis: "Who tells of it, and what is estimated"}
moments:                         # what the reader steps through, 6 to 15, or more for a story of several nights
  - t: -44-03-15T11:40
    title: The murder
    view: {center: [12.4764, 41.8954], height: 300, tilt: 55, heading: -80}   # without one, that of the moment before
    body: ["One or two short paragraphs."]
    city_year: -44               # optional: the year in which the 3D city stands, as 78 before Pompeii is buried. It holds until a later moment has another
    facts: [["Wounds", "23"]]
    doubt: "What no source tells, or where they disagree."
notes: ["How we know what we know, and what is estimated."]
sources:
  - {title: "Suetonius, The Lives of the Twelve Caesars", url: "https://www.gutenberg.org/ebooks/6400"}
```

## Rules

- **Never invent a source, a person or a saying.** Name only works that were read. A rough draft is fine: `checked` stays false until every claim has been traced to its source or is named as an estimate, and the panel says so.
- **Estimate, and say so.** Where no source gives the hour or the way, take a likely one and name it in `doubt` or in the notes.
- **Short and plain.** Two to six sentences a moment, in the present tense, for a reader who knows nothing of it. No side is the hero.
- **People, not only leaders.** Show what happened to those who had no say. Do not describe violence for its own sake.
- **A note says what happens at its own time.** The panel lists the notes with their hours and days as the clock runs, so nobody may be told at three in the night what they do that afternoon. Give what comes later its own time, also after the person has left the map (`kind: action`), or put it in `later`. The check finds the plain cases. Say who "he" and "they" are, since each note stands alone.
- **One thread.** Each moment begins where the last one ended: how much time has gone by, and who this is. Tell what happens first, and then the person's past.
- **Take people off the map** (`state: gone`, `kind: leaves`) once nothing more is known of them. The dead stay where they fell, or on board their ship, and leave the map by themselves after a week. A unit may come back at a later point. No line is drawn for the time between.
- **Give two points to whoever waits:** one when they come and one when they go. With one alone they creep towards the next place all the while.
- **Say who is `indoors: true`,** on the point from which they are inside a house. The map then draws no figures on its roof, and writes "(indoors)" behind the name. It ends when they move, or with the next point.
- **A voyage, or an event that goes farther than 50 km, shows its whole way:** a line behind the ship or coach and dots ahead. So give a point at each cape, strait and bend.
- **Where only the places are known,** write `hypothetical: true`, and `route: told` on the point where a stretch begins whose way a source does tell. Where only the years are known, write `days: false`: `t` still needs a day, but nobody sees it.
- **The view shows the people of its moment** until the next one begins, also where they walk to. Begin a moment when its action starts, not when it is over.
- **A fire** is a unit of the type `fire`: one for each quarter that burns, whose `frontage_m` and `depth_m` grow, and `state: destroyed` once it is burnt out. A chain or a bridge across the water is one of the type `floats`, as wide as the water. A **wave** of the sea is one of the type `wave`, which runs along its track: `frontage_m` is the length of its crest, and `depth_m` how far its middle runs ahead of its ends. Water in the streets is one of the type `flood`, a soft patch over the ground that is flooded, drawn fainter while its state is `routed` and the water runs off. A lane sawn through the ice of a `frozen` city is a `flood` too, long and narrow. Smoke, tear gas or poison gas is one of the type `smoke`, a pale cloud over the ground, thinner while it is `routed` and blows away. The outline of a flood or a cloud is always an estimate, so say so in the notes. List them before the people, so that a click finds the people first.
- **A wall or a trench** that somebody built during the story, or before it, is an entry of `lines`, and not a row of units. Its place follows what the sources say of its course, and the map writes "(estimate)" behind its name. `estimate: false` is only for one that was measured, such as a trench built again on its old place. Where the battle's own ground in `content/battlefields/` already has the line, name it with `ground`, so that it is drawn once and its times come from there. The panel tells the `basis` of each.
- **Snow** lies where a source says that it does, and not only because it was winter. `from` and `until` say when, and the `basis` says which of it is an estimate. The map whitens the land around `center`, with a soft edge, and puts the cover `snow` over the whole ground of a battle. Over a state's colour it is faint. The 3D city has `frozen` instead. A ground under snow all the while can have the cover `snow` in its own file, which also holds the ice.
- **Look at every moment** in the app. A crowd must stand in the square, and not on the roof beside it. `facing` turns it.

## People in the streets

Without `streets: true` everybody moves in a straight line, through houses too. With it they take the shortest way along the streets that the 3D city shows in that year. Of most old cities it shows houses and few streets. There they walk between the houses, through gates and over bridges. Ships, and stretches beyond the city's ground, keep to straight lines. After changing a track, a passage or the city's streets, run in `pipeline/`

    uv run python -m atlas.derivations.happening_ways [id]

which needs the city derived, writes the ways to `ways/<id>.json`, to be committed with the story, and names who would have to run or creep. The check says if a way is missing. `happening_ways.py` holds the rules.

- **Put nobody who stands outdoors into a house,** or they walk through its wall. `happening_ways.py` cannot know the doors.
- **Where a river or a wall has a crossing that the city lacks,** as the bridges over the Fleet in London, give it as a line in `passages`.
- **`mounted: true`** on a person who rides or drives lets them go faster than a runner. Units of riders, coaches and tanks do so by their type.
- **Give a point at each corner that a source names**, as for a constable's round. The rest is the shortest way.
- **Somebody whom nobody saw for hours is off the map:** `kind: leaves`, and a point of the track when they are seen again. They do not walk in between.
- **Look at who meets whom.** Two people whose ways cross must have seen each other, or the text says why not.

- **The notes, the map and the panel call every such route hypothetical,** and draw it dashed. Write `route: told` on the point where a stretch begins only if a source names its streets.

## Times that people reported

In a story that rests on witnesses, each time is the one that they gave.

```yaml
- {t: 1888-09-08T04:46, at: [-0.07310, 51.52050], note: "He sits down on the back step.", told: ["between 4.45 a.m. and 4.50 a.m.", "04:45", "04:50"]}
```

- **`told`** holds the very words of the source, then the time by the clock, or the first and last that the words can mean. If somebody else than the person gave it, their name follows the words in brackets. It works on points and on events.
- **The check compares `t` with it.** Never shift a time to make two reports fit together. Show both, and say in `doubt` that they do not agree. If a report cannot be shown at its time, as when a policeman says that he was called before the body was found, `moved` says why, and the panel shows both times.
- **Once a story has one such time, the panel marks every note without `told` as an estimate.**

## The ground of a battle

The 15 battles that World at War tells on sites of their own were taken over from there, and are changed here from now on. Their ground (fields, woods, roads, houses, relief) still comes from those sites: `uv run atlas derive battlefields-2026`, after fetching it. The map draws it under the battle with the same `id` (`web/src/happenings/field/`), and the camera may then come close. Any other battle gets its ground from a file in `content/battlefields/`, whose README says how to write one. Without it, a battle is played on the landscape, from 60 km up, or in the 3D city it names.

## Check

In `pipeline/`:

    uv run python -m atlas.derivations.happenings check [file.yaml] [--links]

It lists faults, and names two happenings that may be one. `--links` also asks Wikipedia whether each cited article exists. Then `uv run atlas derive happenings` writes them for the map.
