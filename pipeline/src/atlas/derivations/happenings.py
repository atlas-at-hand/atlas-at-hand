"""Battles, events and voyages as timed stories, from content/happenings, as files for the map.

Each file is one happening, in one format for all kinds, whose README says how to write one. Writes to
<release>/happenings/ `index.json`, a list of all of them with what the lists and the search need, and `<id>.json`, one
happening with every track and moment. Times are minutes from midnight at the start of its first day, and `day` is the
Julian day number of that day, from which web/src/happenings/time.ts writes the dates.

`python -m atlas.derivations.happenings check [file] [--links]` reads the files and lists what is wrong with them.
"""

from __future__ import annotations

import itertools
import json
import math
import re
import sys
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BeforeValidator, Field, ValidationError, model_validator

from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations.city import place
from atlas.handwritten import Id, Source, Strict, Text, missing_articles
from atlas.handwritten import Point as PointInRange
from atlas.paths import REPO, data_dir
from atlas.sources import SourceRecord, publication_blockers

SOURCE_ID = "happenings"
CONTENT = REPO / "content" / "happenings"
GROUNDS = REPO / "content" / "battlefields"
WARS = REPO / "world-at-war" / "content" / "wars"
COMMANDERS = REPO / "world-at-war" / "content" / "commanders"
# In a story with `streets`, the ways between the points of its tracks. happening_ways.py finds them.
WAYS = "ways"

METHOD = (
    "Written by hand from the works that each story names. Between the places that sources tell of, people and units are drawn "
    "on straight lines, or in some cities on the shortest way along the streets of their year. Hours that no source gives are estimated. Where accounts disagree, the text says so."
)
UNCERTAINTY = "Times and places between the known moments are a sketch. Each story's notes say how well it is known."
ATTRIBUTION = "Battles, events and voyages by Atlas at hand (CC BY-SA 4.0)"

DAY = 1440
# The reader in C takes a second for the largest battle, and the one in Python half a minute.
READER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
# 15 October 1582, the first day of the Gregorian calendar. Earlier dates are Julian, as historians write them.
GREGORIAN = 2299161
WRITTEN = re.compile(r"(-?)(\d{1,4})-(\d{2})-(\d{2})(?:T([01]\d|2[0-3]):([0-5]\d))?")


def day_number(year: int, month: int, day: int) -> int:
    """The Julian day number of a date, with the year before 1 CE counted as 0."""
    a = (14 - month) // 12
    y, m = year + 4800 - a, month + 12 * a - 3
    days = day + (153 * m + 2) // 5 + 365 * y + y // 4
    gregorian = days - y // 100 + y // 400 - 32045
    return gregorian if gregorian >= GREGORIAN else days - 32083


def date_of(number: int) -> tuple[int, int, int]:
    """The year, month and day of a Julian day number."""
    b = (4 * (number + 32044) + 3) // 146097 if number >= GREGORIAN else 0
    c = number + 32044 - 146097 * b // 4 if number >= GREGORIAN else number + 32082
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return 100 * b + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def _minute(value: object) -> int:
    """A written time as minutes since the Julian day 0: "1066-10-14T09:00", "-44-03-15T11:00" for 44 BCE, or a day alone."""
    # YAML reads a plain day as a date.
    match = WRITTEN.fullmatch(value.isoformat() if hasattr(value, "isoformat") else str(value))
    if not match or int(match[2]) == 0:
        raise ValueError(f"write a time as '1066-10-14T09:00', or '-44-03-15T11:00' for 44 BCE, not {value}")
    year, month, day = (1 - int(match[2]) if match[1] else int(match[2])), int(match[3]), int(match[4])
    number = day_number(year, month, day)
    if date_of(number) != (year, month, day):
        raise ValueError(f"there was no such day as {value}")
    return number * DAY + int(match[5] or 0) * 60 + int(match[6] or 0)


def _wrapped(point: object) -> object:
    """A point whose longitude ran on past 180 degrees, as that of a fleet that crosses the date line does."""
    if isinstance(point, list | tuple) and len(point) == 2 and isinstance(point[0], int | float) and 180 < abs(point[0]) <= 360:
        return [round(point[0] - math.copysign(360, point[0]), 6), point[1]]
    return point


