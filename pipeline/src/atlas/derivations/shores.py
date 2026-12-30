"""Coasts, lagoons and river arms through time where the terrain of the reconstructions is wrong, from content/shores.

The map adds a coarse change to the ground of today, so everywhere it draws today's coast at the sea level of the date. In a
delta that fails: the river has built the ground since, people have drained lagoons to fields that lie below the sea, and hollows
that the sea never reached look flooded. Writes to <release>/shores/<id>/:

- index.json: the box, and the frames in order of time, each with its year and its image.
- <year>.webp: in red and green the distance in metres to the nearest shore, above 0 on land and below on water (atlas.grids.encode),
  and in blue from 0 to 255 how far it counts instead of the terrain. Between two frames the map takes the mean, so shores move.
- rivers/: the arms of the river as lines, in the files of atlas.derivations.trade_routes.

`today` reads today's water of each new or changed region from OpenStreetMap (3 minutes) and keeps it, and `shores` makes the files.
`replaced` tells the derivation of World at War which of Natural Earth's rivers and lakes these take the place of, and `cut_rivers`
ends its other rivers at the box of a region that asks for it. Of an inland sea, whose level is its own, the files are the only shore: the
terrain's own sea never shows in the box, and heights above and below the sea alike become land or water by the level of the year.

`python -m atlas.derivations.shores check` reads the content and lists what is wrong with it.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import cache, cached_property, lru_cache
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import rasterio.features
import rasterio.transform
import shapely
import yaml
from pydantic import Field, ValidationError, model_validator
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas import grids
from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import shore_maps
from atlas.derivations.road_files import FAR, NEAR, cut_again, whole, write_json
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.handwritten import NOW, Id, Point, Source, Strict, Text, Year, missing_articles
from atlas.importers import osm
from atlas.paths import REPO, SOURCES_DIR, data_dir
from atlas.sources import SourceRecord, publication_blockers

SOURCE_ID = "shores"
CONTENT = REPO / "content" / "shores"
FIRST_YEAR = -19999
KM = 111.195
# Cells per degree of the images, and how many times finer the shapes are drawn before they are averaged, so that a shore lies
# between cells and not on their edges. A region larger than the others can have wider cells.
PARTS, FINER = 250, 3
# Metres beyond which it no longer matters how far a shore is.
FAR_OFF = 30_000.0
# Metres to which distances are rounded, a twelfth of a cell, which makes the images less than half as large.
STEP = 32
# Degrees within which the changes fade out towards the edge of the box, and metres behind today's coast within which they
# fade out until the year when these shores begin, since the reconstruction's own sea shows until then.
RIM, BEHIND = 0.15, 10_000.0
# Metres of beach between a lagoon that is drawn by hand and the sea.
BEACH = 900.0
# Arms of a canal and harbour basins of today's coastline that are narrower than this, in degrees, are not sea on this map.
NARROW = 0.006
# Degrees by which today's water may be drawn more simply, some 50 metres. A delta can have a million points.
SIMPLER = 0.0005
# A frame is left out if its neighbours give the same water but for this part of the box.
SAME = 0.0002
RIVER_COLOUR = "#3f8fc4"
# Along a river, metres between two looks at whether it is still on land, and the shortest piece worth drawing.
LOOK, SHORTEST = 300.0, 4_000.0
# Metres within the edge of the known ground in which the changes fade out.
KNOWN = 5_000.0
# Degrees between two pieces of a river that a trade route still follows as one.
GAP = 0.03
# Years after which an arm is cut anew where the shore moves.
CUT = 250

# A side of a region's box. A line of the coast runs from west to east beside a northern or southern sea, and from south to north
# beside an eastern or western one.
Side = Literal["north", "south", "east", "west"]
OPPOSITE: dict[Side, Side] = {"north": "south", "south": "north", "east": "west", "west": "east"}
Box = tuple[float, float, float, float]

Ring = Annotated[list[Point], Field(min_length=3)]


class Coast(Strict):
    year: Year
    line: Annotated[list[Point], Field(min_length=2)] | None = None
    # A map with all water of the year, by its name in shore_maps.MAPS.
    map: Text | None = None
    # Land before a coast with a line.
    islands: list[Ring] = []
    # Ground in which all of today's water that is wide enough to see counts as sea, such as the inlets behind a coast with a line.
    creeks: list[Ring] = []
    today: bool = False
    # Longitudes, or latitudes beside an eastern or western sea, each with the kilometres that the coast lay out towards the sea from today's.
    moved: Annotated[list[tuple[float, float]], Field(min_length=2)] | None = None

    @model_validator(mode="after")
    def _one(self) -> Coast:
        if (self.line is not None) + self.today + (self.map is not None) != 1:
            raise ValueError("a coast has either a line, a map, or today: true")
        if self.map is not None and self.map not in shore_maps.MAPS:
            raise ValueError(f"there is no map {self.map}")
        if self.islands and self.line is None:
            raise ValueError("maps and today's coast have their own islands")
        if self.creeks and self.map is not None:
            raise ValueError("maps have their own creeks")
        if self.moved and not self.today:
            raise ValueError("only today's coast can be moved")
        if self.moved and [a for a, _ in self.moved] != sorted(a for a, _ in self.moved):
            raise ValueError("moved runs from west to east, or from south to north")
        return self


class Shape(Strict):
    year: Year
    area: Ring | Literal["none"]
    # Land within an outline that is drawn by hand.
    islands: list[Ring] = []
    today: bool = False

    @model_validator(mode="after")
    def _own(self) -> Shape:
        if self.islands and (self.today or self.area == "none"):
            raise ValueError("today's water has its own islands")
        return self


def _in_order(years: list[int]) -> None:
    if any(a >= b for a, b in zip(years, years[1:])):
        raise ValueError("years must follow each other in time")


class Water(Strict):
    name: Text
    # Ponds, which are a cell or two wide and would vanish between two frames.
    small: bool = False
    # A bay of the sea, without a beach before it.
    open: bool = False
    # Outlines traced from a map, which need no made-up bends.
    traced: bool = False
    shapes: Annotated[list[Shape], Field(min_length=1)]

    @model_validator(mode="after")
    def _order(self) -> Water:
        _in_order([shape.year for shape in self.shapes])
        return self


class Level(Strict):
    name: Text
    area: Ring
    # Metres by which the level may rise or fall between two years that are drawn. Without it only the years of `levels` are, and on
    # flat ground a shore that moves far between two of them would show as pale ground halfway.
    steps: Annotated[float, Field(gt=0)] | None = None
    levels: list[tuple[Year, float | Literal["none", "today"]]]

    @model_validator(mode="after")
    def _order(self) -> Level:
        _in_order([year for year, _ in self.levels])
        return self

    @property
    def drawn(self) -> list[tuple[int, float | str]]:
        """The levels, with those on the way between two heights that lie further apart than `steps`."""
        out = self.levels[:1]
        for (a, low), (b, high) in zip(self.levels, self.levels[1:]):
            if self.steps is not None and not isinstance(low, str) and not isinstance(high, str):
                parts = min(b - a, int(np.ceil(abs(high - low) / self.steps)))
                out += [(a + round((b - a) * i / parts), low + (high - low) * i / parts) for i in range(1, parts)]
            out.append((b, high))
        return out


class River(Strict):
    name: Text
    lines: list[Annotated[list[Point], Field(min_length=2)]] | None = None
    openstreetmap: list[Text] | None = None
    natural_earth: Text | None = None
    # Only the part of the course inside this, since the rest of it had other years.
    area: Ring | None = None
    periods: Annotated[list[tuple[Year, Year]], Field(min_length=1)]

    @model_validator(mode="after")
    def _one(self) -> River:
        if sum(way is not None for way in (self.lines, self.openstreetmap, self.natural_earth)) != 1:
            raise ValueError("a river has either lines, openstreetmap or natural_earth")
        _in_order([year for period in self.periods for year in period])
        return self


class Change(Strict):
    """A place whose water changed in one year between two coasts."""

    name: Text
    year: Year
    area: Ring
    # A lake that grew until people drained it, whose bed the next coast's map shows.
    drained: bool = False
    # The year by which that lake was at its largest, if long before the change.
    full: Year | None = None

    @model_validator(mode="after")
    def _lake(self) -> Change:
        if self.full is not None and not (self.drained and self.full < self.year):
            raise ValueError("only a drained lake was full in a year before the change")
        return self


class Dam(Strict):
    """Land across the water from a year on."""

    name: Text
    year: Year
    line: Annotated[list[Point], Field(min_length=2)]


class Kept(Strict):
    """Which of Natural Earth's rivers and lakes make way, where the others stay."""

    # By name. They end at the box, and `rivers` has their course inside it.
    rivers: list[Text] = []
    # Lakes that lie in this area, also those that World at War dates.
    lakes: Ring | None = None
    # Whether reeds stand around these lakes, whose green the satellite picture keeps. Else green there is shallow water.
    reeds: bool = False


