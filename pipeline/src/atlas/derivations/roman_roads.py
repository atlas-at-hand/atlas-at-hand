"""The roads of the Roman Empire from Itiner-e, as files for the map.

Writes to <release>/<source>/:

- index.json: the boxes that the roads are cut into, each with the file of its roads, and the first and last year shown.
- far.json: for each box in turn, its roads for the map from afar, as [look, first year, last year, line].
- near/<box>.json: the same roads close up, as [look, first year, last year, line, name, road, start, end, works, replaced].
  `road` is the road's own name or the ancient list of stops that gives it, and `works` where its course was taken from.
  Start and end are the source's own dates, and null where it gives none. `replaced` is 1 for a road without an end that
  shows until a modern road took its place, and 0 for any other.

A look is twice the number of its certainty in CERTAINTIES, and one more for a secondary road. A line is whole numbers:
longitude and latitude of its start, then the steps to each next point, in parts of a degree (FAR, NEAR).

The source dates few roads. One without a start shows from the year that World at War's map first gives the ground
under its middle to Rome, so the derivation of world-at-war goes first. One without an end shows until `road_use`
estimates that it went out of use. The step `use` compares it with later roads for that (1 minute), and the step
`roads` puts the years of content/roads/end_of_use.yaml to the result, so a change of those needs only the second.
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
from atlas.derivations import road_use
from atlas.importers import itinere
from atlas.importers.itinere import CERTAINTIES, Segment
from atlas.sources import SourceRecord, publication_blockers

ATTRIBUTION = (
    "Itiner-e, Brughmans, Pažout, de Soto and Bjerregaard Vahlstrup (CC BY 4.0), changed; "
    "last years estimated with GRIP4 (Meijer et al.), Viabundus 2.1 (CC BY 4.0) and © OpenStreetMap contributors"
)
ROAD_COLOUR = "#8c3b1f"

# The states of World at War that were Rome.
ROME = ("roman-empire", "western-roman-empire", "byzantium")
# The last year in which Rome may first hold the ground under a road: the Western Empire's last on World at War's map.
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
    "without a start from the year that World at War's borders first give its ground to Rome, though many followed older ways "
    "and many were built long after the conquest. It shows one without an end for as long as it was probably used. Where main, "
    f"secondary or tertiary roads of today (GRIP4) run along at least half of it, within {road_use.REACH:.0f} metres, that is until "
    "modern roads were built in that region. Where they do not, it is until old roads there were given up, or at least "
    f"{road_use.VIABUNDUS_END} if a road of Viabundus follows it. Each road leans towards those it meets, so that few gaps are left. The years of each region are rough estimates and partly guesses. "
    "A road whose ground those "
    f"borders never give to Rome shows from {HEIGHT_OF_EMPIRE} CE, when the empire was largest."
)
UNCERTAINTY = (
    "Certain roads lie within about 50 metres of the line in mountains and 200 metres in plains. Conjectured roads are known, "
    "but less exactly. Hypothetical roads are known of but not placed, or only thought to have been there. "
    "The year a road went out of use may be wrong by centuries."
)


@dataclass(frozen=True)
class Road:
    segment: Segment
    first: int
    last: int
    # Whether it shows until a modern road took its place.
    replaced: bool = False

    @property
    def look(self) -> int:
        return 2 * CERTAINTIES.index(self.segment.certainty) + itinere.ROADS.index(self.segment.type)


def astronomical(year: int | None) -> int | None:
    """A year as the source writes it, where -312 is 312 BCE."""
    return None if year is None else from_era(abs(year), Era.BCE if year < 0 else Era.CE)


class Ground:
    """When World at War's map first gives a place to Rome."""

    def __init__(self, folder: Path) -> None:
        index = json.loads((folder / "index.json").read_text())
        regions = json.loads((folder / "regions.json").read_text())
        rome = {i for i, polity in enumerate(index["polities"]) if polity["id"] in ROME}
        if len(rome) != len(ROME):
            raise ValueError(f"World at War no longer has all of {', '.join(ROME)}")
        self.tree = shapely.STRtree(areas(regions))
        self.first = conquests(rome, index["years"], (
            json.loads((folder.parent / change["path"]).read_text()) for change in index["changes"]))

    def rome(self, points: np.ndarray) -> list[int | None]:
        """For each point the first year it was Rome's, or None. A point just off the coast takes the nearest area."""
        return [self.first.get(int(atom)) for atom in self.tree.nearest(shapely.points(points))]