Time = Annotated[int, BeforeValidator(_minute)]
Point = Annotated[PointInRange, BeforeValidator(_wrapped)]
Kind = Literal["battle", "siege", "sea-battle", "event", "voyage"]
Ink = Literal["blue", "red", "purple", "orange", "green", "teal", "brown", "magenta", "gold", "slate", "navy", "olive", "none"]
# How each type is drawn, and how wide and deep it is in metres where its track does not say. web/src/happenings/actorLayer.ts draws them.
TYPES: dict[str, tuple[str, float, float]] = {
    "infantry": ("land", 150, 40), "airborne": ("land", 150, 60), "pike": ("land", 100, 50), "musketeers": ("land", 100, 30),
    "cavalry": ("land", 150, 40), "dragoons": ("land", 100, 30), "artillery": ("land", 80, 30), "baggage": ("land", 100, 60),
    "engineers": ("land", 60, 30), "armour": ("land", 300, 200), "headquarters": ("land", 40, 40), "crowd": ("crowd", 40, 40),
    "ship": ("ship", 15, 55), "carrier": ("ship", 30, 250), "submarine": ("ship", 8, 95), "galley": ("ship", 6, 40),
    "landing-craft": ("ship", 9, 50), "aircraft": ("air", 30, 30), "balloon": ("air", 20, 20),
    "train": ("rail", 3, 120),
    # No people: a quarter on fire, whose ground lies burnt once it is `destroyed`, and a chain or a bridge on floats.
    "fire": ("fire", 100, 100), "floats": ("floats", 400, 4),
    # A wave of the sea: as wide as its crest, and as deep as the middle of the crest runs ahead of its ends.
    "wave": ("wave", 5000, 1000),
    # Ground under water, roughly: a flood in the streets. While it is `routed` the water is running off, and it is drawn fainter.
    "flood": ("flood", 1000, 1000),
    # Smoke or gas over the ground. While it is `routed` it blows away, and it is drawn thinner.
    "smoke": ("smoke", 100, 60),
}
State = Literal["formed", "moving", "engaged", "routed", "disabled", "destroyed", "captured", "gone"]
Metres = Annotated[float, Field(gt=0, le=200_000)]


class View(Strict):
    """What the map shows: a box in kilometres from straight above, or in a city a camera that leans."""

    center: Point
    size_km: tuple[Annotated[float, Field(gt=0)], Annotated[float, Field(gt=0)]] | None = None
    height: Annotated[float, Field(ge=120, le=50_000_000)] | None = None
    tilt: Annotated[float, Field(ge=0, le=80)] = 0
    heading: Annotated[float, Field(ge=-360, le=360)] = 0

    @model_validator(mode="after")
    def _one(self) -> "View":
        if (self.size_km is None) == (self.height is None):
            raise ValueError("a view has either size_km or height")
        return self


class Side(Strict):
    id: Id
    name: Text
    ink: Ink = "slate"
    # States of World at War. Read by World at War's own overlay.
    polities: list[str] = []


Clock = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class Timed(Strict):
    """Something at a time, and how the time is known."""

    t: Time
    # The time in the very words of whoever gave it, with their name in brackets if it is somebody else, and by the clock:
    # one time, or the first and the last that it can mean.
    # In a story with such times, those without one are shown as estimates.
    told: tuple[Text, Clock] | tuple[Text, Clock, Clock] | None = None
    # Why the map shows it at another time than the one told.
    moved: Text | None = None

    @model_validator(mode="after")
    def _as_told(self) -> "Timed":
        if self.told is None:
            if self.moved is not None:
                raise ValueError("`moved` says why the time is not the one `told`, which is missing")
            return self
        first, last = (int(clock[:2]) * 60 + int(clock[3:]) for clock in (self.told[1], self.told[-1]))
        meant = (self.t - first) % DAY <= (last - first) % DAY
        if meant == (self.moved is not None):
            raise ValueError(f"it stands at the time told ({self.told[0]}), so `moved` has nothing to explain" if meant
                             else f"it does not stand at the time told ({self.told[0]}): put it there, or say why in `moved`")
        return self


class UnitPoint(Timed):
    at: Point
    facing: float | None = None
    frontage_m: Metres | None = None
    depth_m: Metres | None = None
    # Whether a source tells of the way on to the next point. Any other in a story with `streets` or `hypothetical` ways is a guess.
    route: Literal["told"] | None = None
    # It carries on until a later point changes it, but moving ends with its stretch.
    state: State | None = None
    strength: int | None = None
    # Inside a house from this point until they move or the next point says otherwise. The map then draws no figures.
    indoors: Literal[True] | None = None
    note: Text | None = None
    side: Id | None = None


