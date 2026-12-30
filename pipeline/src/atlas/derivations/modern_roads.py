"""The roads of today with the year in which each was built, as an estimate, in the format of atlas.derivations.roman_roads.

GRIP4 has the highways, primary and secondary roads of the world, and no dates. Each stretch of about PIECE_KM gets its
year from the first of these that has one:

1. OpenHistoricalMap, where its dated roads follow half of the stretch or more (`known`).
2. An old road that the atlas shows until a modern one took its place (`replaced` in the files of the Roman roads and of
   Viabundus). The new road begins in the year that this names. The old one shows on beside it.
3. An estimate (`estimate`). content/roads/built.yaml says from when to when each region built its main roads and its
   motorways. Within that time, places that were settled more densely (HYDE's fields and towns) come first, and primary
   roads before secondary ones. Dates of the first kind within some 100 km then pull the estimate towards them.

No estimate is older than the farms and towns around the road (`settled_since`), which matters where settlers came late, as
in the west of North America.

Roads other than motorways then grow as a network (atlas.derivations.road_network): whole ways between towns, the largest
towns first, and the others once a road leads to them. Where only a motorway joins two towns, there was an older road, and it opens as
one. A date of the first kind says that there was a road by then, so a
way between towns may be older than the date of one part of it.

The same network says where people probably went before (atlas.derivations.old_ways), which is a set of its own.

`dates` compares all that, which takes minutes, and keeps the years in data/derived. `roads` writes the files and prints
how far the estimates lie from known dates that they have not seen. `settlers` takes the old ways of a release that has them
already out of the time before the settlers (content/roads/settlers.yaml), and needs no source but HYDE.
"""

from __future__ import annotations

import json
import multiprocessing
import shutil
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import floor
from pathlib import Path

import numpy as np
import shapely
import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import old_ways, shores
from atlas.derivations.road_files import BOX, FAR, FAR_SHORTEST_KM, NEAR, STILL, cut_again, lengths, packed, whole_lengths, write_json
from atlas.derivations.road_network import MEET, ends, grown, routes
from atlas.derivations.road_use import FINE, WAYS, Line, Points, along, followed, joined, sphere
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.importers import grip, hyde, itinere, ohm_roads, viabundus
from atlas.paths import CONTENT_DIR, SOURCES_DIR
from atlas.sources import SourceRecord, publication_blockers

HIGHWAY, PRIMARY, SECONDARY = 1, 2, 3
# About how long a stretch with one year is, in kilometres.
PIECE_KM = 20.0
# Metres between two looks along a road, and how far away a dated or an older road may lie and still be the same.
STEP, REACH, REACH_OF_OLD = 400.0, 300.0, 800.0
HALF = 0.5
# Before the first, OpenHistoricalMap has mostly Roman roads and round guesses for old tracks. After the last, GRIP4 no
# longer sees what was built, so a later date is that of a change.
KNOWN_FROM, KNOWN_TO = 1700, 2015
# Kilometres within which known dates pull at an estimate, how many of them count, and the weight of the estimate itself.
PULL_KM, PULLERS, OWN = 100.0, 12, 1.5
# A dated road counts once in each square of so many degrees, however many stretches it has.
ONCE = 0.5
# The most years that known dates may put off an estimate. Somebody records the start of a road above all when it is new:
# Osaka's dated roads are of 1965, and its old ones have no date. Without this the city had no roads before the war.
LATE = 35
# How far fields and towns count around a road, in cells of 5 minutes, and how much more a town counts than a field.
AROUND, TOWNS = 4, 20
# No road is estimated to be older than the first year in which the land around it held this part of its fields and towns of
# 1950, or this many square kilometres of them in each cell of 5 minutes. So roads follow settlers across a continent.
FARMED, FARMED_KM2 = 0.05, 1.5
# A town is the most built-up cell of 5 minutes within so many cells, and joins a crossing within so many kilometres.
APART, TO_ROAD_KM = 3, 15.0
# The part of a region's time within which its towns are joined, and how much longer a secondary road counts than a primary.
JOINED, BYWAY = 0.6, 1.4
# The same for a motorway without a date of its own, which has often taken the place of the old main road.
LAST_RESORT = 3.0
# In some countries, such as Mexico and Colombia, the last kilometres of many roads are missing. A piece of the network
# shorter than LOOSE_KM is joined to the nearest road by a straight line of at most LINK_KM, which is an estimate.
LOOSE_KM, LINK_KM = 100.0, 3.0
# How many parts of the known dates are hidden in turn, to see how far the estimates lie from them.
FOLDS = 5