def areas(regions: dict) -> list[shapely.Geometry]:
    scale, start = np.array(regions["scale"]), np.array(regions["translate"])
    arcs = [np.cumsum(np.array(a, float), axis=0) * scale + start for a in regions["arcs"]]

    def ring(numbers: Iterable[int]) -> np.ndarray:
        return np.concatenate([arcs[a] if a >= 0 else arcs[~a][::-1] for a in numbers])

    return [shapely.make_valid(shapely.multipolygons([
        shapely.Polygon(ring(part[0]), [ring(hole) for hole in part[1:]]) for part in atom["arcs"]
    ])) for atom in regions["atoms"]]


def conquests(rome: set[int], years: list[int], files: Iterable[dict]) -> dict[int, int]:
    """The first year each area was Rome's, up to LAST_YEAR. The map shows a year as it stood at its end."""
    first: dict[int, int] = {}
    entries: list[dict] = []
    for number, file in enumerate(files):
        if number == 0:
            first = {atom: years[0] for atom, owner in enumerate(file["base"]) if owner in rome}
        entries += file["entries"]
    for year, entry in zip(years, entries, strict=True):
        if year > LAST_YEAR:
            break
        moves = entry["owners"]
        for atom, owner in zip(moves[::2], moves[1::2]):
            if owner in rome:
                first.setdefault(atom, year)
            elif first.get(atom) == year:
                # Land taken and lost within a year was never on the map.
                del first[atom]
    return first


def dated(segment: Segment, held: int | None, found: road_use.Use, region: road_use.Region) -> Road:
    """The road with its years. `held` is the first in which Rome held its ground."""
    start, end = astronomical(segment.start), astronomical(segment.end)
    if start is not None and end is not None and end < start:
        raise ValueError(f"road {segment.id} ends before it starts")
    first = start if start is not None else HEIGHT_OF_EMPIRE if held is None else held
    if end is not None:
        # If it was gone before Rome came, only its end is known.
        return Road(segment, min(first, end), end)
    return Road(segment, first, max(road_use.end(found, region, first), first), found.today >= road_use.HALF)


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


def _segments(lock: SourceLock, data_dir: Path) -> list[Segment]:
    return list(itinere.read_segments(raw_path(data_dir, lock.get(itinere.FILE).sha256)))


def _use_file(data_dir: Path) -> Path:
    return data_dir / "derived" / itinere.SOURCE_ID / "use.json"


def use(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    road_use.save(road_use.use(_segments(lock, data_dir), data_dir), _use_file(data_dir))
    return []


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    release_root = data_dir / "web" / release
    borders = release_root / "world-at-war"
    if not (borders / "index.json").exists():
        raise FileNotFoundError("derive world-at-war first: its borders say when Rome held the ground under a road")
    segments = _segments(lock, data_dir)
    uses, regions = road_use.load(_use_file(data_dir)), road_use.regions()
    if unknown := {uses[segment.id].country for segment in segments} - regions.keys():
        raise ValueError(f"content/roads/end_of_use.yaml has no region for the countries {sorted(unknown)}")
    middles = np.array([middle(segment.line) for segment in segments])
    kept = []
    for segment, held in zip(segments, Ground(borders).rome(middles)):
        found = uses[segment.id]
        kept.append(dated(segment, held, found, regions[found.country]))
    places = {segment.id: place for segment, place in zip(segments, middles)}
    product = write(record, kept, places, release_root)
    print(f"{len(kept)} roads, from {min(r.first for r in kept)} to {max(r.last for r in kept)}")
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
             astronomical(road.segment.start), astronomical(road.segment.end), road.segment.bibliography, int(road.replaced)] for road in inside])
    first_year, last_year = min(road.first for road in kept), max(road.last for road in kept)
    _write(folder / "far.json", far)
    _write(folder / "index.json", {
        "first_year": first_year, "last_year": last_year, "far": f"{record.id}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts}, "boxes": entries,
    })
    product = VectorSet(
        id=f"{record.id}-roads", layer="roads", title="Itiner-e", source_id=record.id,
        # The courses are published. Most of the years are the atlas's.
        evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY),
        attribution=ATTRIBUTION, citation=str(record.citation), publishable=not publication_blockers(record),
        first_year=first_year, last_year=last_year,
        legend=(LegendEntry(label="Roman road", colour=ROAD_COLOUR),), index=f"{record.id}/index.json",
    )
    write_vectors(release_root, product)
    build_catalogue(release_root)
    return product


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


STEPS = {"use": use, "roads": roads}
