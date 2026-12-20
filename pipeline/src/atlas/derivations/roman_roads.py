"""The roads of the Roman Empire from Itiner-e, as files for the map.

Writes to <release>/<source>/:

- index.json: the boxes that the roads are cut into, each with the file of its roads, and the first and last year shown.
- far.json: for each box in turn, its roads for the map from afar, as [look, first year, last year, line].
- near/<box>.json: the same roads close up, as [look, first year, last year, line, name, road, start, end, works].
  `road` is the road's own name or the ancient list of stops that gives it, and `works` where its course was taken from.
  Start and end are the source's own dates, and null where it gives none.

A look is twice the number of its certainty in CERTAINTIES, and one more for a secondary road. A line is whole numbers:
longitude and latitude of its start, then the steps to each next point, in parts of a degree (FAR, NEAR).

The source dates few roads. One that it does not date shows in the years that World at War's map gives the ground
under its middle to Rome. So the derivation of world-at-war goes first.
"""

from __future__ import annotations

import json
import shutil
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from math import floor
from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.chronology import Era, from_era
from atlas.fetch import SourceLock, raw_path
from atlas.importers import itinere
from atlas.importers.itinere import CERTAINTIES, Segment
from atlas.sources import SourceRecord, publication_blockers

ATTRIBUTION = "Itiner-e, Brughmans, Pažout, de Soto and Bjerregaard Vahlstrup (CC BY 4.0), changed"
ROAD_COLOUR = "#8c3b1f"

# The states of World at War that were Rome.
ROME = ("roman-empire", "western-roman-empire", "byzantium")
# The last year the layer shows: the Western Empire's last on World at War's map. The source is about the empire at its
# height, and says nothing of how long roads were in use.
LAST_YEAR = 480
# When the empire was largest on World at War's map. It stands in for a road whose ground that map never gives to Rome.
HEIGHT_OF_EMPIRE = 116

# The size of a box in degrees.
BOX = 5
# How far a line may leave the source's, and the parts of a degree it is written in.
@dataclass(frozen=True)
class Level:
    tolerance: float
    parts: int


FAR, NEAR = Level(0.015, 1_000), Level(0.0007, 10_000)

METHOD = (
    "The main and secondary roads of Itiner-e, found by its authors in archaeological and historical sources and drawn "
    "on maps and pictures from the air and from space. Sea lanes and rivers are left out, and the lines are simplified to within "
    "about 80 metres. The source dates about one road in thirty. Those show from and until its dates. The atlas shows a road "
    "without a start from the year that World at War's borders first give its ground to Rome, and one without an end until the year "
    f"they last do, at the latest {LAST_YEAR} CE. So for most roads the years are an estimate of the atlas: many followed older "
    "ways, many were built long after the conquest, and many stayed in use for centuries after Rome. A road whose ground those "
    f"borders never give to Rome shows from {HEIGHT_OF_EMPIRE} CE, when the empire was largest."
)
UNCERTAINTY = (
    "Certain roads lie within about 50 metres of the line in mountains and 200 metres in plains. Conjectured roads are known, "
    "but less exactly. Hypothetical roads are known of but not placed, or only thought to have been there."
)


@dataclass(frozen=True)
class Road:
    segment: Segment
    first: int
    last: int

    @property
    def look(self) -> int:
        return 2 * CERTAINTIES.index(self.segment.certainty) + itinere.ROADS.index(self.segment.type)


def astronomical(year: int | None) -> int | None:
    """A year as the source writes it, where -312 is 312 BCE."""
    return None if year is None else from_era(abs(year), Era.BCE if year < 0 else Era.CE)


class Ground:
    """Which years World at War's map gives a place to Rome."""

    def __init__(self, folder: Path) -> None:
        index = json.loads((folder / "index.json").read_text())
        regions = json.loads((folder / "regions.json").read_text())
        rome = {i for i, polity in enumerate(index["polities"]) if polity["id"] in ROME}
        if len(rome) != len(ROME):
            raise ValueError(f"World at War no longer has all of {', '.join(ROME)}")
        self.tree = shapely.STRtree(areas(regions))
        self.spans = spans(rome, index["years"], (
            json.loads((folder.parent / change["path"]).read_text()) for change in index["changes"]))

    def rome(self, points: np.ndarray) -> list[tuple[int, int] | None]:
        """For each point the first and the last year it was Rome's, or None. A point just off the coast takes the nearest area."""
        return [self.spans.get(int(atom)) for atom in self.tree.nearest(shapely.points(points))]


def areas(regions: dict) -> list[shapely.Geometry]:
    scale, start = np.array(regions["scale"]), np.array(regions["translate"])
    arcs = [np.cumsum(np.array(a, float), axis=0) * scale + start for a in regions["arcs"]]

    def ring(numbers: Iterable[int]) -> np.ndarray:
        return np.concatenate([arcs[a] if a >= 0 else arcs[~a][::-1] for a in numbers])

    return [shapely.make_valid(shapely.multipolygons([
        shapely.Polygon(ring(part[0]), [ring(hole) for hole in part[1:]]) for part in atom["arcs"]
    ])) for atom in regions["atoms"]]