class Region(Strict):
    id: Id
    name: Text
    box: Box
    # Cells of the images to a degree. All images of a screen lie in sheets of one size, so no region may have many more cells than the others.
    cells: Annotated[int, Field(ge=50, le=PARTS)] = PARTS
    # The sides that the open sea touches. The first says which way the coasts run. An inland sea has none, and no coasts.
    sea: list[Side] = ["north"]
    note: Text
    method: Text
    uncertainty: Text
    sources: Annotated[list[Source], Field(min_length=1)]
    attribution: Text
    # The extracts of OpenStreetMap that hold today's water, as ids of sources/. A region that is all drawn needs none.
    openstreetmap: list[Id]
    # Whether Natural Earth's rivers that go on outside the box end at its edge, since the file has them inside.
    cut_rivers: bool = False
    # Without it all of its rivers and lakes that have no date and lie wholly inside make way.
    natural_earth: Kept | None = None
    # Whether `today` in `waters` also finds rivers that OpenStreetMap draws as areas, for rivers some kilometres wide.
    wide_rivers: bool = False
    # The ground that the file knows. Outside it the terrain's own shore shows.
    known: Ring | None = None
    reconstruction_until: Year | None = None
    coasts: list[Coast] = []
    changes: list[Change] = []
    dams: list[Dam] = []
    waters: list[Water] = []
    levels: list[Level] = []
    rivers: list[River]

    @model_validator(mode="after")
    def _order(self) -> Region:
        if not self.sea:
            if self.coasts or self.reconstruction_until is not None or self.changes or self.dams:
                raise ValueError("an inland region has levels, waters and rivers, but no coasts")
        elif not self.coasts or self.reconstruction_until is None:
            raise ValueError("a region beside the sea needs coasts, and reconstruction_until")
        else:
            _in_order([FIRST_YEAR, self.reconstruction_until, *(coast.year for coast in self.coasts)])
        if not self.openstreetmap and self.reads_today:
            raise ValueError("today's water and rivers come from extracts under openstreetmap")
        if self.cut_rivers and self.natural_earth is not None:
            raise ValueError("natural_earth names the rivers that end at the box, and cut_rivers takes all")
        for change in self.changes:
            if not self.coasts[0].year < change.year <= self.coasts[-1].year:
                raise ValueError(f"{change.name} has no coast before or after it")
            if change.drained and self.after(change.year).map not in shore_maps.BEDS:
                raise ValueError(f"the coast after {change.name} shows no beds of drained lakes")
            if change.full is not None and change.full <= self.coasts[self.coasts.index(self.after(change.year)) - 1].year:
                raise ValueError(f"{change.name} was full before the coast it grew from")
        if any(dam.year <= self.coasts[0].year for dam in self.dams):
            raise ValueError("a dam comes after the first coast")
        return self

    def after(self, year: int) -> Coast:
        """The first coast of a year or later."""
        return next(coast for coast in self.coasts if coast.year >= year)

    @property
    def reads_today(self) -> bool:
        return any(coast.today for coast in self.coasts) or any(river.openstreetmap for river in self.rivers) or any(
            s.today for w in self.waters for s in w.shapes) or any(height == "today" for level in self.levels for _, height in level.levels)

    @property
    def sudden(self) -> set[int]:
        """The years on both sides of a change, and those in which a lake was at its largest."""
        return {year for made in (*self.changes, *self.dams) for year in (made.year - 1, made.year)} | {c.full for c in self.changes if c.full is not None}

    @property
    def behind(self) -> list[Side]:
        """The sides across from the sea."""
        return [OPPOSITE[side] for side in self.sea if OPPOSITE[side] not in self.sea]

    @property
    def years(self) -> list[int]:
        """Every year in which something changes its course."""
        return sorted({FIRST_YEAR, *self.fixed, *(c.year for c in self.coasts), *self.sudden,
                       *(s.year for w in self.waters for s in w.shapes), *(year for level in self.levels for year, _ in level.drawn)})

    @property
    def fixed(self) -> set[int]:
        """The years around the one in which these shores take over from the reconstruction."""
        return set() if self.reconstruction_until is None else {self.reconstruction_until - 1, self.reconstruction_until, self.coasts[0].year}


def read(path: Path) -> Region:
    return Region.model_validate(yaml.safe_load(path.read_text()))


def regions() -> list[Region]:
    return [read(path) for path in sorted(CONTENT.glob("*.yaml"))]


# --- the rivers, lakes and marshes of World at War's map


