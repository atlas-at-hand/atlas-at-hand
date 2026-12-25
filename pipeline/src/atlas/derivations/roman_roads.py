"""The roads of the Roman Empire from Itiner-e, as files for the map.

Writes to <release>/<source>/:

- index.json: the boxes that the roads are cut into, each with the file of its roads, and the first and last year shown.
- far.json: for each box in turn, its roads for the map from afar, as [look, first year, last year, line].
- near/<box>.json: the same roads close up, as [look, first year, last year, line, name, road, start, end, works, replaced].
  `road` is the road's own name or the ancient list of stops that gives it, and `works` where its course was taken from.
  Start and end are the source's own dates, and null where it gives none. `replaced` is the year in which a modern road
  took over the line of a road without an end, and 0 for any other.

A look is twice the number of its certainty in CERTAINTIES, and one more for a secondary road. A line is whole numbers:
longitude and latitude of its start, then the steps to each next point, in parts of a degree (FAR, NEAR).

The source dates few roads. The others are built onwards from Rome and from the dated ones, a few kilometres a year, and none
before World at War's map first gives the ground under its middle to Rome (`begun`), so the derivation of world-at-war
goes first. One without an end shows until `road_use` estimates that it went out of use, and to this day where a road of
today follows it. The step `use` compares it with later roads for that (1 minute), and the step
`roads` puts the years of content/roads/end_of_use.yaml to the result, so a change of those needs only the second.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.fetch import SourceLock, raw_path
from atlas.derivations import road_use
from atlas.derivations.road_network import ends, spreading
from atlas.derivations.road_files import FAR, NEAR, Road, astronomical, lengths, packed, write_roads  # noqa: F401
from atlas.importers import itinere
from atlas.importers.itinere import Segment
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
# How many kilometres of main and of secondary road a year were built onwards from each place, and how many years after a
# conquest the last of either was there. Agrippa's roads through Gaul came 20 to 40 years after Caesar, and those of
# Britain within a generation. The numbers are guesses.
PACE, WITHIN = (10.0, 4.0), (45, 140)
CAPITAL = (12.4853, 41.8925)

METHOD = (
    "The main and secondary roads of Itiner-e, found by its authors in archaeological and historical sources and drawn "
    "on maps and pictures from the air and from space. Sea lanes and rivers are left out, and the lines are simplified to within "
    "about 80 metres. The source dates about one road in thirty. Those show from and until its dates. The atlas estimates when "
    "the others were built: onwards from Rome and from the dated roads, some "
    f"{PACE[0]:.0f} kilometres of main road a year and {PACE[1]:.0f} of secondary road, once World at War's borders give the ground to Rome, and at "
    f"most {WITHIN[0]} and {WITHIN[1]} years after that. Many followed older ways. It shows a road without an end for as long as it was probably used. Where main, "
    f"secondary or tertiary roads of today (GRIP4) run along at least half of it, within {road_use.REACH:.0f} metres, people still go that way, "
    "and it shows to this day. Where they do not, it is until old roads there were given up, or at least "
    f"about {road_use.VIABUNDUS_END} if a road of Viabundus follows it. Each road leans towards those it meets, so that few gaps are left. The years of each region are rough estimates and partly guesses. "
    "A road whose ground those "
    f"borders never give to Rome counts as conquered in {HEIGHT_OF_EMPIRE} CE, when the empire was largest."
)
UNCERTAINTY = (
    "Certain roads lie within about 50 metres of the line in mountains and 200 metres in plains. Conjectured roads are known, "
    "but less exactly. Hypothetical roads are known of but not placed, or only thought to have been there. "
    "The year a road was built may be wrong by decades, and the year it went out of use by centuries."
)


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


def begun(segments: list[Segment], held: list[int | None]) -> np.ndarray:
    """The year in which each road was probably built. `held` is the first in which Rome held its ground."""
    lines = [np.array(segment.line) for segment in segments]
    joints, places = ends(lines)
    start = np.array([segment.start is not None for segment in segments])
    opens = np.array([astronomical(s.start) if s.start is not None else HEIGHT_OF_EMPIRE if h is None else h for s, h in zip(segments, held)], float)
    lesser = np.array([itinere.ROADS.index(segment.type) for segment in segments])
    km = np.array([lengths(line)[-1] for line in lines])
    capital = int(np.argmin(np.hypot(*((places - CAPITAL) * [np.cos(np.radians(CAPITAL[1])), 1]).T)))
    year = spreading(joints, places, km, opens, start, np.array(PACE)[lesser], capital)
    middles = np.array([line[len(line) // 2] for line in lines])
    # From a quarter of that time to all of it, so that not even the last ones come in one year.
    latest = opens + np.array(WITHIN)[lesser] * (0.625 + 0.375 * road_use.drift(middles))
    return np.where(start, opens, np.minimum(year, latest)).round().astype(int)


def dated(segment: Segment, begun: int, found: road_use.Use, region: road_use.Region) -> Road:
    """The road with its years. `begun` is when it was probably built."""
    start, end = astronomical(segment.start), astronomical(segment.end)
    if start is not None and end is not None and end < start:
        raise ValueError(f"road {segment.id} ends before it starts")
    first = begun if start is None else start
    if end is not None:
        # If it was gone before Rome came, only its end is known.
        return Road(segment, min(first, end), end)
    off = float(road_use.drift(np.array(middle(segment.line)))[0])
    return Road(segment, first, road_use.end(found, region, first, off), road_use.taken_over(found, region, first, off))


def middle(line: tuple[tuple[float, float], ...]) -> tuple[float, float]:
    point = shapely.line_interpolate_point(shapely.linestrings(line), 0.5, normalized=True)
    return point.x, point.y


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
    for segment, year in zip(segments, begun(segments, Ground(borders).rome(middles)).tolist()):
        found = uses[segment.id]
        kept.append(dated(segment, year, found, regions[found.country]))
    places = {segment.id: place for segment, place in zip(segments, middles)}
    product = write(record, kept, places, release_root)
    print(f"{len(kept)} roads, from {min(r.first for r in kept)} to {max(r.last for r in kept)}")
    return [product]


def write(record: SourceRecord, kept: list[Road], places: dict[int, np.ndarray], release_root: Path) -> VectorSet:
    first_year, last_year = write_roads(record.id, kept, places, release_root)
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


STEPS = {"use": use, "roads": roads}
