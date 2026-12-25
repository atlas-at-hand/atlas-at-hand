"""When each Roman road that its source does not date went out of use, as an estimate.

A road shows for as long as it was used, so the question is whether later roads still follow it. `use` looks at every
road each STEP metres. A later road follows it there if it runs the same way within REACH. If that holds for half of
the road or more, people still go that way: the road shows on, and `taken_over` estimates when a modern road took its line.
Otherwise it was given up long before.
A road that is left as a gap between two others would be odd, so each takes half its answer from the roads that it meets
(`with_neighbours`). Of the roads kept, that joins 92% into networks of over 1,000 km, where each road on its own gives
85%. content/roads/end_of_use.yaml says when either happened, region by region, and `end` picks the year in that span.

Roads are dense in some countries, so some run along a Roman one by chance. `use` therefore asks the same about the
same roads moved aside by 3 km, and prints both: in 2026 modern roads followed 61% of the kilometres, and 3% of those
moved aside. Local roads (GRIP4's class 5) are left out, because with them it was 64% and 7%.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from scipy.sparse import csr_array
from scipy.spatial import cKDTree

from atlas.derivations.road_files import STILL
from atlas.fetch import load_lock, raw_path
from atlas.importers import grip, viabundus
from atlas.importers.itinere import Segment
from atlas.paths import CONTENT_DIR, SOURCES_DIR

EARTH = 6_371_008.8
# Metres between two looks along a Roman road, and between the points that stand for a later one.
STEP, FINE = 200.0, 100.0
# How far in metres a later road may lie from a Roman one and still follow it: today's roads, and those of Viabundus,
# which are drawn less exactly.
REACH, REACH_OF_1500 = 400.0, 1_000.0
# The part of a Roman road that later ones must follow.
HALF = 0.5
# Viabundus has the roads that were in use between 1350 and this year.
VIABUNDUS_END = 1650
# The lowest of GRIP4's classes that counts: tertiary roads.
LOWEST = 4
# How much of the answer for a road is its own. The rest comes from the roads that it meets.
OWN = 0.5
# How far aside the same roads are moved to see what chance does.
ASIDE = 3_000.0
# Degrees of a square that later roads are compared in, one after the other, to save memory.
SQUARE = 2.5
# Degrees of a cell of the rough map that says where a later road is worth a closer look.
CELL = 0.02
# Two roads run the same way if their directions are in the same of this many parts of a half turn, or in neighbouring ones.
WAYS = 12

Line = Sequence[tuple[float, float]] | np.ndarray


@dataclass(frozen=True)
class Points:
    """Points along lines: longitude and latitude, the direction as a part of a half turn, and the line of each."""

    at: np.ndarray
    way: np.ndarray
    line: np.ndarray


def along(points: np.ndarray, starts: np.ndarray, ends: np.ndarray, step: float) -> Points:
    """A point in the middle of every `step` metres or less of each line."""
    first = np.ones(len(points), bool)
    first[ends - 1] = False
    a = np.flatnonzero(first)
    line = np.repeat(np.arange(len(starts)), np.maximum(ends - starts - 1, 0))
    here, there = points[a], points[a + 1]
    across = np.cos(np.radians((here[:, 1] + there[:, 1]) / 2))
    dx, dy = (there[:, 0] - here[:, 0]) * across, there[:, 1] - here[:, 1]
    length = np.radians(np.hypot(dx, dy)) * EARTH
    real = length > 0.01
    here, there, dx, dy, length, line = here[real], there[real], dx[real], dy[real], length[real], line[real]
    count = np.ceil(length / step).astype(int)
    piece = np.repeat(np.arange(len(count)), count)
    part = (np.arange(len(piece)) - np.repeat(np.cumsum(count) - count, count) + 0.5) / count[piece]
    way = (np.arctan2(dy, dx) / np.pi * WAYS).astype(int) % WAYS
    return Points(here[piece] + (there - here)[piece] * part[:, None], way[piece], line[piece])


def joined(lines: Iterable[Line]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    arrays = [np.asarray(line, float)[:, :2] for line in lines]
    sizes = np.array([len(a) for a in arrays])
    return np.concatenate(arrays), np.cumsum(sizes) - sizes, np.cumsum(sizes)


def sphere(at: np.ndarray) -> np.ndarray:
    lon, lat = np.radians(at).T
    return np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]) * EARTH


class Near:
    """The cells around some points."""

    def __init__(self, at: np.ndarray) -> None:
        self.low = np.floor(at.min(axis=0) / CELL).astype(int) - 2
        size = np.floor(at.max(axis=0) / CELL).astype(int) - self.low + 3
        self.cells = np.zeros(size, bool)
        x, y = (np.floor(at / CELL).astype(int) - self.low).T
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                self.cells[x + dx, y + dy] = True

    def holds(self, at: np.ndarray) -> np.ndarray:
        x, y = (np.floor(at / CELL).astype(int) - self.low).T
        inside = (x >= 0) & (y >= 0) & (x < self.cells.shape[0]) & (y < self.cells.shape[1])
        out = np.zeros(len(at), bool)
        out[inside] = self.cells[x[inside], y[inside]]
        return out


class Later:
    """Later roads as points, sorted by the way they run."""

    def __init__(self, at: np.ndarray, way: np.ndarray, kind: np.ndarray) -> None:
        self.kinds, self.trees = [], []
        for number in range(WAYS):
            here = way == number
            self.kinds.append(kind[here])
            self.trees.append(cKDTree(sphere(at[here])) if here.any() else None)

    def follow(self, points: Points, reach: float) -> np.ndarray:
        """The lowest kind among the nearest later roads of each way that run along within reach, or 0 where there is none."""
        out = np.zeros(len(points.at), np.int16)
        places = sphere(points.at)
        for number in range(WAYS):
            here = np.flatnonzero(points.way == number)
            for beside in (number - 1, number, (number + 1) % WAYS):
                if self.trees[beside] is None or len(here) == 0:
                    continue
                away, which = self.trees[beside].query(places[here], distance_upper_bound=reach, workers=-1)
                found = np.isfinite(away)
                kind = self.kinds[beside][which[found]]
                hit = here[found]
                out[hit] = np.where(out[hit] == 0, kind, np.minimum(out[hit], kind))
        return out


def followed(looks: Sequence[Points], later: Points, kind: np.ndarray, reach: float) -> list[np.ndarray]:
    """For each set of looks, what `Later.follow` finds, worked out square by square."""
    def square(at: np.ndarray) -> np.ndarray:
        return np.floor(at / SQUARE).astype(int) @ [1_000, 1]

    cells = square(later.at)
    order = np.argsort(cells, kind="stable")
    cells = cells[order]
    out = [np.zeros(len(points.at), np.int16) for points in looks]
    # A road just over the edge of a square is missed, which is a few looks in a thousand.
    for cell in np.unique(cells):
        inside = order[slice(*np.searchsorted(cells, [cell, cell + 1]))]
        tree = Later(later.at[inside].astype(float), later.way[inside], kind[inside])
        for points, found in zip(looks, out):
            here = np.flatnonzero(square(points.at) == cell)
            if len(here):
                found[here] = tree.follow(Points(points.at[here], points.way[here], points.line[here]), reach)
    return out


def moved(points: Points) -> Points:
    """The same looks ASIDE metres to the left of the road."""
    angle = (points.way + 0.5) / WAYS * np.pi
    across = np.cos(np.radians(points.at[:, 1]))
    step = np.degrees(ASIDE / EARTH)
    return replace(points, at=points.at + np.column_stack([-np.sin(angle) / across, np.cos(angle)]) * step)


@dataclass(frozen=True)
class Use:
    """What later roads tell of one Roman road."""

    # The part of it that today's roads follow, and their mean class there, from 1 for highways to LOWEST. Both lean
    # towards those of the roads that it meets.
    today: float
    kind: float
    # The part that the roads of 1350 to 1650 follow.
    medieval: float
    # The country it lies in, as ISO 3166 numbers it.
    country: int


def use(segments: Sequence[Segment], data_dir: Path) -> dict[int, Use]:
    looks = along(*joined(segment.line for segment in segments), STEP)
    control = moved(looks)
    near = Near(np.concatenate([looks.at, control.at]))
    at, way, kind, some, country = [], [], [], [], []
    lock = load_lock(SOURCES_DIR, grip.SOURCE_ID)
    for file in lock.files:
        if not any(region in file.name for region in grip.OLD_WORLD):
            continue
        for roads in grip.read_roads(raw_path(data_dir, file.sha256)):
            # A few roads have no country.
            placed = np.flatnonzero(roads.country)[::10]
            some.append(roads.points[roads.starts[placed]])
            country.append(roads.country[placed])
            points = along(roads.points, roads.starts, roads.ends, FINE)
            keep = np.flatnonzero(roads.type[points.line] <= LOWEST)
            keep = keep[near.holds(points.at[keep])]
            at.append(points.at[keep].astype(np.float32))
            way.append(points.way[keep].astype(np.int8))
            kind.append(roads.type[points.line[keep]].astype(np.int8))
    later = Points(np.concatenate(at), np.concatenate(way), np.zeros(0, int))
    (now, chance) = followed([looks, control], later, np.concatenate(kind), REACH)
    old = along(*joined(viabundus.read_land_roads(raw_path(
        data_dir, load_lock(SOURCES_DIR, viabundus.SOURCE_ID).get(viabundus.FILE).sha256))), FINE)
    (then, chance_then) = followed([looks, control], old, np.ones(len(old.at), np.int8), REACH_OF_1500)

    count = np.maximum(np.bincount(looks.line, minlength=len(segments)), 1)

    def part(found: np.ndarray) -> np.ndarray:
        return np.bincount(looks.line, found > 0, len(segments)) / count

    today, medieval = part(now), part(then)
    classes = np.bincount(looks.line, now, len(segments)) / np.maximum(today * count, 1)
    for name, real, beside in (("today's roads", today, part(chance)), ("Viabundus", medieval, part(chance_then))):
        share = [count[p >= HALF].sum() / count.sum() for p in (real, beside)]
        print(f"{name} follow {share[0]:.1%} of the kilometres, and {share[1]:.1%} of the same moved {ASIDE / 1000:.0f} km aside")
    # A road that nothing follows has no class, so it counts as much as it is followed.
    classes = with_neighbours(segments, count, today * classes)
    today = with_neighbours(segments, count, today)
    classes = classes / np.maximum(today, 1e-9)
    middles = np.array([segment.line[len(segment.line) // 2] for segment in segments])
    _, nearest = cKDTree(sphere(np.concatenate(some))).query(sphere(middles))
    lands = np.concatenate(country)[nearest]
    return {segment.id: Use(round(float(t), 3), round(float(k), 2), round(float(m), 3), int(c))
            for segment, t, k, m, c in zip(segments, today, classes, medieval, lands)}


def with_neighbours(segments: Sequence[Segment], length: np.ndarray, values: np.ndarray) -> np.ndarray:
    """A value of each road, drawn towards those of the roads that meet its ends, the longer the more."""
    ends = np.array([segment.line[end][:2] for segment in segments for end in (0, -1)])
    _, place = np.unique(ends.round(4), axis=0, return_inverse=True)
    road = np.arange(len(ends)) // 2
    touches = csr_array((np.ones(len(ends)), (road, place.ravel())), (len(segments), place.max() + 1))
    meets = (touches @ touches.T).tocoo()
    other = meets.row != meets.col
    a, b = meets.row[other], meets.col[other]
    total = np.bincount(a, length[b], len(segments))
    out = values
    # Each round halves what is left to change, so this is close enough.
    for _ in range(12):
        around = np.bincount(a, length[b] * out[b], len(segments)) / np.maximum(total, 1e-9)
        out = np.where(total > 0, OWN * values + (1 - OWN) * around, values)
    return out


Span = tuple[int, int]


class Region(BaseModel):
    """When roads went out of use in some countries. The file itself explains the fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    countries: tuple[int, ...]
    given_up: Span
    replaced: Span
    note: str
    sources: tuple[str, ...]

    @model_validator(mode="after")
    def _in_order(self) -> Region:
        if not self.given_up[0] < self.given_up[1] <= self.replaced[0] < self.replaced[1]:
            raise ValueError(f"{self.name}: roads are given up before others are replaced, and each span runs forward")
        return self