def replaced(water: dict, boxes: list[Box]) -> list[dict]:
    """The rivers and lakes without a date, and the deltas, that lie within a box, as World at War's build gives them. A river that goes on
    outside stays."""
    scale, start = np.array(water["scale"]), np.array(water["translate"])

    def inside(shape: dict, box: Box) -> bool:
        points = np.concatenate([np.cumsum(np.array(water["arcs"][a if a >= 0 else ~a], float), axis=0) * scale + start for a in _numbers(shape["arcs"])])
        return bool((points.min(axis=0) >= box[:2]).all() and (points.max(axis=0) <= box[2:]).all())

    def around(marsh: dict, box: Box) -> bool:
        points = np.concatenate([np.array(ring, float) for ring in marsh["rings"]])
        return bool((points.min(axis=0) >= box[:2]).all() and (points.max(axis=0) <= box[2:]).all())

    return [*(shape for kind in ("rivers", "lakes") for shape in water[kind] if "w" not in shape and any(inside(shape, box) for box in boxes)),
            *(marsh for marsh in water.get("marshes", ()) if marsh["kind"] == "delta" and any(around(marsh, box) for box in boxes))]


def named(water: dict, region: Region) -> list[dict]:
    """The rivers and lakes that make way for a region that names them under `natural_earth`, in the box of which the others stay."""
    kept = region.natural_earth
    scale, start = np.array(water["scale"]), np.array(water["translate"])
    out = cut_rivers(water, [region.box], kept.rivers)
    if kept.lakes is not None:
        area = shapely.Polygon(kept.lakes)
        out += [lake for lake in water["lakes"] if area.contains(shapely.MultiLineString(
            [np.cumsum(np.array(water["arcs"][a if a >= 0 else ~a], float), axis=0) * scale + start for a in _numbers(lake["arcs"])]))]
    return out


def cut_rivers(water: dict, boxes: list[Box], names: list[str] | None = None) -> list[dict]:
    """The rivers without a date that cross the edge of a box, which now show only outside it, and all that lie within one, or only those
    with one of the names. Adds the parts outside to `water` as rivers of their own, marked `cut`, and returns the whole ones, whose lines the
    trade routes follow."""
    scale, start = np.array(water["scale"]), np.array(water["translate"])
    inside, whole_ones = shapely.union_all([shapely.box(*box) for box in boxes]), []
    for river in list(water["rivers"]) if boxes else ():
        if names is not None and _name(river) not in names:
            continue
        lines = [shapely.linestrings(np.cumsum(np.array(water["arcs"][a if a >= 0 else ~a], float), axis=0) * scale + start) for a in _numbers(river["arcs"])]
        crossed = [line.intersects(inside) for line in lines]
        if not any(crossed) or "w" in river and not all(line.within(inside) for line in lines):
            continue
        kept = [[a] for a, over in zip(_numbers(river["arcs"]), crossed) if not over]
        for line, over in zip(lines, crossed):
            for part in shapely.get_parts(line.difference(inside)) if over else ():
                points = np.rint((shapely.get_coordinates(part) - start) / scale).astype(int)
                points = points[np.any(np.diff(points, axis=0, prepend=points[:1] - 1), axis=1)]
                if len(points) > 1:
                    kept.append([len(water["arcs"])])
                    water["arcs"].append(np.diff(points, axis=0, prepend=0).tolist())
        if kept:
            water["rivers"].append({**river, "arcs": kept, "cut": True})
        whole_ones.append(river)
    return whole_ones


def _name(shape: dict) -> str:
    """Natural Earth writes some names with two spaces, which `Text` turns into one."""
    return " ".join(str(shape.get("n", "")).split())


def _numbers(arcs: list | int) -> list[int]:
    return [arcs] if isinstance(arcs, int) else [number for part in arcs for number in _numbers(part)]


def natural_earth(path: Path, name: str) -> list[np.ndarray]:
    """The course of one of its rivers."""
    raw = json.loads(path.read_text())
    scale, start = np.array(raw["scale"]), np.array(raw["translate"])
    out = [np.cumsum(np.array(raw["arcs"][a if a >= 0 else ~a], float), axis=0) * scale + start
           for river in raw["rivers"] if _name(river) == name and not river.get("cut") for a in _numbers(river["arcs"])]
    if not out:
        raise ValueError(f"World at War has no river named {name}")
    return out


# --- today's water


def _today_file(region: Region, data: Path) -> Path:
    return data / "derived" / SOURCE_ID / f"{region.id}.json"


def _wanted(region: Region) -> dict:
    """What today's water of a region is read from. The kept file holds it too, so that a change shows."""
    return {"files": [lock.sha256 for source in region.openstreetmap for lock in load_lock(SOURCES_DIR, source).files], "box": list(region.box),
            "rivers": sorted({name for river in region.rivers for name in river.openstreetmap or ()}),
            # Left out where it says nothing, so that the kept files of other regions stay good.
            **({"wide_rivers": True} if region.wide_rivers else {})}


def _read_today(region: Region, data: Path) -> str:
    wanted = _wanted(region)
    coast, lakes, rivers = [], [], {name: [] for name in wanted["rivers"]}
    seen = set()
    for sha256 in wanted["files"]:
        for feature in osm.read(raw_path(data, sha256), region.box, ("natural", "waterway")):
            kind, line = feature.shape.geom_type, feature.tags
            # What crosses the border between two extracts is in both.
            if (feature.id, kind) in seen:
                continue
            seen.add((feature.id, kind))
            if line.get("natural") == "coastline" and kind == "LineString":
                coast.append(feature.shape)
            elif line.get("natural") == "water" and kind != "LineString" and feature.shape.area > 2e-5 and (region.wide_rivers or line.get("water") not in ("river", "canal")):
                lakes.append(shapely.simplify(feature.shape, SIMPLER, preserve_topology=False))
            elif line.get("waterway") == "river" and kind == "LineString":
                for key in {line.get("name"), line.get("name:en")} & rivers.keys():
                    rivers[key].append(feature.shape)
    if missing := [name for name, lines in rivers.items() if not lines]:
        raise ValueError(f"OpenStreetMap has no river named {', '.join(missing)} in the box of {region.id}")
    path = _today_file(region, data)
    path.parent.mkdir(parents=True, exist_ok=True)
    made = path.with_suffix(f".{os.getpid()}.part")
    made.write_text(json.dumps({"from": wanted, "sea": shapely.to_wkt(sea(coast, region.box)), "lakes": shapely.to_wkt(shapely.union_all(shapely.make_valid(lakes))),
                                "rivers": {name: shapely.to_wkt(shapely.line_merge(shapely.multilinestrings(lines))) for name, lines in rivers.items()}}))
    made.replace(path)
    return f"{region.id}: {len(coast)} coastlines, {len(lakes)} lakes, {', '.join(f'{len(v)} of {k}' for k, v in rivers.items())}"