def spans(rome: set[int], years: list[int], files: Iterable[dict]) -> dict[int, tuple[int, int]]:
    """The first and the last year each area was Rome's, no later than LAST_YEAR. The map shows a year as it stood at its end."""
    first: dict[int, int] = {}
    last: dict[int, int] = {}
    held: set[int] = set()
    entries: list[dict] = []
    for number, file in enumerate(files):
        if number == 0:
            held = {atom for atom, owner in enumerate(file["base"]) if owner in rome}
            first = dict.fromkeys(held, years[0])
        entries += file["entries"]
    for year, entry in zip(years, entries, strict=True):
        if year > LAST_YEAR:
            break
        moves = entry["owners"]
        for atom, owner in zip(moves[::2], moves[1::2]):
            if owner in rome:
                first.setdefault(atom, year)
                held.add(atom)
            elif atom in held:
                held.remove(atom)
                last[atom] = year - 1
    # Land taken and lost within a year was never on the map.
    return {atom: (start, end) for atom, start in first.items() if (end := LAST_YEAR if atom in held else last[atom]) >= start}


def dated(segment: Segment, held: tuple[int, int] | None) -> Road | None:
    """The road with its years, or None for one that was gone before it came."""
    start, end = astronomical(segment.start), astronomical(segment.end)
    since, until = held or (HEIGHT_OF_EMPIRE, LAST_YEAR)
    first = since if start is None else start
    last = until if end is None else end
    if last < first:
        # One date is the source's and the other Rome's rule here, which may be over or not have begun.
        if start is not None and end is not None:
            raise ValueError(f"road {segment.id} ends before it starts")
        first, last = (first, LAST_YEAR) if end is None else (last, last)
    return Road(segment, first, min(last, LAST_YEAR)) if first <= LAST_YEAR else None


def middle(line: tuple[tuple[float, float], ...]) -> tuple[float, float]:
    point = shapely.line_interpolate_point(shapely.linestrings(line), 0.5, normalized=True)
    return point.x, point.y


def packed(line: tuple[tuple[float, float], ...], level: Level) -> list[int]:
    simple = shapely.simplify(shapely.linestrings(line), level.tolerance, preserve_topology=False)
    points = np.rint(shapely.get_coordinates(simple) * level.parts).astype(int)
    steps = np.diff(points, axis=0)
    # Points that round to the same place are one.
    steps = steps[steps.any(axis=1)]
    return [*points[0].tolist(), *steps.ravel().tolist()]


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    release_root = data_dir / "web" / release
    borders = release_root / "world-at-war"
    if not (borders / "index.json").exists():
        raise FileNotFoundError("derive world-at-war first: its borders say when Rome held the ground under a road")
    segments = list(itinere.read_segments(raw_path(data_dir, lock.get(itinere.FILE).sha256)))
    middles = np.array([middle(segment.line) for segment in segments])
    kept = [road for segment, held in zip(segments, Ground(borders).rome(middles)) if (road := dated(segment, held))]
    places = {segment.id: place for segment, place in zip(segments, middles)}
    product = write(record, kept, places, release_root)
    print(f"{len(kept)} of {len(segments)} roads, from {min(r.first for r in kept)} on")
    return [product]


def write(record: SourceRecord, kept: list[Road], places: dict[int, np.ndarray], release_root: Path) -> VectorSet:
    folder = release_root / record.id
    shutil.rmtree(folder, ignore_errors=True)
    boxes: dict[tuple[int, int], list[Road]] = defaultdict(list)
    for road in kept:
        lon, lat = places[road.segment.id]
        boxes[floor(lon / BOX) * BOX, floor(lat / BOX) * BOX].append(road)
    entries, far = [], []
    for (west, south), inside in sorted(boxes.items()):
        # The map draws later roads over earlier ones: the surest last, and main roads over secondary ones.
        inside.sort(key=lambda road: (-road.look, road.segment.id))
        lines = shapely.multilinestrings([shapely.linestrings(road.segment.line) for road in inside])
        low_x, low_y, high_x, high_y = shapely.bounds(lines)
        name = f"{west}_{south}"
        entries.append({
            "box": [floor(low_x * 100) / 100, floor(low_y * 100) / 100, -floor(-high_x * 100) / 100, -floor(-high_y * 100) / 100],
            "path": f"{record.id}/near/{name}.json",
        })
        far.append([[road.look, road.first, road.last, packed(road.segment.line, FAR)] for road in inside])
        _write(folder / "near" / f"{name}.json", [
            [road.look, road.first, road.last, packed(road.segment.line, NEAR), road.segment.name, road.segment.itinerary,
             astronomical(road.segment.start), astronomical(road.segment.end), road.segment.bibliography] for road in inside])
    first_year = min(road.first for road in kept)
    _write(folder / "far.json", far)
    _write(folder / "index.json", {
        "first_year": first_year, "last_year": LAST_YEAR, "far": f"{record.id}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts}, "boxes": entries,
    })
    product = VectorSet(
        id=f"{record.id}-roads", layer="roads", title="Itiner-e", source_id=record.id,
        # The courses are published. Most of the years are the atlas's.
        evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY),
        attribution=ATTRIBUTION, citation=str(record.citation), publishable=not publication_blockers(record),
        first_year=first_year, last_year=LAST_YEAR,
        legend=(LegendEntry(label="Roman road", colour=ROAD_COLOUR),), index=f"{record.id}/index.json",
    )
    write_vectors(release_root, product)
    build_catalogue(release_root)
    return product


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


STEPS = {"roads": roads}