class Unit(Strict):
    id: Id
    side: Id
    name: Text
    short: Text | None = None
    named: bool = True
    type: str
    echelon: str | None = None
    strength: int | None = None
    # A crowd is drawn with 70 figures at most, or with as many as this, and 250 at most on a phone.
    figures: Annotated[int, Field(gt=70, le=600)] | None = None
    # One of the people of the same file.
    commander: Id | None = None
    track: Annotated[list[UnitPoint], Field(min_length=1)]
    # As with a person.
    later: Text | None = None


class PersonPoint(Timed):
    at: Point | None = None
    # As with a unit.
    route: Literal["told"] | None = None
    # The unit that the person moves with from then on.
    with_: Id | None = Field(None, alias="with")
    # As with a unit.
    indoors: Literal[True] | None = None
    note: Text | None = None

    @model_validator(mode="after")
    def _one(self) -> "PersonPoint":
        if (self.at is None) == (self.with_ is None):
            raise ValueError("a person is either `at` a place or `with` a unit")
        return self


class Happened(Timed):
    kind: Literal["wounded", "killed", "captured", "command", "arrives", "leaves", "action"]
    # What happens at this very time. Somebody may leave the map without a word.
    text: Text | None = None
    at: Point | None = None

    @model_validator(mode="after")
    def _told(self) -> "Happened":
        if self.text is None and self.kind != "leaves":
            raise ValueError("only who leaves needs no text")
        return self


class Person(Strict):
    id: Id
    name: Text
    role: Text | None = None
    side: Id
    # An id of World at War's commanders, whose story then lists this one.
    commander: str | None = None
    # On horseback or in a carriage of their own, so that they may go faster than a runner (happening_ways.py).
    mounted: Literal[True] | None = None
    track: Annotated[list[PersonPoint], Field(min_length=1)]
    events: list[Happened] = []
    # What became of them after the story, or that nobody knows. Their card tells it once they have left it.
    later: Text | None = None


class Moment(Strict):
    t: Time
    title: Text
    # Without one the map stays where the moment before had it.
    view: View | None = None
    # The year in which the 3D city stands, where the story's own shows what it left behind. It holds until a later moment has another.
    city_year: int | None = None
    body: Annotated[list[Text], Field(min_length=1)]
    facts: list[tuple[Text, Text]] = []
    # What no source tells, or where they disagree.
    doubt: Text | None = None


class Place(Strict):
    """A place that the story names and the map does not."""

    name: Text
    at: Point
    text: Text | None = None


class Span(Strict):
    """Something that is there from one time to another, or before the story begins and after it ends. `basis` says how that is known."""

    from_: Time | None = Field(None, alias="from")
    until: Time | None = None
    basis: Text

    @model_validator(mode="after")
    def _in_order(self) -> "Span":
        if self.from_ is not None and self.until is not None and self.from_ >= self.until:
            raise ValueError("it must begin before it ends")
        return self


class Line(Span):
    """A wall or a trench that people built. web/src/happenings/works.ts draws it."""

    id: Id
    side: Id
    name: Text
    # A wall or a rampart, or else a trench or a ditch.
    kind: Literal["wall", "trench"]
    # Where it runs: its corners, or the names of lines in the battle's own ground, whose places and times it takes.
    points: Annotated[list[Point], Field(min_length=2)] | None = None
    ground: Annotated[list[Text], Field(min_length=1)] | None = None
    # False only for one that was measured, such as a trench built again on its old place.
    estimate: bool = True

    @model_validator(mode="after")
    def _one(self) -> "Line":
        if (self.points is None) == (self.ground is None):
            raise ValueError("a line has either `points` or `ground`")
        return self


class Snow(Span):
    """Snow on the ground around a place. Its edge is soft, since nobody drew it."""

    center: Point
    radius_km: Annotated[float, Field(gt=0, le=2000)]


