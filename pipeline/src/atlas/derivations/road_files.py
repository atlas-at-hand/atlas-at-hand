"""The files of a network of roads for the map. `atlas.derivations.roman_roads` describes them."""

from __future__ import annotations

import json
import shutil
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from math import floor
from pathlib import Path

import numpy as np
import shapely

from atlas.chronology import Era, from_era
from atlas.importers import itinere
from atlas.importers.itinere import CERTAINTIES, Segment

# The size of a box in degrees.
BOX = 5
# The last year of a road that is still followed, which the map reads as such.
STILL = 9999
# How far a line may leave the source's, and the parts of a degree it is written in.
@dataclass(frozen=True)
class Level:
    tolerance: float
    parts: int


FAR, NEAR = Level(0.015, 1_000), Level(0.0007, 10_000)
# Ends shorter than this are about a pixel where the far file still shows, and they are 40% of it.
FAR_SHORTEST_KM = 1.0

@dataclass(frozen=True)
class Road:
    segment: Segment
    first: int
    last: int
    # The year in which a modern road took over its line, or 0. The old road shows on, since people still go that way.
    replaced: int = 0

    @property
    def look(self) -> int:
        return 2 * CERTAINTIES.index(self.segment.certainty) + itinere.ROADS.index(self.segment.type)


def astronomical(year: int | None) -> int | None:
    """A year as a source writes it, where -312 is 312 BCE."""
    return None if year is None else from_era(abs(year), Era.BCE if year < 0 else Era.CE)


def lengths(line: np.ndarray) -> np.ndarray:
    """Kilometres from the start of a line to each of its points."""
    steps = np.diff(np.radians(line), axis=0)
    across = np.cos(np.radians((line[1:, 1] + line[:-1, 1]) / 2))
    return np.append(0, np.cumsum(np.hypot(steps[:, 0] * across, steps[:, 1]) * 6371.0088))


def whole_lengths(lines: Sequence[np.ndarray]) -> np.ndarray:
    """The kilometres of each line, all at once."""
    size = np.array([len(line) for line in lines])
    far = lengths(np.concatenate(lines))
    last = np.cumsum(size) - 1
    # The steps from one line to the next count for neither.
    return far[last] - far[last - size + 1]


def packed(line: tuple[tuple[float, float], ...], level: Level) -> list[int]:
    simple = shapely.simplify(shapely.linestrings(line), level.tolerance, preserve_topology=False)
    return whole(shapely.get_coordinates(simple), level.parts)


def whole(line: np.ndarray, parts: int) -> list[int]:
    """A line in whole parts of a degree: its first point, and then the step to each next one."""
    points = np.rint(line * parts).astype(int)
    steps = np.diff(points, axis=0)
    # Points that round to the same place are one.
    steps = steps[steps.any(axis=1)]
    return [*points[0].tolist(), *steps.ravel().tolist()]


def write_roads(id: str, kept: list[Road], places: dict[int, np.ndarray], release_root: Path) -> tuple[int, int]:
    """The files of some roads in the folder `id` of a release. Gives the first and the last year that any of them shows."""
    folder = release_root / id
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
            "path": f"{id}/near/{name}.json",
        })
        far.append([[road.look, road.first, road.last, packed(road.segment.line, FAR)] for road in inside])
        write_json(folder / "near" / f"{name}.json", [
            [road.look, road.first, road.last, packed(road.segment.line, NEAR), road.segment.name, road.segment.itinerary,
             astronomical(road.segment.start), astronomical(road.segment.end), road.segment.bibliography, road.replaced] for road in inside])
    first_year, last_year = min(road.first for road in kept), max(road.last for road in kept)
    write_json(folder / "far.json", far)
    write_json(folder / "index.json", {
        "first_year": first_year, "last_year": last_year, "far": f"{id}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts}, "boxes": entries,
    })
    return first_year, last_year


def unpacked(line: list[int], level: Level) -> np.ndarray:
    """The points of a line that `packed` made."""
    return np.cumsum(np.array(line).reshape(-1, 2), axis=0) / level.parts


def cut_again(folder: Path, areas: list[shapely.Polygon], cut: Callable[[list, shapely.LineString], list[tuple[int, int, shapely.LineString]]]) -> int:
    """Changes the roads that a release has already, where they lie in one of `areas`, and leaves the files of all other boxes as they are.

    `cut` gets a line of the near file and its shape, and gives the parts to keep, each with its years. Gives how many boxes changed.
    """
    index, far = (json.loads((folder / name).read_text()) for name in ("index.json", "far.json"))
    changed = 0
    for place, entry in enumerate(index["boxes"]):
        if not any(area.intersects(shapely.box(*entry["box"])) for area in areas):
            continue
        path = folder.parent / entry["path"]
        rows = json.loads(path.read_text())
        lines = [(row, part) for row in rows for part in cut(row, shapely.LineString(unpacked(row[3], NEAR)))]
        near = [[row[0], first, last, packed(line.coords, NEAR), *row[4:]] for row, (first, last, line) in lines]
        near = [row for row in near if len(row[3]) > 2]
        if near == rows:
            continue
        km = whole_lengths([shapely.get_coordinates(line) for _, (_, _, line) in lines]) if lines else []
        write_json(path, near)
        small = [[row[0], first, last, packed(line.coords, FAR)] for (row, (first, last, line)), long in zip(lines, km) if long >= FAR_SHORTEST_KM]
        far[place] = [row for row in small if len(row[3]) > 2]
        changed += 1
    write_json(folder / "far.json", far)
    return changed


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