@dataclass(frozen=True)
class Stretches:
    """Stretches of road of one kind and country each."""

    lines: list[np.ndarray]
    kind: np.ndarray
    country: np.ndarray
    # Whether it is an estimated link (`links`) and not in GRIP4.
    link: np.ndarray

    @property
    def middles(self) -> np.ndarray:
        return np.array([line[len(line) // 2] for line in self.lines])


def spots(points: np.ndarray) -> np.ndarray:
    """A number for each place, to about a metre."""
    whole = np.round(points * 1e5).astype(np.int64)
    return whole[:, 0] * 100_000_000 + whole[:, 1]


def tips(lines: np.ndarray) -> np.ndarray:
    """The first points of lines and then their last ones."""
    return shapely.get_coordinates(np.concatenate([shapely.get_point(lines, i) for i in (0, -1)]))


def with_junctions(lines: np.ndarray, points: np.ndarray, owner: np.ndarray, crossing: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The points of lines, the line of each and whether it is a crossing, with a new crossing on every line beside which
    another one ends. In many countries, roads end on a road that has no point there, or a little before it."""
    ends_at = tips(lines)
    reach = MEET / 111_195
    # Degrees of longitude shrink to the north, so look wider and measure afterwards.
    tip, line = shapely.STRtree(lines).query(shapely.points(ends_at), predicate="dwithin", distance=reach / np.cos(np.radians(np.abs(ends_at[:, 1]).clip(max=80))))
    other = tip % len(lines) != line
    tip, line = tip[other], line[other]
    far = shapely.line_locate_point(lines[line], shapely.points(ends_at[tip]))
    on = shapely.get_coordinates(shapely.line_interpolate_point(lines[line], far))
    metres = np.hypot((on[:, 0] - ends_at[tip, 0]) * np.cos(np.radians(on[:, 1])), on[:, 1] - ends_at[tip, 1]) * 111_195
    # Near the end of a line, the ends meet by themselves.
    inside = (metres <= MEET) & (far > reach) & (far < shapely.length(lines[line]) - reach)
    line, far, on = line[inside], far[inside], on[inside].round(5)

    steps = np.append(0, np.hypot(*np.diff(points, axis=0).T))
    steps[np.append(True, np.diff(owner) != 0)] = 0
    gone = np.cumsum(steps)
    along_it = gone - gone[np.searchsorted(owner, owner)]
    order = np.lexsort((np.append(along_it, far), np.append(owner, line)))
    return (np.concatenate([points, on])[order], np.append(owner, line)[order], np.append(crossing, np.ones(len(on), bool))[order])


def between(line: np.ndarray, crossing: np.ndarray) -> Iterator[np.ndarray]:
    """A line from crossing to crossing. `crossing` says which of its points are one."""
    at = np.unique(np.concatenate([[0], np.flatnonzero(crossing), [len(line) - 1]]))
    for a, b in zip(at, at[1:]):
        yield line[a : b + 1]


def cut(line: np.ndarray, km: float = PIECE_KM) -> Iterator[np.ndarray]:
    """A line in parts of about the same length, cut at its points."""
    far = lengths(line)
    parts = max(1, round(far[-1] / km))
    at = np.unique(np.append(np.searchsorted(far, far[-1] * np.arange(parts) / parts), len(line) - 1))
    for a, b in zip(at, at[1:]):
        yield line[a : b + 1]


def links(found: Stretches, dry: Callable[[np.ndarray], np.ndarray]) -> list[tuple[int, np.ndarray]]:
    """The country and the line of each link between a loose piece of the network and the road nearest to one of its ends.
    `dry` says of places whether they are land, since a link never crosses water."""
    joints, crossings = ends(found.lines)
    size = whole_lengths(found.lines)
    _, group = connected_components(csr_matrix((np.ones(len(joints)), joints.T), (len(crossings),) * 2), directed=False)
    piece = group[joints[:, 0]]
    lines = np.array([shapely.linestrings(line) for line in found.lines])
    loose = np.flatnonzero(np.bincount(piece, size)[piece] < LOOSE_KM)
    if len(loose) == 0:
        return []
    ends_at, of = tips(lines[loose]), np.tile(loose, 2)
    wide = LINK_KM / 111.195 / np.cos(np.radians(np.abs(ends_at[:, 1]).clip(max=80)))
    tip, line = shapely.STRtree(lines).query(shapely.points(ends_at), predicate="dwithin", distance=wide)
    other = piece[of[tip]] != piece[line]
    tip, line = tip[other], line[other]
    on = shapely.get_coordinates(shapely.line_interpolate_point(lines[line], shapely.line_locate_point(lines[line], shapely.points(ends_at[tip])))).round(5)
    km = np.hypot((on[:, 0] - ends_at[tip, 0]) * np.cos(np.radians(on[:, 1])), on[:, 1] - ends_at[tip, 1]) * 111.195
    out = []
    # The shortest links first, until each loose piece is joined to a piece that is long, or nothing is near.
    whole, joined_to = np.bincount(piece, size), np.arange(piece.max() + 1)

    def root(i: int) -> int:
        while joined_to[i] != i:
            i = joined_to[i]
        return i

    for i in np.argsort(km, kind="stable").tolist():
        if km[i] > LINK_KM:
            break
        a, b = root(piece[of[tip[i]]]), root(piece[line[i]])
        start, end = ends_at[tip[i]], on[i]
        if a == b or whole[a] >= LOOSE_KM or not dry(np.linspace(start, end, 8)).all():
            continue
        joined_to[a] = b
        whole[b] += whole[a]
        out.append((int(found.country[of[tip[i]]]), np.array([start, end])))
    return out


def land_of_today(data_dir: Path) -> Callable[[np.ndarray], np.ndarray]:
    """Whether places lie above the sea, from GEBCO in cells of 30 arc-seconds."""
    heights = np.load(data_dir / "derived" / "gebco-2026" / "surface.30arcsec.npy", mmap_mode="r")
    parts = heights.shape[1] // 360

    def dry(places: np.ndarray) -> np.ndarray:
        row, column = ((90 - places[:, 1]) * parts).astype(int), ((places[:, 0] + 180) * parts).astype(int)
        return heights[row.clip(0, heights.shape[0] - 1), column % heights.shape[1]] > 0

    return dry


Parts = dict[tuple[int, int, bool], list]


def stretches(path: Path, dry: Callable[[np.ndarray], np.ndarray]) -> Stretches:
    """A region's roads, joined from crossing to crossing and cut into stretches, with links to those that lie loose."""
    parts: Parts = {}
    for roads in grip.read_roads(path):
        for kind in (HIGHWAY, PRIMARY, SECONDARY):
            here = np.flatnonzero((roads.type == kind) & (roads.ends - roads.starts > 1))
            for country in np.unique(roads.country[here]):
                own = here[roads.country[here] == country]
                size = roads.ends[own] - roads.starts[own]
                points = np.repeat(roads.starts[own] - np.append(0, np.cumsum(size)[:-1]), size) + np.arange(size.sum())
                lines = shapely.linestrings(roads.points[points].round(5), indices=np.repeat(np.arange(len(own)), size))
                parts.setdefault((kind, int(country), False), []).append(lines)
    found = joined_up(parts)
    for country, line in links(found, dry):
        parts.setdefault((SECONDARY, country, True), []).append(np.array([shapely.linestrings(line)]))
    return joined_up(parts) if any(link for *_, link in parts) else found


def joined_up(parts: Parts) -> Stretches:
    """Stretches of the lines of each kind and country."""
    # Where three roads or more meet, of whatever kind.
    every = np.concatenate([line for some in parts.values() for line in some])
    met, count = np.unique(spots(tips(every)), return_counts=True)
    groups = [(key, shapely.get_parts(shapely.line_merge(shapely.multilinestrings(np.concatenate(some))))) for key, some in sorted(parts.items())]
    merged = np.concatenate([lines for _, lines in groups])
    points, owner = shapely.get_coordinates(merged, return_index=True)
    points, owner, crossing = with_junctions(merged, points, owner, np.isin(spots(points), met[count > 2]))
    starts = np.append(np.searchsorted(owner, np.arange(len(merged))), len(points))
    lines, kinds, countries, linked, done = [], [], [], [], 0
    for (kind, country, link), own in groups:
        bounds = starts[done : done + len(own) + 1]
        done += len(own)
        whole = [part for a, b in zip(bounds, bounds[1:]) for part in between(points[a:b], crossing[a:b])]
        if not whole:  # nothing but a line without length
            continue
        # Finer than the map draws them, so that nothing is lost here but work.
        size = [len(part) for part in whole]
        between_crossings = shapely.linestrings(np.concatenate(whole), indices=np.repeat(np.arange(len(whole)), size))
        pieces = []
        for line in shapely.simplify(between_crossings, NEAR.tolerance / 2, preserve_topology=False):
            points_left = shapely.get_coordinates(line)
            if len(points_left) > 1 and (points_left[0] != points_left[-1]).any() or len(points_left) > 2:
                pieces.append(points_left)
        if not pieces:
            continue
        cuts = [part for line, km in zip(pieces, whole_lengths(pieces)) for part in (cut(line) if km >= 1.5 * PIECE_KM else (line,))]
        lines += cuts
        kinds += [kind] * len(cuts)
        countries += [country] * len(cuts)
        linked += [link] * len(cuts)
    return Stretches(lines, np.array(kinds, np.int8), np.array(countries, np.int16), np.array(linked, bool))


Span = tuple[int, int]


class Region(BaseModel):
    """When some countries built their roads. content/roads/built.yaml explains the fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    countries: tuple[int, ...]
    roads: Span
    motorways: Span | None
    mixed: bool = False
    note: str
    sources: tuple[str, ...]

    @model_validator(mode="after")
    def _in_order(self) -> Region:
        for span in (self.roads, self.motorways):
            if span is not None and not span[0] < span[1] <= KNOWN_TO:
                raise ValueError(f"{self.name}: {span} must run forward, to {KNOWN_TO} at most, when GRIP4 was made")
        return self

    def span(self, kind: int) -> Span:
        """When the roads of a kind were built. A region without motorways of its own has only large main roads."""
        first, last = self.roads
        if kind == HIGHWAY:
            return self.motorways or self.roads
        # Primary roads came first and secondary ones followed, with much of the time in common.
        third = round((last - first) * 0.3)
        return (first, last - third) if kind == PRIMARY else (first + third, last)


def regions(path: Path = CONTENT_DIR / "roads" / "built.yaml") -> dict[int, Region]:
    """The region of each country."""
    out: dict[int, Region] = {}
    for entry in yaml.safe_load(path.read_text())["regions"]:
        region = Region.model_validate(entry)
        for country in region.countries:
            if country in out:
                raise ValueError(f"country {country} is in both {out[country].name} and {region.name}")
            out[country] = region
    return out


def dated_points(lines: list[Line], years: np.ndarray) -> tuple[Points, np.ndarray]:
    """Points along dated lines, and the year of each: the earliest where several lie in one spot and run one way."""
    looks = along(*joined(lines), FINE)
    spot = np.floor(looks.at / 0.001).astype(np.int64)
    keys = ((spot[:, 0] + 200_000) * 400_000 + spot[:, 1] + 100_000) * WAYS + looks.way
    order = np.lexsort((years[looks.line], keys))
    first = order[np.append(True, np.diff(keys[order]) > 0)]
    return Points(looks.at[first], looks.way[first], looks.line[first]), years[looks.line[first]]


def followed_years(looks: Points, count: int, lines: list[Line], years: np.ndarray, reach: float) -> np.ndarray:
    """The middle year of the dated lines that follow each of `count` stretches, or 0 where they follow less than HALF of it."""
    out = np.zeros(count, np.int16)
    if not lines:
        return out
    points, when = dated_points(lines, years)
    (found,) = followed([looks], points, when.astype(np.int16), reach)
    order = np.lexsort((found, looks.line))
    line, found = looks.line[order], found[order]
    starts, ends = np.searchsorted(line, np.arange(count)), np.searchsorted(line, np.arange(count), "right")
    for i in np.flatnonzero(ends > starts):
        here = found[starts[i] : ends[i]]
        here = here[here > 0]
        if len(here) >= HALF * (ends[i] - starts[i]):
            out[i] = here[len(here) // 2]
    return out


def settled(files: dict[str, Path], year: float) -> np.ndarray:
    """How densely the land around each cell of 5 minutes was farmed and built on in a year."""
    land = hyde.read(files[hyde.CROPLAND], hyde.CROPLAND, year) + TOWNS * hyde.read(files[hyde.URBAN], hyde.URBAN, year)
    return gaussian_filter(land, AROUND, mode=("nearest", "wrap"))


def at_cells(grid: np.ndarray, places: np.ndarray) -> np.ndarray:
    lon, lat = places.T
    return grid[np.clip(((90 - lat) * 12).astype(int), 0, grid.shape[0] - 1), ((lon + 180) * 12).astype(int) % grid.shape[1]]


def settled_since(files: dict[str, Path], places: np.ndarray) -> np.ndarray:
    """The first year, to the nearest ten, in which the land around each place was settled. FARMED says what counts as that."""
    years = np.arange(1700, 1951, 10)
    held = np.array([at_cells(settled(files, year), places) for year in years])
    return years[np.argmax(held >= np.minimum(FARMED * held[-1], FARMED_KM2), axis=0)]


def early(values: np.ndarray, km: np.ndarray) -> np.ndarray:
    """0 for the most densely settled roads and 1 for the least, by the part of all their kilometres before each."""
    order = np.argsort(-values, kind="stable")
    out = np.empty(len(values))
    out[order] = (np.cumsum(km[order]) - km[order] / 2) / km.sum()
    return out


def estimate(kind: np.ndarray, country: np.ndarray, places: np.ndarray, km: np.ndarray, found: dict[int, Region],
             land: dict[int, np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The year of each stretch from its region alone, with the first and the last that its region allows."""
    names = np.array([found[c].name for c in country])
    year, low, high = (np.zeros(len(kind)) for _ in range(3))
    for name in np.unique(names):
        here = names == name
        region = found[int(country[here][0])]
        for number in (HIGHWAY, PRIMARY, SECONDARY):
            own = np.flatnonzero(here & (kind == number))
            if len(own) == 0:
                continue
            first, last = region.span(number)
            # Land settled early weighs as much as land settled late, so a frontier moves across a country.
            part = np.mean([early(at_cells(land[y], places[own]), km[own]) for y in moments((first, last))], axis=0)
            year[own], low[own], high[own] = first + part * (last - first), first, last
    return year, low, high


def moments(span: Span) -> tuple[int, int, int]:
    """The years whose settlement decides who comes first, to the nearest ten."""
    return tuple(round(y / 10) * 10 for y in (span[0], sum(span) / 2, span[1]))


def pulled(year: np.ndarray, places: np.ndarray, known: np.ndarray, known_year: np.ndarray, group: np.ndarray) -> np.ndarray:
    """Estimates drawn towards what known dates near them say. `known` marks the stretches with such a date, and only
    those of one `group` speak for each other. A long road has many stretches, but it is one witness (ONCE)."""
    out = year.copy()
    for number in np.unique(group):
        teachers = np.flatnonzero(known & (group == number))
        others = np.flatnonzero(group == number)
        if len(teachers) == 0:
            continue
        square = np.column_stack([np.floor(places[teachers] / ONCE).astype(int), known_year[teachers]])
        _, road, many = np.unique(square, axis=0, return_inverse=True, return_counts=True)
        mean = lambda values: np.bincount(road.reshape(-1), values) / many
        at = np.column_stack([mean(places[teachers, 0]), mean(places[teachers, 1])])
        away, which = cKDTree(sphere(at)).query(sphere(places[others]), k=min(PULLERS, len(at)))
        away, which = away.reshape(len(others), -1), which.reshape(len(others), -1)
        weight = np.exp(-((away / 1000 / PULL_KM) ** 2))
        off = mean((known_year - year)[teachers].astype(float))[which]
        out[others] += np.minimum((weight * off).sum(axis=1) / (weight.sum(axis=1) + OWN), LATE)
    return out


def towns(files: dict[str, Path], found: dict[int, Region], places: np.ndarray, country: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The crossings that are towns, the year in which each joins the network, and its rank in its region, from 0 for the
    largest, which joins first, to 1. `places` are the crossings, each with a country."""
    out, years, ranks = [], [], []
    names = np.array([found[c].name for c in country])
    for name in np.unique(names):
        here = np.flatnonzero(names == name)
        first, last = found[int(country[here][0])].roads
        built = gaussian_filter(np.mean([hyde.read(files[hyde.URBAN], hyde.URBAN, y) for y in moments((first, last))], axis=0), 0.7)
        row, column = np.nonzero((built == maximum_filter(built, 2 * APART + 1)) & (built > 0))
        middles = np.column_stack([(column + 0.5) / 12 - 180, 90 - (row + 0.5) / 12])
        away, nearest = cKDTree(sphere(places[here])).query(sphere(middles), distance_upper_bound=TO_ROAD_KM * 1000)
        some = np.flatnonzero(np.isfinite(away))
        some = some[np.argsort(-built[row[some], column[some]], kind="stable")]
        nodes = here[nearest[some]]
        nodes = nodes[np.sort(np.unique(nodes, return_index=True)[1])]
        out.append(nodes)
        ranks.append(np.arange(len(nodes)) / max(1, len(nodes)))
        years.append(first + JOINED * (last - first) * ranks[-1])
    return np.concatenate(out), np.concatenate(years), np.concatenate(ranks)


def by_ways(year: np.ndarray, ways: Sequence[np.ndarray], sure: np.ndarray) -> np.ndarray:
    """Years with which each way between two towns opens as a whole, in the middle year of its parts. A road in several
    opens with the first, and one whose year is `sure` may have been there before."""
    out = np.where(sure, year, np.inf)
    for way in ways:
        out[way] = np.minimum(out[way], np.median(year[way]))
    return np.where(np.isfinite(out), out, year)


def replaced_roads(release_root: Path) -> tuple[list[Line], np.ndarray]:
    """The older roads that a modern one replaced, and when, as the release shows them."""
    lines, years = [], []
    for source in (itinere.SOURCE_ID, viabundus.SOURCE_ID):
        if not (release_root / source / "index.json").exists():
            raise FileNotFoundError(f"derive {source} first: its files say when a modern road took over an old one")
        for path in sorted((release_root / source / "near").glob("*.json")):
            for _, _, _, line, *_, replaced in json.loads(path.read_text()):
                if replaced:
                    lines.append(np.cumsum(np.reshape(line, (-1, 2)), axis=0) / NEAR.parts)
                    years.append(replaced)
    return lines, np.array(years, np.int16)


def known_roads(data_dir: Path) -> dict[bool, tuple[list[Line], np.ndarray]]:
    """The dated roads of OpenHistoricalMap: its motorways under True, and all others under False."""
    lock = load_lock(SOURCES_DIR, ohm_roads.SOURCE_ID)
    out = {}
    for motorways in (True, False):
        roads = [road for file in lock.files if file.name.startswith("motorway") == motorways
                 for road in ohm_roads.read_roads(raw_path(data_dir, file.sha256)) if KNOWN_FROM <= road.start <= KNOWN_TO]
        out[motorways] = [np.array(road.line) for road in roads], np.array([road.start for road in roads], np.int16)
    return out


# How a road is drawn: highways are wide, primary roads narrower, and secondary ones show only close up, unless they were
# part of a way between two towns. Those are drawn like primary roads, so that the network is whole from afar too.
LOOKS = {HIGHWAY: 0, PRIMARY: 2, SECONDARY: 1}
# Shorter ends of roads are ramps and links that nobody would see.
SHORTEST_KM = 0.3
# Where a stretch has its year from.
ESTIMATED, REPLACED, KNOWN, LINK = 0, 1, 2, 3

ROAD_COLOUR = "#3f4a57"


def _kept(data_dir: Path, name: str) -> Path:
    return data_dir / "derived" / grip.SOURCE_ID / f"{name.split('_')[1]}.npz"


def compare(path: Path, kept: Path, release_root: Path, data_dir: Path) -> str:
    """Date the roads of one region of GRIP4, and keep them. Gives a line that says how well."""
    found = stretches(path, land_of_today(data_dir))
    count, places = len(found.lines), found.middles
    km = whole_lengths(found.lines)
    looks = along(*joined(found.lines), STEP)
    box = shapely.box(*(places.min(axis=0) - 1), *(places.max(axis=0) + 1))

    def near(lines: list[Line], years: np.ndarray, reach: float) -> np.ndarray:
        inside = np.flatnonzero(shapely.intersects(box, shapely.points([line[len(line) // 2] for line in lines])))
        return followed_years(looks, count, [lines[i] for i in inside], years[inside], reach)

    # Few roads have no country. They take that of the road beside them.
    country = found.country.copy()
    placed = np.flatnonzero(country)
    lost = country == 0
    if lost.any():
        country[lost] = country[placed][cKDTree(sphere(places[placed])).query(sphere(places[lost]))[1]]
    lands = regions()
    if unknown := set(country.tolist()) - lands.keys():
        raise ValueError(f"content/roads/built.yaml has no region for the countries {sorted(unknown)}")

    dated = known_roads(data_dir)
    known_motorway, known_other = near(*dated[True], REACH), near(*dated[False], REACH)
    # Some highways are main roads of old, and the atlas dates them as such.
    plain = np.array([lands[int(c)].motorways is None for c in country])
    mixed = np.array([lands[int(c)].mixed for c in country])
    motorway = (found.kind == HIGHWAY) & ~plain & ~(mixed & (known_motorway == 0))

    lock = load_lock(SOURCES_DIR, hyde.SOURCE_ID)
    files = {name: raw_path(data_dir, lock.get(name).sha256) for name in (hyde.CROPLAND, hyde.URBAN)}
    joints, crossings = ends(found.lines)
    # Together, since each year of HYDE takes half a second to read.
    since, since_there = np.split(settled_since(files, np.concatenate([places, crossings])), [count])
    # The motorways that a source dates are closed to the ways between towns of old, and others are a last resort.
    closed = motorway & (known_motorway > 0)
    on_road = np.zeros(len(crossings), np.int16)
    on_road[joints[~closed].reshape(-1)] = np.repeat(country[~closed], 2)
    usable = np.flatnonzero(on_road)
    town, joins, rank = towns(files, lands, crossings[usable], on_road[usable])
    joins = np.maximum(joins, since_there[usable[town]])
    longer = np.select([closed, motorway, found.kind == SECONDARY], [np.inf, LAST_RESORT, BYWAY], 1)
    ways, whole = routes(joints, len(crossings), km * longer, usable[town], joins, crossings)
    inside = np.zeros(count, bool)
    inside[np.concatenate([np.zeros(0, int), *ways])] = True
    # Where a motorway is the only good way between two towns, it follows an older road that GRIP4 no longer has.
    motorway &= ~inside

    kind = np.where((found.kind == HIGHWAY) & ~motorway, PRIMARY, found.kind)
    known = np.where(motorway, known_motorway, known_other)
    old = np.where(motorway, 0, near(*replaced_roads(release_root), REACH_OF_OLD))
    sure = known > 0
    spans = {lands[int(c)].span(k) for c in np.unique(country) for k in (HIGHWAY, PRIMARY, SECONDARY)}
    land = {year: settled(files, year) for year in sorted({year for span in spans for year in moments(span)})}
    alone, low, high = estimate(kind, country, places, km, lands, land)
    low = np.where(motorway, low, np.maximum([lands[int(c)].roads[0] for c in country], since))
    high = np.maximum(low, high)
    alone = np.where(inside, np.inf, np.clip(alone, low, high))
    for way, when in zip(ways, whole):
        # A way opens once most of the land along it is settled.
        alone[way] = np.minimum(alone[way], max(when, np.percentile(since[way], 75)))

    def dating(teachers: np.ndarray) -> np.ndarray:
        """The year of each road, where only the known dates of `teachers` are known."""
        guess = np.clip(pulled(alone, places, teachers, known, motorway), low, high)
        # A known date says that there was a road by then. So it can make a way between towns older, but not younger.
        guess = np.where(inside, np.minimum(guess, alone), guess)
        year = by_ways(np.where(teachers, known, guess), ways, teachers)
        year = np.where(old > 0, old, year)
        return grown(joints, len(crossings), year, inside | (old > 0), teachers | motorway)

    year = dating(sure)
    how = np.where(old > 0, REPLACED, np.where(sure & (year == known), KNOWN, ESTIMATED))
    how = np.where(found.link, LINK, how)
    # Nobody knows an estimate to the year, but rounded to tens, a tenth of the roads of a decade would open in one day.
    earlier = before(found, joints, crossings, usable[town], rank, np.where(closed, np.inf, km * np.where(found.kind == SECONDARY, BYWAY, 1)),
                     year, near, release_root, files)
    # In squares of 2 degrees, what each year would be without the known dates of its own part of the world.
    fold = (np.floor(places / 2).astype(int) @ [7, 13]) % FOLDS
    unseen = np.choose(fold, [dating(sure & (fold != number)) for number in range(FOLDS)])

    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, points=np.concatenate(found.lines).astype(np.float32), sizes=[len(line) for line in found.lines],
             kind=found.kind, between=inside, motorway=motorway, country=country, alone=alone.astype(np.int16), known=known,
             guess=unseen.astype(np.int16), year=year.astype(np.int16),
             how=how.astype(np.int8), km=km.astype(np.float32), **earlier)
    return f"{km.sum():,.0f} km, dated {km[how == KNOWN].sum() / km.sum():.0%}, from old roads {km[how == REPLACED].sum() / km.sum():.0%}"


def before(found: Stretches, joints: np.ndarray, crossings: np.ndarray, town: np.ndarray, rank: np.ndarray, cost: np.ndarray, built: np.ndarray,
           near: Callable[[list[Line], np.ndarray, float], np.ndarray], release_root: Path, files: dict[str, Path]) -> dict[str, np.ndarray]:
    """The stretches along which people probably went before the roads of today, with the first and the last year of each time."""
    joined = old_ways.joins(crossings[town], rank, lambda year: at_cells(settled(files, year), crossings[town]))
    some = np.isfinite(joined)
    ways, opened = routes(joints, len(crossings), cost, town[some], joined[some], crossings)
    first = np.full(len(found.lines), np.inf)
    for way, year in zip(ways, opened):
        first[way] = np.minimum(first[way], year)
    lines, spans = old_roads(release_root)
    begin, end = (near(lines, spans[:, i] + old_ways.ABOVE_ZERO, old_ways.BESIDE).astype(int) - old_ways.ABOVE_ZERO for i in (0, 1))
    rows = [(i, *span) for i in np.flatnonzero(np.isfinite(first))
            for span in old_ways.gaps(first[i], built[i], None if begin[i] == -old_ways.ABOVE_ZERO else (begin[i], end[i]))]
    out = np.array(rows, int).reshape(-1, 3)
    return {"old": out[:, 0].astype(np.int32), "old_first": out[:, 1].astype(np.int16), "old_last": out[:, 2].astype(np.int16)}


def old_roads(release_root: Path) -> tuple[list[Line], np.ndarray]:
    """The roads of the Roman Empire and of Viabundus as the release shows them, with the first and the last year of each."""
    rows = [row for source in (itinere.SOURCE_ID, viabundus.SOURCE_ID) for path in sorted((release_root / source / "near").glob("*.json"))
            for row in json.loads(path.read_text())]
    return ([np.cumsum(np.reshape(row[3], (-1, 2)), axis=0) / NEAR.parts for row in rows], np.array([row[1:3] for row in rows], np.int16).reshape(-1, 2))


METHOD = (
    "The highways, primary and secondary roads of GRIP4, as they were in about 1997 to 2015, simplified to within about 80 "
    "metres. It has no dates, so the atlas gives each stretch of about 20 km a year. Where OpenHistoricalMap has a dated road "
    "along it, that is the year. Where an older road of the atlas ran along it until a modern one came, it begins then. "
    "Everywhere else the year is an estimate between the first and the last years in which the region built its roads "
    "(content/roads/built.yaml). The shortest ways between towns open first, those of the largest towns before others, and "
    "the other roads follow once a road leads to them, where land was settled densely (HYDE 3.3) before the rest. No "
    "estimate is older than the farms and towns around the road, or than its ground where people drained a lake or the sea. Where only a motorway joins two towns, the atlas takes it "
    "that an older road ran there, which shows as a main road until the motorways near by were built. Known dates near by pull the estimates towards them. Many of these roads follow far older tracks. Roads that were given up or built over before "
    "GRIP4 was made are missing. Where a piece of the network ends at most 3 km short of the next road, a straight line joins them, which is an estimate."
)
ATTRIBUTION = (
    "Roads: GRIP4, Meijer et al. 2018 (CC BY 4.0), with data from © OpenStreetMap contributors (ODbL), changed; years estimated "
    "by Atlas at hand with OpenHistoricalMap (CC0) and HYDE 3.3"
)
OLD_ID, OLD_COLOUR = "old-ways", "#6b4a2b"
OLD_METHOD = (
    "An estimate for the times and places from which the atlas has no source for roads. The towns are the largest ones of the "
    "18th to 20th centuries. Each is joined to the towns near it, by the shortest way over the roads of today (GRIP4), once the "
    "land around it was farmed or built on (HYDE 3.3), the larger towns before the smaller ones. A way shows until the road of "
    "today was built on its line. Where a road of the Roman Empire (Itiner-e) or of northern Europe (Viabundus) runs within "
    f"{old_ways.BESIDE / 1000:.0f} km in the same direction, that road stands in its place. Where content/shores/ has the water of their time, the ways end at it. "
    "In the United States and Canada, in the lowlands and the south of South America and in Australia and New Zealand, settlers from overseas founded "
    "most of today's towns. There a way begins only once their farms had reached the land along it (content/roads/settlers.yaml)."
)
OLD_UNCERTAINTY = (
    "Nobody recorded these ways. That people went from place to place is certain, but which way they took and since when are guesses, which "
    "may be wrong by tens of kilometres and by many centuries. Among herders and hunters there were ways that the atlas does not show, "
    "and so there were everywhere in the Americas and Australia before settlers came. Nobody has mapped them all."
)
OLD_ATTRIBUTION = "Old ways estimated by Atlas at hand with GRIP4, Meijer et al. 2018 (CC BY 4.0), © OpenStreetMap contributors (ODbL) and HYDE 3.3"
UNCERTAINTY = (
    "The roads lie where they are drawn. Most years are estimates, and may be wrong by decades, in places by more than a "
    "century. Compared with known dates that they had not seen, {off}."
)


@dataclass(frozen=True)
class Dated:
    """The stretches of one region of GRIP4 with their years."""

    lines: list[np.ndarray]
    kind: np.ndarray
    # Whether a stretch is part of a way between two towns.
    between: np.ndarray
    year: np.ndarray
    how: np.ndarray
    # The last year in which it is a road of this kind.
    last: np.ndarray


def load(path: Path) -> Dated:
    kept = np.load(path)
    ends = np.cumsum(kept["sizes"])
    lines = np.split(kept["points"].astype(float).round(5), ends[:-1])
    long = np.flatnonzero(kept["km"] >= SHORTEST_KM)
    middles = np.array([lines[i][len(lines[i]) // 2] for i in long]).reshape(-1, 2)
    kind, year, how, last, again = as_built(kept["kind"][long], kept["motorway"][long], kept["country"][long], kept["year"][long], kept["how"][long], middles, regions())
    return Dated([lines[i] for i in [*long, *long[again]]], kind, np.concatenate([kept["between"][long], kept["between"][long][again]]), year, how, last)


# Motorways near by whose years say when a main road became one.
NEAREST_MOTORWAYS = 5


def as_built(kind: np.ndarray, motorway: np.ndarray, country: np.ndarray, year: np.ndarray, how: np.ndarray, places: np.ndarray,
             lands: dict[int, Region]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The kind, first year, how that is known and last year of each stretch, then the same for the stretches `again` a second time.
    GRIP4 tells what a road is today. A highway on the line of an older road was a main road until it was rebuilt, about
    when the motorways near by were built, and in regions without motorways of their own it stays one."""
    older = (kind == HIGHWAY) & ~motorway
    spans = {int(c): None if lands[int(c)].mixed else lands[int(c)].motorways for c in np.unique(country[older])}
    again = np.flatnonzero(older & np.array([spans.get(int(c)) is not None for c in country], bool))
    kind, last = np.where(older, PRIMARY, kind), np.full(len(kind), STILL)
    if len(again) == 0:
        return kind, year, how, last, again
    low, high = np.array([spans[int(c)] for c in country[again]], float).T
    rebuilt = (low + high) / 2
    if motorway.any():
        near = cKDTree(sphere(places[motorway])).query(sphere(places[again]), k=min(NEAREST_MOTORWAYS, motorway.sum()))[1].reshape(len(again), -1)
        rebuilt = np.median(year[motorway][near], axis=1)
    rebuilt = np.maximum(np.clip(rebuilt, low, high).round().astype(int), year[again] + 1)
    last[again] = rebuilt - 1
    return (np.concatenate([kind, np.full(len(again), HIGHWAY)]), np.concatenate([year, rebuilt]), np.concatenate([how, np.full(len(again), ESTIMATED)]),
            np.concatenate([last, np.full(len(again), STILL)]), again)


# Its look, its kind, its first year, how that is known, its last year and its line.
Row = tuple[int, int, int, int, int, shapely.LineString]


def rows(found: Dated) -> dict[tuple[int, int], list[Row]]:
    """The roads of each box, joined again where neighbours have one kind and one year."""
    middles = np.array([line[len(line) // 2] for line in found.lines])
    corner = np.floor(middles / BOX).astype(int) * BOX
    look = np.array([LOOKS[kind] for kind in range(1, 4)])[found.kind - 1]
    look[found.between & (found.kind == SECONDARY)] = LOOKS[PRIMARY]
    keys = np.column_stack([corner, look, found.kind, found.year, found.how, found.last])
    order = np.lexsort(keys.T[::-1])
    out: dict[tuple[int, int], list[Row]] = {}
    for group in np.split(order, np.flatnonzero((np.diff(keys[order], axis=0) != 0).any(axis=1)) + 1):
        west, south, look_of, kind, year, how, last = map(int, keys[group[0]])
        merged = shapely.line_merge(shapely.multilinestrings([shapely.linestrings(found.lines[i]) for i in group]))
        out.setdefault((west, south), []).extend((look_of, kind, year, how, last, line) for line in shapely.get_parts(merged))
    return out


def write(boxes: dict[tuple[int, int], list[Row]], folder: Path) -> tuple[int, int, int]:
    """The files that atlas.derivations.roman_roads describes, with two differences. The index is marked as `dense`, so that
    the map shows fewer of them from afar. A near line has after its look, its years and its line how its year is known
    (ESTIMATED, REPLACED or KNOWN, or LINK for a link that the atlas made) and its kind. Gives the number of roads and the first and the last year."""
    # The map draws later lines over earlier ones: the largest roads last.
    return write_lines({box: [(look, year, last, line, [how, kind]) for look, kind, year, how, last, line in
                              sorted(inside, key=lambda row: (row[0] != LOOKS[SECONDARY], -row[1], row[2], row[3], row[5].coords[0]))]
                        for box, inside in boxes.items()}, folder)


# How an old way is drawn: as a main road that is hypothetical.
OLD_WAY = 4


def settlement(data_dir: Path) -> old_ways.Settlement:
    lock = load_lock(SOURCES_DIR, hyde.SOURCE_ID)
    files = {file.name: raw_path(data_dir, file.sha256) for file in lock.files}
    return old_ways.Settlement(old_ways.settlers(), lambda year: settled(files, year))


def write_old(files: list[Path], folder: Path, dry: shores.DryGround, farms: old_ways.Settlement) -> tuple[int, int, int]:
    """The files of the old ways. A near line has nothing after its line but the word that says what it is."""
    boxes: dict[tuple[int, int], list[Line_]] = {}
    for path in files:
        kept = np.load(path)
        ends_at = np.cumsum(kept["sizes"])
        points = kept["points"].astype(float).round(5)
        lines = [points[ends_at[i] - kept["sizes"][i] : ends_at[i]] for i in kept["old"]]
        if not lines:
            continue
        corner = np.floor(np.array([line[len(line) // 2] for line in lines]) / BOX).astype(int) * BOX
        keys = np.column_stack([corner, kept["old_first"], kept["old_last"]])
        order = np.lexsort(keys.T[::-1])
        for group in np.split(order, np.flatnonzero((np.diff(keys[order], axis=0) != 0).any(axis=1)) + 1):
            west, south, first, last = map(int, keys[group[0]])
            merged = shapely.line_merge(shapely.multilinestrings([shapely.linestrings(lines[i]) for i in group]))
            boxes.setdefault((west, south), []).extend(
                (OLD_WAY, a, b, part, ["way"]) for line in shapely.get_parts(merged)
                for begin, end, way in farms.cut(line, first, last) for a, b, part in dry.cut(way, begin, end))
    return write_lines(boxes, folder)


# A look, the first and the last year, a line, and what the near file tells of it.
Line_ = tuple[int, int, int, shapely.LineString, list]


def write_lines(boxes: dict[tuple[int, int], list[Line_]], folder: Path) -> tuple[int, int, int]:
    shutil.rmtree(folder, ignore_errors=True)
    entries, far, count, years = [], [], 0, [STILL, -STILL]
    for (west, south), inside in sorted(boxes.items()):
        low_x, low_y, high_x, high_y = shapely.bounds(shapely.multilinestrings([row[3] for row in inside]))
        name = f"{west}_{south}"
        entries.append({
            "box": [floor(low_x * 100) / 100, floor(low_y * 100) / 100, -floor(-high_x * 100) / 100, -floor(-high_y * 100) / 100],
            "path": f"{folder.name}/near/{name}.json",
        })
        near = [[look, first, last, packed(line.coords, NEAR), *told] for look, first, last, line, told in inside]
        near = [row for row in near if len(row[3]) > 2]
        km = whole_lengths([shapely.get_coordinates(row[3]) for row in inside])
        small = [[look, first, last, packed(line.coords, FAR)]
                 for (look, first, last, line, _), far_enough in zip(inside, km >= FAR_SHORTEST_KM)
                 if look != LOOKS[SECONDARY] and far_enough]
        write_json(folder / "near" / f"{name}.json", near)
        far.append([row for row in small if len(row[3]) > 2])
        count += len(near)
        years = [min([years[0], *(row[1] for row in near)]), max([years[1], *(row[2] for row in near)])]
    write_json(folder / "far.json", far)
    write_json(folder / "index.json", {
        "first_year": years[0], "last_year": years[1], "dense": True, "far": f"{folder.name}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts}, "boxes": entries,
    })
    return count, *years


def dates(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    root = data_dir / "web" / release
    # Two at a time, since Europe takes 3.5 GB of memory.
    with ProcessPoolExecutor(2, multiprocessing.get_context("spawn")) as pool:
        work = {file.name: pool.submit(compare, raw_path(data_dir, file.sha256), _kept(data_dir, file.name), root, data_dir)
                for file in sorted(lock.files, key=lambda file: -file.size)}
        for name, done in work.items():
            print(f"{name}: {done.result()}")
    return []


def off(files: list[Path]) -> str:
    """How far the estimates of the whole world lie from the dates that were hidden from them."""
    known, guess, motorway = (np.concatenate([np.load(path)[name] for path in files]) for name in ("known", "guess", "motorway"))
    out = []
    for name, group in (("motorways", motorway), ("other roads", ~motorway)):
        away = np.abs(guess.astype(int) - known)[group & (known > 0)]
        out.append(f"half of those of {name} lay within {np.median(away):.0f} years, and nine in ten within {np.percentile(away, 90):.0f}")
    return "; ".join(out)


def on_dry_ground(found: Dated, dry: shores.DryGround) -> Dated:
    """The roads with none on the bed of a lake or a sea that people had not yet drained. A road with a known date keeps it."""
    year = np.where(found.how == KNOWN, found.year, np.maximum(found.year, dry.since(found.lines)))
    kept = np.flatnonzero(year <= found.last)
    return Dated([found.lines[i] for i in kept], found.kind[kept], found.between[kept], year[kept], found.how[kept], found.last[kept])


def old_product(record: SourceRecord, first: int, last: int) -> VectorSet:
    return VectorSet(
        id=OLD_ID, layer="roads", title="Old ways, estimated", source_id=record.id, evidence_class="derived_estimate",
        method=OLD_METHOD, uncertainty=Uncertainty(state="qualitative", text=OLD_UNCERTAINTY), attribution=OLD_ATTRIBUTION,
        citation=str(record.citation), publishable=not publication_blockers(record), first_year=first, last_year=last,
        legend=(LegendEntry(label="Old way, estimated", colour=OLD_COLOUR),), index=f"{OLD_ID}/index.json",
    )


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    root = data_dir / "web" / release
    files = [_kept(data_dir, file.name) for file in lock.files]
    boxes: dict[tuple[int, int], list[Row]] = {}
    dry = shores.DryGround(data_dir)
    for path in files:
        for box, inside in rows(on_dry_ground(load(path), dry)).items():
            boxes.setdefault(box, []).extend(inside)
    count, first_year, _ = write(boxes, root / record.id)
    product = VectorSet(
        id=f"{record.id}-roads", layer="roads", title="GRIP4", source_id=record.id, evidence_class="derived_estimate",
        method=METHOD, uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY.format(off=off(files))), attribution=ATTRIBUTION,
        citation=str(record.citation), publishable=not publication_blockers(record), first_year=first_year, last_year=None,
        legend=(LegendEntry(label="Road of modern times", colour=ROAD_COLOUR),), index=f"{record.id}/index.json",
    )
    ways, first, last = write_old(files, root / OLD_ID, dry, settlement(data_dir))
    old = old_product(record, first, last)
    write_vectors(root, product)
    write_vectors(root, old)
    build_catalogue(root)
    print(f"{ways} old ways from {first} to {last}")
    print(f"{count} roads from {first_year} on. Compared with hidden dates, {off(files)}")
    return [product, old]


def settlers_again(record: SourceRecord, _lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    """Take the time before the settlers out of the old ways that a release has already. `roads` does the same when it makes them,
    but needs all sources of the roads."""
    root = data_dir / "web" / release
    farms = settlement(data_dir)
    print(f"{cut_again(root / OLD_ID, farms.areas, lambda row, line: farms.cut(line, row[1], row[2]))} boxes changed")
    index = json.loads((root / OLD_ID / "index.json").read_text())
    old = old_product(record, index["first_year"], index["last_year"])
    write_vectors(root, old)
    build_catalogue(root)
    return [old]


STEPS = {"dates": dates, "roads": roads, "settlers": settlers_again}
