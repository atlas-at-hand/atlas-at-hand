"""The roads of today with the year in which each was built, as an estimate, in the format of atlas.derivations.roman_roads.

GRIP4 has the highways, primary and secondary roads of the world, and no dates. Each stretch of about PIECE_KM gets its
year from the first of these that has one:

1. OpenHistoricalMap, where its dated roads follow half of the stretch or more (`known`).
2. An old road that the atlas shows until a modern one took its place (`replaced` in the files of the Roman roads and of
   Viabundus). The new road begins when the old one ends.
3. An estimate (`estimate`). content/roads/built.yaml says from when to when each region built its main roads and its
   motorways. Within that time, places that were settled more densely (HYDE's fields and towns) come first, and primary
   roads before secondary ones. Dates of the first kind within some 100 km then pull the estimate towards them.

`dates` compares all that, which takes minutes, and keeps the years in data/derived. `roads` writes the files and prints
how far the estimates lie from known dates that they have not seen.
"""

from __future__ import annotations

import json
import multiprocessing
import shutil
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from math import floor
from pathlib import Path

import numpy as np
import shapely
import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations.road_files import BOX, FAR, NEAR, packed, write_json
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
PULL_KM, PULLERS, OWN = 100.0, 12, 0.6
# How far fields and towns count around a road, in cells of 5 minutes, and how much more a town counts than a field.
AROUND, TOWNS = 4, 20