def regions(path: Path = CONTENT_DIR / "roads" / "end_of_use.yaml") -> dict[int, Region]:
    """The region of each country."""
    out: dict[int, Region] = {}
    for entry in yaml.safe_load(path.read_text())["regions"]:
        region = Region.model_validate(entry)
        for country in region.countries:
            if country in out:
                raise ValueError(f"country {country} is in both {out[country].name} and {region.name}")
            out[country] = region
    return out


def drift(at: np.ndarray) -> np.ndarray:
    """A number from -1 to 1 for each place, nearly the same for places close by. Estimates for a whole region that
    lean on it do not all fall in one year, and neighbours still change together."""
    lon, lat = np.asarray(at, float).reshape(-1, 2).T
    return (np.sin(lon * 5.1 + lat * 2.3) + np.sin(lat * 7.7 - lon * 3.1 + 1.3) + np.sin(lon * 11.9 + lat * 9.1 + 4.2)) / 3


def chance(at: np.ndarray) -> np.ndarray:
    """A number from 0 to 1 for each place, always the same and unlike that of its neighbours."""
    lon, lat = np.asarray(at, float).reshape(-1, 2).T
    return (np.sin(lon * 127.1 + lat * 311.7) * 43758.5453) % 1


# How many years `drift` may move an estimate.
DRIFT = 12


def taken_over(found: Use, region: Region, start: int, off: float = 0) -> int:
    """The estimated year in which a modern road took over the line of a road from `start`, or 0 where none did."""
    if found.today < HALF:
        return 0
    (first, last), part = region.replaced, (found.kind - 1) / (LOWEST - 1)
    first = max(first, start)
    return max(round(first + part * max(last - first, 0) + off * DRIFT), start + 1)


def end(found: Use, region: Region, start: int, off: float = 0) -> int:
    """The estimated last year of use of a road from `start`: STILL where a road of today follows it."""
    if found.today >= HALF:
        return STILL
    first, last = region.given_up
    # A road built after others were given up had its own time.
    first = max(first, start)
    year = max(round(first + found.today / HALF * max(last - first, 0) + off * DRIFT), start)
    return max(year, VIABUNDUS_END + round(off * DRIFT)) if found.medieval >= HALF else year


def save(uses: dict[int, Use], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({number: [u.today, u.kind, u.medieval, u.country] for number, u in uses.items()}))


def load(path: Path) -> dict[int, Use]:
    return {int(number): Use(*values) for number, values in json.loads(path.read_text()).items()}