def today(record: SourceRecord, _lock, data: Path, release: str) -> list[VectorSet]:
    """Keep today's sea, lakes and river arms of each region whose file is missing or was made from something else."""
    old = [region for region in regions() if region.openstreetmap and not (path := _today_file(region, data)).exists() or json.loads(path.read_text()).get("from") != _wanted(region)]
    with ProcessPoolExecutor(min(len(old), os.cpu_count() or 1) or 1) as pool:
        for line in pool.map(_read_today, old, [data] * len(old)):
            print(line)
    return []


def sea(coast: list[shapely.LineString], box: Box, narrow: float = NARROW, simpler: float = SIMPLER) -> BaseGeometry:
    """The water beside the coastline, which OpenStreetMap draws with the land on its left, without channels that are too narrow to see."""
    window = shapely.box(*box)
    if not coast:
        return shapely.Polygon()
    coast = shapely.simplify(coast, simpler).tolist() if simpler else coast
    edges = shapely.node(shapely.union_all([window.exterior, *(line.intersection(window) for line in coast)]))
    areas = shapely.get_parts(shapely.polygonize([edges])).tolist()
    corners = [np.array(line.coords) for line in coast]
    middles = np.concatenate([(line[1:] + line[:-1]) / 2 for line in corners])
    ahead = np.concatenate([np.diff(line, axis=0) for line in corners])
    long = np.hypot(*ahead.T)
    right = np.column_stack([ahead[:, 1], -ahead[:, 0]]) / np.maximum(long, 1e-12)[:, None]
    votes = np.zeros(len(areas))
    for side in (1, -1):
        # Asked by area, which GEOS prepares. Asked by point it would go through all corners each time, too slow for a delta with thousands of islands.
        area, spot = shapely.STRtree(shapely.points(middles + right * side * 1e-6)).query(areas, predicate="contains")
        np.add.at(votes, area, long[spot] * side)
    whole_sea = shapely.union_all([area for area, vote in zip(areas, votes) if vote > 0])
    return whole_sea.buffer(-narrow / 2).buffer(narrow / 2).intersection(window)


@cache
def arm(name: str) -> list[tuple[float, float]]:
    """The whole course of a river with a name of its own, for the trade routes that follow it."""
    for region in regions():
        for river in region.rivers:
            if river.name != name:
                continue
            if river.lines is not None:
                return [tuple(point) for point in rounded(np.array(river.lines[0], float), closed=False, times=3).tolist()]
            drawn = json.loads(_today_file(region, data_dir()).read_text())["rivers"]
            lines = [shapely.get_coordinates(part) for key in river.openstreetmap or () for part in shapely.get_parts(shapely.from_wkt(drawn[key]))]
            return [tuple(point) for point in joined(within(lines, river.area) if river.area else lines).tolist()]
    raise ValueError(f"content/shores has no river named {name}")


def joined(lines: list[np.ndarray]) -> np.ndarray:
    """The longest of some lines with those that go on from its ends, across the gaps where OpenStreetMap has another name or none."""
    rest = sorted(lines, key=lambda line: shapely.length(shapely.linestrings(line)))
    way = rest.pop()
    while rest:
        # Each other line from either of its ends, after the end of the way or, turned round, before its start.
        gap, i, turned, ahead = min((float(np.hypot(*(end - start))), i, turned, ahead) for i, line in enumerate(rest) for turned in (False, True)
                                    for ahead, end, start in ((True, way[-1], line[-1 if turned else 0]), (False, way[0], line[-1 if turned else 0])))
        if gap > GAP:
            break
        line = rest.pop(i)
        line = line[::-1] if turned else line
        way = np.concatenate([way, line]) if ahead else np.concatenate([line[::-1], way])
    return way


# --- shapes as distances


def rounded(points: np.ndarray, closed: bool, times: int = 4) -> np.ndarray:
    """A line with its corners cut, again and again, until it is smooth (Chaikin)."""
    for _ in range(times):
        a, b = (points, np.roll(points, -1, axis=0)) if closed else (points[:-1], points[1:])
        cut = np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 2)
        points = cut if closed else np.concatenate([points[:1], cut, points[-1:]])
    return points


# Bends of a lagoon's shore, which no old map shows: wave length and size in degrees, direction and start.
BENDS = ((0.17, 0.013, 0.4, 0.0), (0.11, 0.010, 1.9, 2.1), (0.06, 0.006, 3.3, 4.0), (0.035, 0.004, 5.2, 1.0))


def bent(points: np.ndarray) -> np.ndarray:
    """Points moved by up to 3 km, neighbours alike and the same in every year, so that a drawn shore looks like one and does not waver."""
    out = points.copy()
    for wave, size, way, start in BENDS:
        for axis in (0, 1):
            angle = way + axis * 1.7
            out[:, axis] += size * np.sin((points @ [np.cos(angle), np.sin(angle)]) * 2 * np.pi / wave + start + axis)
    return out