class Happening(Strict):
    id: Id
    name: Text
    kind: Kind
    summary: Annotated[Text, Field(max_length=600)]
    # Whether somebody has compared every claim with its source.
    checked: bool = False
    war: str | None = None
    step: Annotated[int, Field(ge=1)] | None = None
    # A city of the atlas, whose panel then lists it.
    city: str | None = None
    # Whether the hours count. A voyage tells days.
    clock: bool = True
    # Whether its days are known, or at least its months. The map writes the dates of any other story as "c. 1003".
    days: bool = True
    # Whether no source tells the ways between its places, so that the map draws them dashed.
    hypothetical: bool = False
    start: Time
    end: Time
    view: View
    sides: Annotated[list[Side], Field(min_length=1)]
    units: list[Unit] = []
    people: list[Person] = []
    places: list[Place] = []
    lines: list[Line] = []
    snow: list[Snow] = []
    # Whether its people keep to the streets of its city, and the yards and alleys that the city lacks, as lines.
    streets: bool = False
    passages: list[Annotated[list[Point], Field(min_length=2)]] = []
    # Whether the map draws the whole ways of an event that goes farther than 50 km.
    ways: bool = True
    # Whether snow lies on its city and ice on the water. The 3D city is drawn as on a day in summer otherwise.
    frozen: bool = False
    moments: Annotated[list[Moment], Field(min_length=2)]
    notes: list[Text] = []
    sources: list[Source]

    @model_validator(mode="after")
    def _together(self) -> "Happening":
        wrong = []
        if self.start >= self.end:
            wrong.append("it must begin before it ends")
        sides, units, people = [s.id for s in self.sides], [u.id for u in self.units], [p.id for p in self.people]
        ids = [*units, *people, *(line.id for line in self.lines)]
        wrong += [f"{id} is used twice" for id in {i for i in [*ids] if ids.count(i) > 1} | {i for i in sides if sides.count(i) > 1}]
        for who in [*self.units, *self.people]:
            times = [p.t for p in who.track]
            wrong += [f"{who.id}: no side {who.side}"] if who.side not in sides else []
            wrong += [f"{who.id}: its track is not in the order of time"] if any(a >= b for a, b in zip(times, times[1:])) else []
        for unit in self.units:
            wrong += [f"{unit.id}: no type {unit.type}"] if unit.type not in TYPES else []
            wrong += [f"{unit.id}: no person {unit.commander}"] if unit.commander not in (None, *people) else []
            wrong += [f"{unit.id}: only a crowd has figures"] if unit.figures and unit.type != "crowd" else []
            wrong += [f"{unit.id}: no side {p.side}" for p in unit.track if p.side is not None and p.side not in sides]
        wrong += [f"{line.id}: no side {line.side}" for line in self.lines if line.side not in sides]
        wrong += [f"{person.id}: no unit {p.with_}" for person in self.people for p in person.track if p.with_ is not None and p.with_ not in units]
        times = [m.t for m in self.moments]
        if any(a >= b for a, b in zip(times, times[1:])):
            wrong.append("the moments are not in the order of time")
        if times[0] < self.start or times[-1] > self.end:
            wrong.append("a moment lies outside the start and the end")
        if self.streets and self.city is None:
            wrong.append("streets are those of a city")
        if self.frozen and self.city is None:
            wrong.append("frozen is a city: other ground has the cover snow and the kind ice in content/battlefields")
        if self.clock and not self.days:
            wrong.append("without its days a story has no hours: write `clock: false` too")
        if not self.streets and not self.hypothetical and any(p.route for who in [*self.units, *self.people] for p in who.track):
            wrong.append("a route is told only in a story with `streets` or `hypothetical` ways")
        if wrong:
            raise ValueError("; ".join(sorted(wrong)))
        return self


def ways_of(a: Point, b: Point) -> str:
    """The name of the way between two points."""
    return f"{a[0]},{a[1]}>{b[0]},{b[1]}"