@dataclass(frozen=True)
class Stretches:
    """Stretches of road of one kind and country each."""

    lines: list[np.ndarray]
    kind: np.ndarray
    country: np.ndarray

    @property
    def middles(self) -> np.ndarray:
        return np.array([line[len(line) // 2] for line in self.lines])


def lengths(line: np.ndarray) -> np.ndarray:
    """Kilometres from the start of a line to each of its points."""
    steps = np.diff(np.radians(line), axis=0)
    across = np.cos(np.radians((line[1:, 1] + line[:-1, 1]) / 2))
    return np.append(0, np.cumsum(np.hypot(steps[:, 0] * across, steps[:, 1]) * 6371.0088))


def cut(line: np.ndarray, km: float = PIECE_KM) -> Iterator[np.ndarray]:
    """A line in parts of about the same length, cut at its points."""
    far = lengths(line)
    parts = max(1, round(far[-1] / km))
    at = np.unique(np.append(np.searchsorted(far, far[-1] * np.arange(parts) / parts), len(line) - 1))
    for a, b in zip(at, at[1:]):
        yield line[a : b + 1]


def stretches(path: Path) -> Stretches:
    """A region's roads, joined from crossing to crossing and cut into stretches."""
    parts: dict[tuple[int, int], list[shapely.LineString]] = {}
    for roads in grip.read_roads(path):
        for kind in (HIGHWAY, PRIMARY, SECONDARY):
            here = np.flatnonzero((roads.type == kind) & (roads.ends - roads.starts > 1))
            for country in np.unique(roads.country[here]):
                own = here[roads.country[here] == country]
                size = roads.ends[own] - roads.starts[own]
                points = np.repeat(roads.starts[own] - np.append(0, np.cumsum(size)[:-1]), size) + np.arange(size.sum())
                lines = shapely.linestrings(roads.points[points].round(5), indices=np.repeat(np.arange(len(own)), size))
                parts.setdefault((kind, int(country)), []).append(lines)
    lines, kinds, countries = [], [], []
    for (kind, country), some in sorted(parts.items()):
        # Finer than the map draws them, so that nothing is lost here but work.
        merged = shapely.get_parts(shapely.line_merge(shapely.multilinestrings(np.concatenate(some))))
        for line in shapely.simplify(merged, NEAR.tolerance / 2, preserve_topology=False):
            points = shapely.get_coordinates(line)
            if len(points) > 1 and (points[0] != points[-1]).any() or len(points) > 2:
                cuts = list(cut(points))
                lines += cuts
                kinds += [kind] * len(cuts)
                countries += [country] * len(cuts)
    return Stretches(lines, np.array(kinds, np.int8), np.array(countries, np.int16))


Span = tuple[int, int]


class Region(BaseModel):
    """When some countries built their roads. content/roads/built.yaml explains the fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    countries: tuple[int, ...]
    roads: Span
    motorways: Span | None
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
    those of one `group` speak for each other."""
    out = year.copy()
    for number in np.unique(group):
        teachers = np.flatnonzero(known & (group == number))
        others = np.flatnonzero(group == number)
        if len(teachers) == 0:
            continue
        away, which = cKDTree(sphere(places[teachers])).query(sphere(places[others]), k=min(PULLERS, len(teachers)))
        away, which = away.reshape(len(others), -1), which.reshape(len(others), -1)
        weight = np.exp(-((away / 1000 / PULL_KM) ** 2))
        off = (known_year - year)[teachers][which]
        out[others] += (weight * off).sum(axis=1) / (weight.sum(axis=1) + OWN)
    return out


def replaced_roads(release_root: Path) -> tuple[list[Line], np.ndarray]:
    """The older roads that a modern one replaced, and when, as the release shows them."""
    lines, years = [], []
    for source in (itinere.SOURCE_ID, viabundus.SOURCE_ID):
        if not (release_root / source / "index.json").exists():
            raise FileNotFoundError(f"derive {source} first: a modern road begins when the old one under it ends")
        for path in sorted((release_root / source / "near").glob("*.json")):
            for _, _, last, line, *_, replaced in json.loads(path.read_text()):
                if replaced:
                    lines.append(np.cumsum(np.reshape(line, (-1, 2)), axis=0) / NEAR.parts)
                    years.append(last)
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


# How a road is drawn: highways are wide, primary roads narrower, and secondary ones show only close up.
LOOKS = {HIGHWAY: 0, PRIMARY: 2, SECONDARY: 1}
# The last year of a road that is still there, which the map reads as such.
STILL = 9999
# Shorter ends of roads are ramps and links that nobody would see.
SHORTEST_KM = 0.3
# Where a stretch has its year from.
ESTIMATED, REPLACED, KNOWN = 0, 1, 2

ROAD_COLOUR = "#3f4a57"


def _kept(data_dir: Path, name: str) -> Path:
    return data_dir / "derived" / grip.SOURCE_ID / f"{name.split('_')[1]}.npz"


def compare(path: Path, kept: Path, release_root: Path, data_dir: Path) -> str:
    """Date the roads of one region of GRIP4, and keep them. Gives a line that says how well."""
    found = stretches(path)
    count, places = len(found.lines), found.middles
    km = np.array([lengths(line)[-1] for line in found.lines])
    looks = along(*joined(found.lines), STEP)
    box = shapely.box(*(places.min(axis=0) - 1), *(places.max(axis=0) + 1))

    def near(lines: list[Line], years: np.ndarray, reach: float) -> np.ndarray:
        inside = np.flatnonzero(shapely.intersects(box, shapely.points([line[len(line) // 2] for line in lines])))
        return followed_years(looks, count, [lines[i] for i in inside], years[inside], reach)

    dated = known_roads(data_dir)
    motorway = found.kind == HIGHWAY
    known = np.where(motorway, near(*dated[True], REACH), near(*dated[False], REACH))
    old = np.where(motorway, 0, near(*replaced_roads(release_root), REACH_OF_OLD))

    # Few roads have no country. They take that of the road beside them.
    country = found.country.copy()
    placed = np.flatnonzero(country)
    lost = country == 0
    if lost.any():
        country[lost] = country[placed][cKDTree(sphere(places[placed])).query(sphere(places[lost]))[1]]
    lands = regions()
    if unknown := set(country.tolist()) - lands.keys():
        raise ValueError(f"content/roads/built.yaml has no region for the countries {sorted(unknown)}")
    spans = {lands[int(c)].span(k) for c in np.unique(country) for k in (HIGHWAY, PRIMARY, SECONDARY)}
    lock = load_lock(SOURCES_DIR, hyde.SOURCE_ID)
    files = {name: raw_path(data_dir, lock.get(name).sha256) for name in (hyde.CROPLAND, hyde.URBAN)}
    land = {year: settled(files, year) for year in sorted({year for span in spans for year in moments(span)})}
    alone, low, high = estimate(found.kind, country, places, km, lands, land)
    sure = known > 0
    year = np.clip(pulled(alone, places, sure, known, motorway), low, high)
    year = np.where(old > 0, old, np.round(year / 10) * 10)
    # Where an old road ran until a modern one came, there was a road all along.
    year = np.where(sure, np.where(old > 0, np.minimum(known, old), known), year)
    how = np.where(sure & (year == known), KNOWN, np.where(old > 0, REPLACED, ESTIMATED))

    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, points=np.concatenate(found.lines).astype(np.float32), sizes=[len(line) for line in found.lines],
             kind=found.kind, country=country, alone=alone.astype(np.int16), known=known,
             guess=unseen(alone, low, high, places, sure, known, motorway).astype(np.int16), year=year.astype(np.int16),
             how=how.astype(np.int8), km=km.astype(np.float32))
    return f"{km.sum():,.0f} km, dated {km[how == KNOWN].sum() / km.sum():.0%}, from old roads {km[how == REPLACED].sum() / km.sum():.0%}"


def unseen(alone: np.ndarray, low: np.ndarray, high: np.ndarray, places: np.ndarray, sure: np.ndarray, known: np.ndarray,
           motorway: np.ndarray) -> np.ndarray:
    """What each estimate would be without the known dates of its own part of the world, in squares of 2 degrees."""
    fold = (np.floor(places / 2).astype(int) @ [7, 13]) % 5
    guess = alone.copy()
    for number in range(5):
        hidden = fold == number
        guess[hidden] = np.clip(pulled(alone, places, sure & ~hidden, known, motorway), low, high)[hidden]
    return guess


METHOD = (
    "The highways, primary and secondary roads of GRIP4, as they were in about 1997 to 2015, simplified to within about 80 "
    "metres. It has no dates, so the atlas gives each stretch of about 20 km a year. Where OpenHistoricalMap has a dated road "
    "along it, that is the year. Where an older road of the atlas ran along it until a modern one came, it begins then. "
    "Everywhere else the year is an estimate: between the first and the last years in which the region built its roads "
    "(content/roads/built.yaml), land that was settled densely (HYDE 3.3) comes first, and known dates near by pull the "
    "estimate towards them. Many of these roads follow far older tracks. Roads that were given up or built over before "
    "GRIP4 was made are missing."
)
ATTRIBUTION = (
    "Roads: GRIP4, Meijer et al. 2018 (CC BY 4.0), with data from © OpenStreetMap contributors (ODbL), changed; years estimated "
    "by Atlas at hand with OpenHistoricalMap (CC0) and HYDE 3.3"
)
UNCERTAINTY = (
    "The roads lie where they are drawn. Most years are estimates, and may be wrong by decades, in places by more than a "
    "century. Compared with known dates that they had not seen, {off}."
)


@dataclass(frozen=True)
class Dated:
    """The stretches of one region of GRIP4 with their years."""

    lines: list[np.ndarray]
    kind: np.ndarray
    year: np.ndarray
    how: np.ndarray


def load(path: Path) -> Dated:
    kept = np.load(path)
    ends = np.cumsum(kept["sizes"])
    lines = np.split(kept["points"].astype(float).round(5), ends[:-1])
    long = np.flatnonzero(kept["km"] >= SHORTEST_KM)
    return Dated([lines[i] for i in long], kept["kind"][long], kept["year"][long], kept["how"][long])


Row = tuple[int, int, int, shapely.LineString]


def rows(found: Dated) -> dict[tuple[int, int], list[Row]]:
    """The roads of each box, joined again where neighbours have one kind and one year."""
    middles = np.array([line[len(line) // 2] for line in found.lines])
    corner = np.floor(middles / BOX).astype(int) * BOX
    keys = np.column_stack([corner, found.kind, found.year, found.how])
    order = np.lexsort(keys.T[::-1])
    out: dict[tuple[int, int], list[Row]] = {}
    for group in np.split(order, np.flatnonzero((np.diff(keys[order], axis=0) != 0).any(axis=1)) + 1):
        west, south, kind, year, how = map(int, keys[group[0]])
        merged = shapely.line_merge(shapely.multilinestrings([shapely.linestrings(found.lines[i]) for i in group]))
        out.setdefault((west, south), []).extend((kind, year, how, line) for line in shapely.get_parts(merged))
    return out


def write(boxes: dict[tuple[int, int], list[Row]], folder: Path) -> tuple[int, int]:
    """The files that atlas.derivations.roman_roads describes, with two differences. The index is marked as `dense`, so that
    the map shows fewer of them from afar. A near line has after its look, its years and its line only how its year is known
    (ESTIMATED, REPLACED or KNOWN). Gives the number of roads and the first year."""
    shutil.rmtree(folder, ignore_errors=True)
    entries, far, count, first = [], [], 0, STILL
    for (west, south), inside in sorted(boxes.items()):
        # The map draws later lines over earlier ones: the largest roads last.
        inside.sort(key=lambda row: (-row[0], row[1], row[2], row[3].coords[0]))
        low_x, low_y, high_x, high_y = shapely.bounds(shapely.multilinestrings([row[3] for row in inside]))
        name = f"{west}_{south}"
        entries.append({
            "box": [floor(low_x * 100) / 100, floor(low_y * 100) / 100, -floor(-high_x * 100) / 100, -floor(-high_y * 100) / 100],
            "path": f"{folder.name}/near/{name}.json",
        })
        near = [[LOOKS[kind], year, STILL, packed(line.coords, NEAR), how] for kind, year, how, line in inside]
        near = [row for row in near if len(row[3]) > 2]
        small = [[LOOKS[kind], year, STILL, packed(line.coords, FAR)] for kind, year, _, line in inside if kind != SECONDARY]
        write_json(folder / "near" / f"{name}.json", near)
        far.append([row for row in small if len(row[3]) > 2])
        count, first = count + len(near), min([first, *(row[1] for row in near)])
    write_json(folder / "far.json", far)
    write_json(folder / "index.json", {
        "first_year": first, "last_year": STILL, "dense": True, "far": f"{folder.name}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts}, "boxes": entries,
    })
    return count, first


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
    known, guess, kind = (np.concatenate([np.load(path)[name] for path in files]) for name in ("known", "guess", "kind"))
    out = []
    for name, group in (("motorways", kind == HIGHWAY), ("other roads", kind != HIGHWAY)):
        away = np.abs(guess.astype(int) - known)[group & (known > 0)]
        out.append(f"half of those of {name} lay within {np.median(away):.0f} years, and nine in ten within {np.percentile(away, 90):.0f}")
    return "; ".join(out)


def roads(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[VectorSet]:
    root = data_dir / "web" / release
    files = [_kept(data_dir, file.name) for file in lock.files]
    boxes: dict[tuple[int, int], list[Row]] = {}
    for path in files:
        for box, inside in rows(load(path)).items():
            boxes.setdefault(box, []).extend(inside)
    count, first_year = write(boxes, root / record.id)
    product = VectorSet(
        id=f"{record.id}-roads", layer="roads", title="GRIP4", source_id=record.id, evidence_class="derived_estimate",
        method=METHOD, uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY.format(off=off(files))), attribution=ATTRIBUTION,
        citation=str(record.citation), publishable=not publication_blockers(record), first_year=first_year, last_year=None,
        legend=(LegendEntry(label="Road of modern times", colour=ROAD_COLOUR),), index=f"{record.id}/index.json",
    )
    write_vectors(root, product)
    build_catalogue(root)
    print(f"{count} roads from {first_year} on. Compared with hidden dates, {off(files)}")
    return [product]


STEPS = {"dates": dates, "roads": roads}