class Grid:
    """The cells of a region's images, from its north-western corner."""

    def __init__(self, box: Box, parts: int = PARTS) -> None:
        self.box, self.parts = box, parts
        west, south, east, north = box
        self.shape = (round((north - south) * parts), round((east - west) * parts))
        self.step = (KM * 1000 / parts, KM * 1000 / parts * float(np.cos(np.radians((south + north) / 2))))
        rows, columns = self.shape
        self.lon = west + (np.arange(columns) + 0.5) / parts
        self.lat = north - (np.arange(rows) + 0.5) / parts

    @property
    def metres(self) -> tuple[float, float]:
        """Metres in a degree of longitude and of latitude."""
        return self.step[1] * self.parts, self.step[0] * self.parts

    def cells_of(self, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The row and the column in which each point lies, which may be outside."""
        west, _, _, north = self.box
        return np.floor((north - points[:, 1]) * self.parts).astype(int), np.floor((points[:, 0] - west) * self.parts).astype(int)

    @property
    def fine_shape(self) -> tuple[int, int]:
        """The rows and columns of finer cells."""
        return self.shape[0] * FINER, self.shape[1] * FINER

    @property
    def fine_step(self) -> tuple[float, float]:
        """The height and width of a finer cell in metres."""
        return self.step[0] / FINER, self.step[1] / FINER

    def mask(self, shape: BaseGeometry | list[BaseGeometry]) -> np.ndarray:
        """The finer cells in a shape, or in any of a list."""
        rows, columns = self.fine_shape
        drawn = [part for part in (shape if isinstance(shape, list) else [shape]) if not part.is_empty]
        if not drawn:
            return np.zeros((rows, columns), bool)
        return rasterio.features.rasterize(drawn, (rows, columns), transform=rasterio.transform.from_bounds(*self.box, columns, rows)).astype(bool)

    def distance(self, shape: BaseGeometry | np.ndarray) -> np.ndarray:
        """Metres to the edge of a shape for each cell, above 0 inside it, up to FAR_OFF. `shape` may be a mask of the finer cells."""
        mask = shape if isinstance(shape, np.ndarray) else self.mask(shape)
        out = np.full(self.shape, -FAR_OFF, np.float32)
        if not mask.any():
            return out
        # Nothing is worth measuring far from the shape.
        margin = int(FAR_OFF / min(self.step)) + 2
        here = tuple(slice(max(0, np.flatnonzero(line)[0] // FINER - margin), np.flatnonzero(line)[-1] // FINER + margin) for line in (mask.any(axis=1), mask.any(axis=0)))
        near = mask[here[0].start * FINER : here[0].stop * FINER, here[1].start * FINER : here[1].stop * FINER]
        step = [size / FINER for size in self.step]
        far = ndimage.distance_transform_edt(near, step).astype(np.float32) - ndimage.distance_transform_edt(~near, step).astype(np.float32)
        out[here] = np.clip(grids.mean_blocks(far, FINER), -FAR_OFF, FAR_OFF)
        return out


@cache
def _ground() -> np.ndarray:
    return np.load(data_dir() / "derived" / "gebco-2026" / "surface.30arcsec.npy", mmap_mode="r")


@lru_cache(maxsize=2)
def _heights(box: Box, cells: int) -> np.ndarray:
    """Today's heights at the finer cells of a grid. A sea of many levels asks for them a hundred times."""
    west, _, _, north = box
    grid, parts = Grid(box, cells), _ground().shape[1] / 360
    lon = west + (np.arange(grid.shape[1] * FINER) + 0.5) / (cells * FINER)
    lat = north - (np.arange(grid.shape[0] * FINER) + 0.5) / (cells * FINER)
    rows, columns = np.meshgrid((90 - lat) * parts - 0.5, (lon + 180) * parts - 0.5, indexing="ij")
    top, left = int(rows.min()) - 2, int(columns.min()) - 2
    window = np.array(_ground()[top : int(rows.max()) + 4, left : int(columns.max()) + 4], np.float32)
    if cells < parts:
        # The heights are whole metres, which on a plain are steps kilometres wide. Averaged over a cell they become a slope again.
        window = ndimage.gaussian_filter(window, parts / cells * 0.75)
    return ndimage.map_coordinates(window, [rows - top, columns - left], order=1)


def below(level: float, area: BaseGeometry, grid: Grid) -> np.ndarray:
    """The finer cells of the hollow in `area` that lie below a level, as a mask."""
    heights = _heights(tuple(grid.box), grid.parts)
    inside = rasterio.features.rasterize([area], heights.shape, transform=rasterio.transform.from_bounds(*grid.box, heights.shape[1], heights.shape[0])).astype(bool)
    pools, count = ndimage.label((heights < level) & inside)
    if count == 0:
        return np.zeros(heights.shape, bool)
    # One lake, and not every puddle beside it.
    return pools == 1 + np.argmax(ndimage.sum_labels(np.ones(heights.shape), pools, np.arange(1, count + 1)))


Key = tuple[int, "np.ndarray | None", bool]


def at(keys: list[Key], year: int) -> tuple[np.ndarray | None, float]:
    """The distances of a water in a year, and the part of its beach that counts. Without a shape in one of the years, it grows from
    its middle or shrinks to it."""
    def drawn(key: Key) -> tuple[np.ndarray | None, float]:
        return key[1], 0.0 if key[2] else 1.0

    if year <= keys[0][0]:
        return drawn(keys[0])
    for before, after in zip(keys, keys[1:]):
        if year >= after[0]:
            continue
        part = (year - before[0]) / (after[0] - before[0])
        a, b = before[1], after[1]
        if a is None and b is None:
            return None, 1.0
        if a is None:
            a = b - b.max() - 100
        if b is None:
            b = a - a.max() - 100
        # A lake that is there in only one of the years has the beach of that one.
        beach = [drawn(key)[1] for key in (before, after)]
        beach = [beach[1] if before[1] is None else beach[0], beach[0] if after[1] is None else beach[1]]
        return a * (1 - part) + b * part, beach[0] * (1 - part) + beach[1] * part
    return drawn(keys[-1])


def _island(ring: Ring) -> BaseGeometry:
    return shapely.make_valid(shapely.Polygon(rounded(np.array(ring, float), closed=True)))


def edge(box: Box, side: Side) -> BaseGeometry:
    """A strip along one side of a box."""
    west, south, east, north = box
    return shapely.box(east - 0.01 if side == "east" else west, north - 0.01 if side == "north" else south,
                       west + 0.01 if side == "west" else east, south + 0.01 if side == "south" else north)


class Shores:
    """The water of a region in any year."""

    def __init__(self, region: Region, data: Path) -> None:
        self.region, self.grid = region, Grid(region.box, region.cells)
        raw = json.loads(_today_file(region, data).read_text()) if region.openstreetmap else {"sea": "POLYGON EMPTY", "lakes": "POLYGON EMPTY", "rivers": {}}
        # Rounded in the file, some of its outlines cross themselves.
        self.sea, self.lakes = (shapely.make_valid(shapely.from_wkt(raw[key])) for key in ("sea", "lakes"))
        self.all_water = shapely.union_all([self.sea, self.lakes])
        self.arms = {name: shapely.from_wkt(line) for name, line in raw["rivers"].items()}
        # The parts that reach the side of the sea are the ones that the coasts are about. Those that reach only the far side stay.
        parts = shapely.get_parts(self.sea).tolist()
        open_side, others = (shapely.union_all([edge(region.box, side) for side in sides]) for sides in (region.sea, region.behind))
        self.open = shapely.union_all([part for part in parts if part.intersects(open_side)])
        self.rest = shapely.union_all([part for part in parts if not part.intersects(open_side) and part.intersects(others)])
        # Lakes on a canal lie within its coastline.
        self.ponds = shapely.union_all([self.lakes, *(part for part in parts if not part.intersects(open_side) and not part.intersects(others))])
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            coasts = list(pool.map(self._coast, region.coasts))
            if region.sudden:
                keys = shore_maps.moments(region, [(c.year, self._mask(found)) for c, found in zip(region.coasts, coasts)],
                                          {c.year: shore_maps.BEDS[c.map](self.grid, self.all_water) for c in region.coasts if c.map in shore_maps.BEDS}, self.grid)
            else:
                keys = [(c.year, found) for c, found in zip(region.coasts, coasts)]
            coasts = pool.map(self.grid.distance, [found for _, found in keys])
            waters = [[pool.submit(self._shape, shape, water.traced) for shape in water.shapes] for water in region.waters]
            levels = [[pool.submit(self._level, level, height) for _, height in level.drawn] for level in region.levels]
            rest = pool.submit(self.grid.distance, self.rest)
            behind = pool.submit(self.grid.distance, self.open)
            # An inland sea has no coast, and only the lakes below are water.
            self.coasts: list[Key] = [(year, found, True) for (year, _), found in zip(keys, coasts)] or [(FIRST_YEAR, self.grid.distance(self.open), True)]
            self.waters: list[list[Key]] = [
                *([(s.year, f.result(), s.today or w.open) for s, f in zip(w.shapes, found)] for w, found in zip(region.waters, waters)),
                *([(year, f.result(), True) for (year, _), f in zip(level.drawn, found)] for level, found in zip(region.levels, levels))]
            self.rest_far, self.behind = rest.result(), behind.result()
        self.rest_keys: list[Key] = [(self.coasts[0][0], self.rest_far, True)]

    def from_model(self, early: dict[tuple[int, int], np.ndarray]) -> None:
        """Begin with the sea that the reconstruction has in the last year before these shores, so that the one goes over into the other."""
        if not early:
            return
        water = early[max(early)] <= 0
        parts, _ = ndimage.label(water)
        rows = {"north": parts[0], "south": parts[-1], "west": parts[:, 0], "east": parts[:, -1]}
        # A strait with sea on two sides across from each other has none behind it.
        open_sea, rest = (np.isin(parts, np.setdiff1d([number for side in sides for number in rows[side]], 0)) for sides in (self.region.sea, self.region.behind))
        until, first = self.region.reconstruction_until, self.region.coasts[0].year
        self.coasts.insert(0, (until, self.grid.distance(np.kron(open_sea, np.ones((FINER, FINER), bool))), True))
        self.rest_keys = [(until, self.grid.distance(np.kron(rest & ~open_sea, np.ones((FINER, FINER), bool))), True), (first, self.rest_far, True)]

    def _mask(self, shape: BaseGeometry | np.ndarray) -> np.ndarray:
        return shape if isinstance(shape, np.ndarray) else self.grid.mask(shape)

    def _coast(self, coast: Coast) -> BaseGeometry | np.ndarray:
        """The sea, or a mask of all water where a map gives it."""
        if coast.map is not None:
            return shore_maps.MAPS[coast.map](self.grid, self.all_water)
        west, south, east, north = self.region.box
        side = self.region.sea[0]
        # The axis along the coast, and which way on the other one the sea lies.
        along, out = (0, 1) if side in ("north", "south") else (1, 0), 1 if side in ("north", "east") else -1
        far = {"north": north, "south": south, "east": east, "west": west}[side]
        if coast.line is not None:
            line = rounded(np.array(coast.line, float), closed=False)
            first, last = ((west, east) if along[0] == 0 else (south, north))
            around = [(first - 1, line[0][along[1]]), *line[:, along], (last + 1, line[-1][along[1]]), (last + 1, far + out), (first - 1, far + out)]
            open_sea = shapely.make_valid(shapely.Polygon(np.array(around, float)[:, along]))
            return self._creeks(coast, open_sea.difference(shapely.union_all([_island(ring) for ring in coast.islands])))
        if not coast.moved:
            return self._creeks(coast, self.open)
        places, km = np.array(coast.moved, float).T
        # Kilometres in a degree towards the sea.
        degree = KM if along[1] == 1 else KM * np.cos(np.radians((south + north) / 2))

        def move(points: np.ndarray) -> np.ndarray:
            part = np.interp(points[:, along[0]], places, np.arange(len(places)))
            low = np.minimum(part.astype(int), len(places) - 2)
            ease = (1 - np.cos((part - low) * np.pi)) / 2
            by = np.zeros_like(points)
            # The far side of the sea, at the edge of the box, stays.
            by[:, along[1]] = np.where((far - points[:, along[1]]) * out > 0.3, out * (km[low] * (1 - ease) + km[low + 1] * ease) / degree, 0)
            return points + by

        return self._creeks(coast, shapely.make_valid(shapely.transform(shapely.segmentize(self.open, 0.01), move)))

    def _creeks(self, coast: Coast, water: BaseGeometry) -> BaseGeometry:
        """The sea of a coast with today's water in the ground of its creeks."""
        if not coast.creeks:
            return water
        ground = shapely.union_all([shapely.Polygon(ring) for ring in coast.creeks])
        return shapely.union_all([water, self.wide_water.intersection(ground)])

    @cached_property
    def wide_water(self) -> BaseGeometry:
        """Today's water without channels that are too narrow to see."""
        return self.all_water.buffer(-NARROW / 2).buffer(NARROW / 2)

    def _shape(self, shape: Shape, traced: bool) -> np.ndarray | None:
        if shape.area == "none":
            return None
        if shape.today:
            return self.grid.distance(self.ponds.intersection(shapely.Polygon(shape.area)))
        outline = shapely.segmentize(shapely.Polygon(rounded(np.array(shape.area, float), closed=True)), 0.005)
        outline = shapely.make_valid(outline if traced else shapely.transform(outline, bent))
        return self.grid.distance(outline.difference(shapely.union_all([_island(ring) for ring in shape.islands])))

    def _level(self, level: Level, height: float | str) -> np.ndarray | None:
        if height == "none":
            return None
        area = shapely.Polygon(level.area)
        return self.grid.distance(self.ponds.intersection(area) if height == "today" else below(height, area, self.grid))

    def land(self, year: int) -> np.ndarray:
        """Metres to the nearest shore, below 0 on water."""
        until = self.region.reconstruction_until
        water = np.maximum(self.behind, self.rest_far) if until is not None and year < until else np.maximum(at(self.coasts, year)[0], at(self.rest_keys, year)[0])
        for keys in self.waters:
            here, beach = at(keys, year)
            if here is not None:
                # Behind the beach, as deep as there is room for.
                water = np.maximum(water, here if beach == 0 else np.minimum(here, -water - BEACH * beach))
        return -water

    def counts(self, year: int) -> np.ndarray:
        """How far these shores count in a year, from 0 to 1."""
        grid, (west, south, east, north) = self.grid, self.region.box
        lon, lat = np.meshgrid(grid.lon, grid.lat)
        rim = np.clip(np.minimum(np.minimum(lon - west, east - lon), np.minimum(lat - south, north - lat)) / RIM, 0, 1)
        if self.region.known is not None:
            rim = rim * np.clip(grid.distance(shapely.Polygon(self.region.known)) / KNOWN, 0, 1)
        if self.region.reconstruction_until is None or year >= self.region.reconstruction_until:
            return rim
        return rim * np.clip(-np.maximum(self.behind, self.rest_far) / BEHIND, 0, 1)


def needed(frames: dict[int, np.ndarray], keep: set[int]) -> list[int]:
    """The years whose frames the map needs, since those around them do not give the same water. The ones to `keep` stay."""
    every = sorted(frames)
    years = list(every)

    def given(year: int, before: int, after: int) -> bool:
        part = (year - before) / (after - before)
        mean = frames[before] * (1 - part) + frames[after] * part
        return ((mean > 0) != (frames[year] > 0)).mean() < SAME

    for year in every[1:-1]:
        i = years.index(year)
        before, after = years[i - 1], years[i + 1]
        # The years left out before this one lean on the same two.
        if year not in keep and all(given(other, before, after) for other in every if before < other < after):
            years.remove(year)
    return years


def pieces(line: np.ndarray, land: np.ndarray, grid: Grid, crossed: float = 0) -> list[np.ndarray]:
    """The parts of a line that lie on land, and those outside the box. Water up to `crossed` metres wide between two of them does not part them."""
    far = np.append(0, np.cumsum(np.hypot(*(np.diff(line, axis=0) * [KM * 1000 * np.cos(np.radians(line[:-1, 1].mean())), KM * 1000]).T)))
    looks = np.unique(np.concatenate([far, np.arange(0, far[-1], LOOK)]))
    points = np.column_stack([np.interp(looks, far, line[:, 0]), np.interp(looks, far, line[:, 1])])
    row, column = grid.cells_of(points)
    outside = (row < 0) | (row >= grid.shape[0]) | (column < 0) | (column >= grid.shape[1])
    dry = outside | (land[row.clip(0, grid.shape[0] - 1), column.clip(0, grid.shape[1] - 1)] > 0)
    runs = np.split(np.arange(len(looks)), np.flatnonzero(np.diff(dry)) + 1)
    if crossed:
        for run in runs[1:-1]:
            dry[run] |= looks[run[-1]] - looks[run[0]] <= crossed
        if dry.all():
            return [points]
        runs = np.split(np.arange(len(looks)), np.flatnonzero(np.diff(dry)) + 1)
    return [points[run] for run in runs if dry[run[0]] and looks[run[-1]] - looks[run[0]] >= SHORTEST]


def model_lands(root: Path, grid: Grid, until: int | None) -> dict[tuple[int, int], np.ndarray]:
    """The land of the first reconstruction in the release for each of its dates, above 0 on land, from FIRST_YEAR to the year before `until`,
    and none for an inland region, where it never shows."""
    if until is None:
        return {}
    product = next(p for p in json.loads((root / "catalogue.json").read_text())["products"] if p["id"].endswith(".terrain"))
    found = sorted((s["year"], s["values"]) for s in product["snapshots"])
    lat, lon = np.meshgrid(grid.lat, grid.lon, indexing="ij")
    parts = _ground().shape[1] / 360
    ground = _ground()[((90 - lat) * parts).astype(int), ((lon + 180) * parts).astype(int)].astype(np.float32)
    out = {}
    for i, (year, path) in enumerate(found):
        # The map shows the nearest date.
        first = FIRST_YEAR if i == 0 else max(FIRST_YEAR, (found[i - 1][0] + year) // 2 + 1)
        last = min(until - 1, (year + found[i + 1][0]) // 2 if i + 1 < len(found) else NOW)
        if first > last:
            continue
        with rasterio.open(root / path) as change:
            rows, columns = rasterio.transform.rowcol(change.transform, lon.ravel(), lat.ravel())
            window = change.read(1)
            out[first, last + 1] = ground + window[np.array(rows), np.array(columns)].reshape(lon.shape)
    return out


def rivers(shores: Shores, years: list[int], borders: Path, early: dict[tuple[int, int], np.ndarray]) -> list[list]:
    """The arms, each cut where the water of its time begins, as rows for the files. `early` has the land while the reconstruction's sea shows."""
    region, out = shores.region, []
    lands = {**early, **later_lands(shores, years)}
    for river in region.rivers:
        if river.lines is not None:
            lines = [rounded(np.array(line, float), closed=False, times=3) for line in river.lines]
        elif river.openstreetmap is not None:
            lines = [shapely.get_coordinates(part) for name in river.openstreetmap for part in shapely.get_parts(shores.arms[name])]
        else:
            lines = natural_earth(borders, river.natural_earth)
        if river.area is not None:
            lines = within(lines, river.area)
        for first, last in river.periods:
            out += [[river.name, *row] for row in on_land(lines, first, last, lands, shores.grid)]
    return out


def within(lines: list[np.ndarray], area: Ring) -> list[np.ndarray]:
    """The parts of lines inside an area, joined where they meet."""
    # One by one, since a cut of all at once would part them wherever two meet, and leave pieces too short to show.
    cut = shapely.get_parts(shapely.intersection([shapely.linestrings(line) for line in lines], shapely.Polygon(area)))
    whole = shapely.line_merge(shapely.multilinestrings(cut[shapely.length(cut) > 0]))
    return [shapely.get_coordinates(part) for part in shapely.get_parts(whole)]


Lands = dict[tuple[int, int], np.ndarray]


def later_lands(shores: Shores, years: list[int]) -> Lands:
    """The land from the end of the reconstruction's sea on, for times of CUT years at most between the `years`."""
    until = shores.region.reconstruction_until
    after = [year for year in years if until is None or year >= until]
    later = [year for a, b in zip(after, [*after[1:], after[-1] + 1]) for year in range(a, b, CUT)]
    return {(a, b): shores.land((a + b) // 2) for a, b in zip(later, [*later[1:], NOW])}


def on_land(lines: list[np.ndarray], first: int, last: int, lands: Lands, grid: Grid, crossed: float = 0) -> list[list]:
    """Lines that show from `first` to `last`, as the parts that lie on land in each time: its first year, its last one and the parts."""
    rows: list[list] = []
    for (a, b), land in lands.items():
        begin, end = max(a, first), min(b - 1, last) if b != NOW else last
        if end < begin:
            continue
        cut = [part for line in lines for part in pieces(line, land, grid, crossed)]
        if rows and len(rows[-1][2]) == len(cut) and all(np.array_equal(x, y) for x, y in zip(rows[-1][2], cut)):
            rows[-1][1] = end
        else:
            rows.append([begin, end, cut])
    return rows


# Water this narrow, in metres, does not stop a way on land: people wade it, or take a ferry.
FERRY = 2_000
# A road so many metres out from the drawn shore may still lie on land, since the shores are no more exact than that.
FORD = 400


class DryGround:
    """The ground that was dry in each time, in the regions with shores of their own, for the ways on land that the atlas estimates."""

    def __init__(self, data: Path) -> None:
        self.regions = [(shapely.box(*region.box), shores.grid, later_lands(shores, region.years)) for region in regions() for shores in [Shores(region, data)]]

    @cached_property
    def always_dry(self) -> list[np.ndarray]:
        """For each region the ground above 0 that no time had under water."""
        return [np.minimum.reduce(list(lands.values())) for _, _, lands in self.regions]

    def cut(self, line: shapely.LineString, first: int, last: int) -> list[tuple[int, int, shapely.LineString]]:
        """A way as the parts of it that people could walk, each with its first and its last year."""
        for i, (box, grid, lands) in enumerate(self.regions):
            if box.intersects(line):
                whole_line = shapely.get_coordinates(line)
                # Most ways lie far from any water, and a sea of many levels has a hundred times to look at.
                if first >= min(lands)[0] and len(found := pieces(whole_line, self.always_dry[i], grid, FERRY)) == 1 and np.array_equal(found[0][[0, -1]], whole_line[[0, -1]]):
                    return [(first, last, line)]
                rows = on_land([whole_line], first, last, lands, grid, FERRY)
                # A way that was dry all along keeps its own points.
                return [(a, b, line if len(parts) == 1 and np.array_equal(parts[0][[0, -1]], whole_line[[0, -1]]) else shapely.LineString(part))
                        for a, b, parts in rows for part in parts]
        return [(first, last, line)]

    def since(self, lines: list[np.ndarray]) -> np.ndarray:
        """For each line the year from which most of its points have been on dry ground until today. It is FIRST_YEAR away from these
        shores, and where most of the line crosses water today, as a long bridge does."""
        out = np.full(len(lines), FIRST_YEAR)
        middles = np.array([line[len(line) // 2] for line in lines])
        for _, grid, lands in self.regions:
            west, south, east, north = grid.box
            here = np.flatnonzero((middles[:, 0] > west) & (middles[:, 0] < east) & (middles[:, 1] > south) & (middles[:, 1] < north))
            if len(here) == 0:
                continue
            points = np.concatenate([lines[i] for i in here])
            sizes = np.array([len(lines[i]) for i in here])
            starts = np.cumsum(sizes) - sizes
            row, column = (at.clip(0, size - 1) for at, size in zip(grid.cells_of(points), grid.shape))
            still = np.ones(len(here), bool)
            for (begin, _), land in sorted(lands.items(), key=lambda item: item[0], reverse=True):
                still &= np.add.reduceat(land[row, column] > -FORD, starts, dtype=int) * 2 > sizes
                out[here[still]] = begin
        return out


def write_rivers(rows: list[list], folder: Path, path: str) -> None:
    def lines(level) -> list[list]:
        found = []
        for name, first, last, cut in rows:
            for part in cut:
                line = whole(shapely.get_coordinates(shapely.simplify(shapely.linestrings(part), level.tolerance / 2)), level.parts)
                if len(line) > 2:
                    found.append([0, first, last, line, *([name] if level is NEAR else [])])
        return found

    points = np.concatenate([part for *_, cut in rows for part in cut])
    write_json(folder / "far.json", [lines(FAR)])
    write_json(folder / "near.json", lines(NEAR))
    write_json(folder / "index.json", {
        "first_year": min(row[1] for row in rows), "last_year": max(row[2] for row in rows), "far": f"{path}/far.json",
        "parts": {"far": FAR.parts, "near": NEAR.parts},
        "boxes": [{"box": [*(np.floor(points.min(axis=0) * 100) / 100).tolist(), *(np.ceil(points.max(axis=0) * 100) / 100).tolist()], "path": f"{path}/near.json"}]})


def write(record: SourceRecord, _lock: SourceLock | None, data: Path, release: str) -> list[VectorSet]:
    root, products = data / "web" / release, []
    borders = root / "world-at-war" / "regions.json"
    if not borders.exists():
        raise FileNotFoundError("derive world-at-war first: it has the rivers of today")
    for region in regions():
        shores = Shores(region, data)
        early = model_lands(root, shores.grid, region.reconstruction_until)
        shores.from_model(early)
        frames = {year: shores.land(year) for year in region.years}
        years = needed(frames, {FIRST_YEAR} | region.fixed | region.sudden)
        folder, path = root / SOURCE_ID / region.id, f"{SOURCE_ID}/{region.id}"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for year in years:
            (folder / f"{year}.webp").write_bytes(grids.encode(np.rint(frames[year] / STEP) * STEP, np.rint(shores.counts(year) * 255).astype(np.uint8)))
        write_rivers(rivers(shores, years, borders, early), folder / "rivers", f"{path}/rivers")
        write_json(folder / "index.json", {
            "name": region.name, "box": region.box, "cells": region.cells, "inland": not region.sea, "note": region.note, "sources": [source.title for source in region.sources],
            "frames": [{"year": year, "path": f"{path}/{year}.webp"} for year in years], "rivers": f"{path}/rivers/index.json"})
        product = VectorSet(
            id=f"{SOURCE_ID}-{region.id}", layer="inland_water", title=region.name, source_id=record.id, evidence_class="derived_estimate",
            method=region.method, uncertainty=Uncertainty(state="qualitative", text=region.uncertainty), attribution=region.attribution,
            citation=str(record.citation), publishable=not publication_blockers(record), first_year=FIRST_YEAR, last_year=None,
            legend=(LegendEntry(label="Arm of the river", colour=RIVER_COLOUR),), index=f"{path}/index.json")
        write_vectors(root, product)
        products.append(product)
        size = sum(file.stat().st_size for file in folder.rglob("*") if file.is_file())
        print(f"{region.id}: {len(years)} frames of {len(frames)}, {size / 1e6:.1f} MB")
    build_catalogue(root)
    return products


def roads_again(_record: SourceRecord, _lock: SourceLock | None, data: Path, release: str) -> list[VectorSet]:
    """Keep the roads that the release has already off the water of their time: the dashed old ways end at it, and a modern road
    whose year is an estimate waits until its ground is drained.

    `atlas derive grip4-2018` does the same when it makes them, but needs 4 GB of sources. Ways that were cut for a sea that a
    region no longer has come back only with that.
    """
    from atlas.derivations.modern_roads import KNOWN, OLD_ID  # which reads this module too

    dry, root = DryGround(data), data / "web" / release
    areas = [area for area, _, _ in dry.regions]

    def later(row: list, line: shapely.LineString) -> list[tuple[int, int, shapely.LineString]]:
        first = row[1] if row[4] == KNOWN else max(row[1], int(dry.since([shapely.get_coordinates(line)])[0]))
        return [(first, row[2], line)] if first <= row[2] else []

    for name, cut in ((OLD_ID, lambda row, line: dry.cut(line, row[1], row[2])), ("grip4-2018", later)):
        if (root / name / "index.json").exists():
            print(f"{name}: {cut_again(root / name, areas, cut)} boxes changed")
    return []


STEPS = {"today": today, "shores": write, "roads": roads_again}


def main(arguments: list[str]) -> int:
    faults, found = [], []
    for path in sorted(CONTENT.glob("*.yaml")):
        try:
            found.append(read(path))
        except ValidationError as error:
            faults += [f"{path.name}: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
    if "--links" in arguments:
        faults += [f"{title}: no such article" for title in missing_articles(source for region in found for source in region.sources)]
    print("\n".join(faults) or f"{len(found)} region{'s' * (len(found) != 1)}, no faults")
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