def stretches(one: Happening) -> list[tuple[Point, Point, list[tuple[str, int, str]]]]:
    """Every stretch between two places of a track, once, with who goes it on land, in how many minutes and from when.

    Not those of people who have left the map in the meantime, nor those beyond the ground of the story's city.
    """
    found: dict[str, tuple[Point, Point, list]] = {}
    city = next((city for city in place.CITIES if city.id == one.city), None)
    for who in [*one.units, *one.people]:
        if isinstance(who, Unit) and TYPES[who.type][0] != "land" and TYPES[who.type][0] != "crowd":
            continue
        left = [event.t for event in who.events if event.kind == "leaves"] if isinstance(who, Person) else []
        for p, q in zip(who.track, who.track[1:]):
            away = isinstance(who, Unit) and p.state == "gone"
            if p.at is not None and q.at is not None and p.at != q.at and not away and (city is None or within(city, p.at, q.at)) and not any(p.t <= t < q.t for t in left):
                (_, month, day), minute = date_of(p.t // DAY), p.t % DAY
                found.setdefault(ways_of(p.at, q.at), (p.at, q.at, []))[2].append((who.id, q.t - p.t, f"{month:02}-{day:02}T{minute // 60:02}:{minute % 60:02}"))
    return list(found.values())


def within(city: place.City, *spots: Point) -> bool:
    """Whether places lie on the ground of a 3D city."""
    with place.visit(city):
        return all(max(map(abs, place.spot([lat, lon]))) < place.HALF for lon, lat in spots)


def ways(one: Happening) -> dict[str, list[Point]]:
    """The points between the two ends of each stretch, for a story whose people keep to the streets."""
    path = CONTENT / WAYS / f"{one.id}.json"
    return json.loads(path.read_text()) if one.streets and path.exists() else {}


def read(path: Path) -> tuple[Happening | None, list[str]]:
    """The happening of a file, or what is wrong with it."""
    try:
        found = Happening.model_validate(yaml.load(path.read_text(), READER))
    except ValidationError as error:
        return None, [f"{path.name}: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
    return found, [] if found.id == path.stem else [f"{path.name}: its id is {found.id}, and the file must be named after it"]


def everything(paths: list[Path] | None = None) -> tuple[list[Happening], list[str]]:
    found, faults = [], []
    for path in paths or sorted(CONTENT.glob("*.yaml")):
        one, wrong = read(path)
        found += [one] if one else []
        faults += wrong
    faults += [fault for one in found for fault in strangers(one)]
    return sorted(found, key=lambda h: (h.start, h.id)), faults


def strangers(one: Happening) -> list[str]:
    """The ids that the atlas does not know."""
    faults = []
    if one.city is not None and one.city not in {city.id for city in place.CITIES}:
        faults.append(f"{one.id}: the atlas has no city {one.city}")
    if (one.war is None) != (one.step is None):
        faults.append(f"{one.id}: a war and its step come together")
    if one.war is not None:
        # A war's file begins with its year, as in bce0049-caesars-civil-war.yaml.
        files = [path for path in WARS.glob(f"*-{one.war}.yaml") if re.fullmatch(r"(bce)?\d{4}-" + re.escape(one.war), path.stem)]
        steps = _steps(files[0].read_text()) if files else 0
        if one.step is not None and one.step > steps:
            faults.append(f"{one.id}: World at War has no step {one.step} of {one.war}")
    drawn = _lines_of_ground(one)
    faults += [f"{one.id}: {line.id}: the ground in content/battlefields has no line {name!r}" for line in one.lines for name in line.ground or [] if name not in drawn]
    faults += ahead_of_time(one)
    known = ways(one) if one.streets else {}
    faults += [f"{one.id}: {who} has no way for {ways_of(a, b)} yet: run atlas.derivations.happening_ways" for a, b, [(who, *_), *_] in stretches(one) if one.streets and ways_of(a, b) not in known]
    faults += [f"{one.id}: World at War has no commander {id}" for id in commanders(one) if not (COMMANDERS / f"{id}.yaml").exists()]
    return faults


MONTHS = "January February March April May June July August September October November December".split()
DATED = re.compile(rf"(?<![/\d])(\d{{1,2}}) ({'|'.join(MONTHS)})\b(?: (\d{{3,4}})\b)?")
FATE = re.compile(r"\b(later|lived|became|died|that (?:afternoon|evening|night)|(?:the )?next (?:day|morning)|in the morning|not followed|no source|tells? (?:no )?more|leaves the map)\b", re.I)


def ahead_of_time(one: Happening) -> list[str]:
    """Texts of a track that tell of a day still to come, or of what became of somebody, though the reader takes them for what happens then."""
    texts = [(who, point.t, point.note) for who in [*one.units, *one.people] for point in who.track if point.note]
    texts += [(who, event.t, event.text) for who in one.people for event in who.events if event.text]
    faults = []
    for who, time, text in texts:
        now = date_of(time // DAY)
        # A date in brackets is that of a source.
        for day, month, year in DATED.findall(re.sub(r"\([^)]*\)", "", text)):
            if (int(year or now[0]), MONTHS.index(month) + 1, int(day)) > now:
                faults.append(f"{one.id}: {who.id} is told of {day} {month} before it comes: give it its own time, or put it in `later`")
    faults += [f"{one.id}: {who.id} leaves with what came later ({event.text!r}): put it in `later`"
               for who in one.people for event in who.events if event.kind == "leaves" and event.text and FATE.search(event.text)]
    return faults


def _lines_of_ground(one: Happening) -> dict[str, list[tuple[int | None, int | None]]]:
    """The lines that a story may take from its battle's own ground (battlegrounds.py), by name, with the times between which each part stands."""
    path = GROUNDS / f"{one.id}.yaml"
    if not any(line.ground for line in one.lines) or not path.exists():
        return {}
    found: dict[str, list] = {}
    for part in yaml.load(path.read_text(), READER)["features"]:
        if part["kind"] in ("earthwork", "ditch", "wall"):
            found.setdefault(part.get("name"), []).append(tuple(_minute(part[end]) if end in part else None for end in ("from", "until")))
    return found


def _steps(war: str) -> int:
    """The number of steps in a war's file. Its YAML has notes that Python's reader takes for something else, so the lines are counted."""
    lines = war.partition("\nsteps:")[2].splitlines()[1:]
    return sum(line.startswith("  - ") for line in itertools.takewhile(lambda line: not re.match(r"[a-z]", line), lines))


def commanders(one: Happening) -> list[str]:
    return list(dict.fromkeys(person.commander for person in one.people if person.commander))


def likely_doubles(found: list[Happening]) -> list[str]:
    """Happenings of one kind close to each other in place and time, which may be one written twice."""
    out = []
    for i, a in enumerate(found):
        for b in found[i + 1:]:
            if b.start - a.end > 3 * DAY:
                break
            (lon, lat), (east, north) = a.view.center, b.view.center
            if a.kind == b.kind and math.hypot((lon - east) * math.cos(math.radians(lat)), lat - north) < 0.3:
                out.append(f"{a.id} and {b.id} lie close in place and time: are they one?")
    return out


def _view(view: View) -> dict:
    return {"at": view.center, **({"size": view.size_km} if view.size_km else {"height": view.height, "tilt": view.tilt, "heading": view.heading})}


def _some(**fields: object) -> dict:
    return {key: value for key, value in fields.items() if value not in (None, [], ())}


def _time(point: Timed) -> dict:
    return {"told": point.told and point.told[0], "moved": point.moved}


def _states(track: list[UnitPoint]) -> list[str]:
    """The state at each point of a track. One that came back after it had gone is formed again."""
    states = []
    for point in track:
        before = states[-1] if states else "formed"
        states.append(point.state or ("formed" if before in ("moving", "gone") else before))
    return states


def written(one: Happening) -> dict:
    """A happening as the map reads it."""
    day = one.start // DAY
    since = day * DAY
    known = ways(one)
    # The way that leads on from a point of a track to the next.
    onward = lambda track: [known.get(ways_of(p.at, q.at)) if p.at and q and q.at else None for p, q in zip(track, [*track[1:], None])]
    unit_point = lambda p, state, way: _some(m=p.t - since, at=p.at, way=way, facing=p.facing, width=p.frontage_m, depth=p.depth_m,
                                        state=None if state == "formed" else state, strength=p.strength, indoors=p.indoors, note=p.note, side=p.side, sure=p.route and True, **_time(p))
    span = lambda s: {"from": None if s.from_ is None else s.from_ - since, "until": None if s.until is None else s.until - since}
    grounds = _lines_of_ground(one)

    def stands(line: Line) -> dict:
        """From its first part to its last, where the ground says it."""
        starts, ends = zip(*(times for name in line.ground or [] for times in grounds[name])) if line.ground else ((), ())
        return span(line.model_copy(update={"from_": line.from_ if line.from_ or not starts or None in starts else min(starts),
                                            "until": line.until if line.until or not ends or None in ends else max(ends)}))

    carried = lambda values, first: list(itertools.accumulate([first, *values], lambda before, value: before if value is None else value))[1:]
    timed = [p for who in [*one.units, *one.people] for p in [*who.track, *getattr(who, "events", [])]]
    views = carried((m.view for m in one.moments), one.view)
    return {
        **entry(one), "day": day, "from": one.start - since, "until": one.end - since, "clock": one.clock, "view": _view(one.view),
        **({} if one.days else {"days": False}), **({} if one.ways else {"ways": False}),
        **_some(streets=one.streets or None, hypothetical=one.hypothetical or None, frozen=one.frozen or None, reported=any(p.told for p in timed) or None),
        "sides": [{"id": s.id, "name": s.name, "ink": s.ink} for s in one.sides],
        "units": [{
            **_some(id=u.id, side=u.side, name=u.name, short=u.short, type=u.type, echelon=u.echelon, strength=u.strength, figures=u.figures, commander=u.commander, later=u.later),
            "looks": TYPES[u.type][0], "size": TYPES[u.type][1:], **({} if u.named else {"named": False}), "track": [unit_point(p, state, way) for p, state, way in zip(u.track, _states(u.track), onward(u.track))],
        } for u in one.units],
        "people": [{
            **_some(id=p.id, side=p.side, name=p.name, role=p.role, commander=p.commander, later=p.later),
            "track": [_some(m=q.t - since, at=q.at, way=way, **{"with": q.with_}, indoors=q.indoors, note=q.note, sure=q.route and True, **_time(q)) for q, way in zip(p.track, onward(p.track))],
            "events": [_some(m=e.t - since, kind=e.kind, text=e.text, at=e.at, **_time(e)) for e in p.events],
        } for p in one.people],
        "places": [_some(name=p.name, at=p.at, text=p.text) for p in one.places],
        **_some(lines=[{**_some(id=line.id, side=line.side, name=line.name, kind=line.kind, at=line.points, ground=line.ground, basis=line.basis.rstrip("."), **stands(line)),
                        **({} if line.estimate else {"measured": True})} for line in one.lines],
                snow=[_some(at=s.center, radius=s.radius_km, basis=s.basis.rstrip("."), **span(s)) for s in one.snow]),
        "moments": [_some(m=m.t - since, title=m.title, view=_view(view), cityYear=year, body=m.body, facts=m.facts, doubt=m.doubt)
                    for m, view, year in zip(one.moments, views, carried((m.city_year for m in one.moments), None))],
        "notes": one.notes, "sources": [_some(title=s.title, url=s.url) for s in one.sources],
    }


def entry(one: Happening) -> dict:
    """What the lists and the search tell of it."""
    (first, *_), (last, *_) = date_of(one.start // DAY), date_of(one.end // DAY)
    return {"id": one.id, "name": one.name, "kind": one.kind, "summary": one.summary, "years": [first, last], "at": one.view.center,
            "moments": len(one.moments), "checked": one.checked,
            **_some(city=one.city, war=one.war, step=one.step and one.step - 1, commanders=commanders(one))}


def happenings(record: SourceRecord, _files, data: Path, release: str) -> list[VectorSet]:
    found, faults = everything()
    if faults:
        raise ValueError("content/happenings has faults:\n" + "\n".join(faults))
    root = data / "web" / release
    folder = root / SOURCE_ID
    folder.mkdir(parents=True, exist_ok=True)
    kept = {f"{one.id}.json": written(one) for one in found} | {"index.json": [entry(one) for one in found]}
    for old in set(p.name for p in folder.glob("*.json")) - set(kept):
        (folder / old).unlink()
    for name, content in kept.items():
        (folder / name).write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")))
    product = VectorSet(
        id=SOURCE_ID, layer="happenings", title="Battles, events and voyages", source_id=record.id, evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION, citation=str(record.citation),
        publishable=not publication_blockers(record), first_year=min(date_of(one.start // DAY)[0] for one in found),
        last_year=max(date_of(one.end // DAY)[0] for one in found), legend=(), index=f"{SOURCE_ID}/index.json",
    )
    write_vectors(root, product)
    build_catalogue(root)
    print("\n".join([*likely_doubles(found), f"{len(found)} happenings, {sum(len(one.moments) for one in found)} moments"]))
    return [product]


STEPS = {"happenings": happenings}


def main(arguments: list[str]) -> int:
    if arguments[:1] != ["check"]:
        print(__doc__)
        return 2
    names = [a for a in arguments[1:] if not a.startswith("--")]
    found, faults = everything([CONTENT / f"{Path(name).stem}.yaml" for name in names] or None)
    if "--links" in arguments:
        faults += [f"Wikipedia has no article {title!r}" for title in missing_articles(s for one in found for s in one.sources)]
    print("\n".join([*faults, *likely_doubles(found), f"{len(found)} happenings, {len(faults)} faults"]))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
