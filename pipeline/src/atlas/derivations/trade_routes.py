"""Trade routes and long roads from content/routes, as files for the map.

Writes to <release>/trade-routes/:

- routes.json: what the panel says of each route: its id, name, goods, note and sources, its first and last
  year, the times when a part of it was in use, and a box around it.
- land/ and sea/, each with index.json, far.json and near.json in the format of atlas.derivations.roman_roads, with one box
  for the whole world. A near line is [look, first year, last year, line, route, leg, way]: the number of its route in
  routes.json, the name of its leg or null, and its way. A leg has a line for each time that it was in use.

The files give the stops, and `atlas.way` finds a likely way between them.

`python -m atlas.derivations.trade_routes check [file] [--links]` reads the files and lists what is wrong with them.
"""

from __future__ import annotations

import hashlib
import json
import multiprocessing
import shutil
import sys
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import shapely
import yaml
from pydantic import Field, ValidationError, model_validator

from atlas import way
from atlas.catalogue import LegendEntry, Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import common, shores
from atlas.derivations.road_files import FAR, NEAR, Level, whole, write_json
from atlas.handwritten import Id, Point, Source, Strict, Text, Year, missing_articles
from atlas.importers.itinere import CERTAINTIES
from atlas.paths import REPO, data_dir
from atlas.sources import SourceRecord, publication_blockers

SOURCE_ID = "trade-routes"
CONTENT = REPO / "content" / "routes"
LAND_COLOUR, SEA_COLOUR = "#ffc94d", "#8fe3ff"

METHOD = (
    "Written by hand for this atlas from encyclopedia articles and the works they cite, which each route names. The stops are "
    "known places. The way between two of them is estimated: the easiest one over today's terrain, around high and steep ground "
    "on land, along the river, or around the coast at sea. Dashes show ways that are only thought to have been there. A route "
    "shows for as long as it was in use, as far as its sources say, and else as the atlas estimates."
)
UNCERTAINTY = "Between its stops a line may lie tens of kilometres from the way people took, and at sea hundreds. Most years are rounded, and many are estimates."
ATTRIBUTION = "Trade routes by Atlas at hand (CC BY-SA 4.0)"


class Place(Strict):
    name: Text
    at: Point


class Leg(Strict):
    name: Text | None = None
    way: Literal["road", "track", "railway", "river", "canal", "sea"]
    periods: Annotated[list[tuple[Year, Year]], Field(min_length=1)]
    certainty: Literal["certain", "conjectured", "hypothetical"]
    stops: list[Id | Point] = []
    # In place of stops: a river of content/shores, whose course changes with time.
    arm: Text | None = None
    # A way over water that is land today, where no way by sea can be found: the line runs straight from stop to stop.
    straight: bool = False

    @model_validator(mode="after")
    def _in_order(self) -> "Leg":
        dates = [year for period in self.periods for year in period]
        if any(a > b for a, b in zip(dates, dates[1:])):
            raise ValueError("periods must follow each other in time")
        if self.arm is not None and (self.stops or self.way != "river"):
            raise ValueError("an arm is a river, and has no stops")
        if self.straight and self.way != "sea":
            raise ValueError("only a way by sea can be straight")
        if self.arm is None and len(self.stops) < 2:
            raise ValueError("a leg has at least 2 stops, or an arm")
        return self


class Route(Strict):
    id: Id
    name: Text
    goods: list[Text] = []
    note: Annotated[Text, Field(max_length=1400)]
    sources: list[Source]
    legs: Annotated[list[Leg], Field(min_length=1)]


class File(Strict):
    places: dict[Id, Place]
    routes: list[Route]


Entry = tuple[Route, dict[str, Place]]


def read(path: Path) -> tuple[list[Entry], list[str]]:
    """The routes of a file with its places, and what is wrong with the others."""
    raw = yaml.safe_load(path.read_text()) or {}
    routes, faults = [], []

    def told(name: str, error: ValidationError) -> list[str]:
        return [f"{path.name}: {name}: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]

    if extra := raw.keys() - {"places", "routes"}:
        faults.append(f"{path.name}: unknown {', '.join(sorted(extra))}")
    places = {}
    for name, value in (raw.get("places") or {}).items():
        try:
            places[name] = Place.model_validate(value)
        except ValidationError as error:
            faults += told(name, error)
    for value in raw.get("routes") or []:
        name = value.get("id", "a route without id") if isinstance(value, dict) else "a route"
        try:
            route = Route.model_validate(value)
        except ValidationError as error:
            faults += told(name, error)
            continue
        if unknown := {stop for leg in route.legs for stop in leg.stops if isinstance(stop, str)} - places.keys():
            faults.append(f"{path.name}: {name}: no place {', '.join(sorted(unknown))}")
        else:
            routes.append((route, places))
    used = {stop for route, _ in routes for leg in route.legs for stop in leg.stops if isinstance(stop, str)}
    if not faults and (idle := places.keys() - used):
        faults.append(f"{path.name}: no route uses {', '.join(sorted(idle))}")
    return routes, faults


def everything(paths: list[Path] | None = None) -> tuple[list[Entry], list[str]]:
    routes, faults = [], []
    for path in paths or sorted(CONTENT.glob("*.yaml")):
        found, wrong = read(path)
        routes += found
        faults += wrong
    seen: set[str] = set()
    for route, _ in routes:
        if route.id in seen:
            faults.append(f"{route.id}: used twice")
        seen.add(route.id)
    return routes, faults


def stops(leg: Leg, places: dict[str, Place]) -> list[Point]:
    return [places[stop].at if isinstance(stop, str) else stop for stop in leg.stops]


@cache
def rivers() -> shapely.STRtree:
    """The rivers of the map, from any release."""
    for path in sorted((data_dir() / "web").glob("*/world-at-war/regions.json"), reverse=True):
        lines = river_lines(json.loads(path.read_text()))
        if lines:
            return shapely.STRtree(lines)
    raise FileNotFoundError("no release has the rivers that the routes follow: run `uv run atlas derive world-at-war` first")


@cache
def _ground() -> str:
    """Which terrain the ways were found on."""
    return hashlib.sha256(way.heights().tobytes()).hexdigest()[:12]


@cache
def _riverbeds() -> str:
    """Which rivers they followed."""
    return hashlib.sha256(b"".join(shapely.to_wkb(line) for line in rivers().geometries)).hexdigest()[:12]


def river_lines(regions: dict) -> list[shapely.LineString]:
    scale, start = np.array(regions["scale"]), np.array(regions["translate"])
    arcs = [np.cumsum(np.array(a, float), axis=0) * scale + start for a in regions["arcs"]]
    out = []
    for river in regions["rivers"]:
        if river.get("cut"):
            continue  # The part of another river outside a region of content/shores.
        for part in river["arcs"]:
            points = np.concatenate([arcs[a] if a >= 0 else arcs[~a][::-1] for a in part])
            if len(points) > 1:
                out.append(shapely.linestrings(points))
    return out


KINDS: dict[str, way.Kind] = {"road": "land", "track": "land", "railway": "land", "river": "river", "sea": "sea"}
CODE = hashlib.sha256(Path(way.__file__).read_bytes()).hexdigest()[:12]


def course(leg: Leg, places: dict[str, Place]) -> way.Line:
    """The whole way of a leg, kept between runs."""
    if leg.arm is not None:
        return shores.arm(leg.arm)
    points = stops(leg, places)
    if leg.way == "canal" or leg.straight:
        # The rivers of the map have no canals, so one runs from stop to stop. So does a way over a sea that is gone.
        return way.smooth(points, 0.0)
    key = hashlib.sha256(json.dumps([CODE, _ground(), _riverbeds() if leg.way == "river" else None, leg.way, points, [isinstance(stop, str) for stop in leg.stops]]).encode()).hexdigest()[:20]
    kept = data_dir() / "derived" / SOURCE_ID / f"{key}.json"
    if kept.exists():
        return [(x, y) for x, y in json.loads(kept.read_text())]
    line: way.Line = [points[0]]
    for stop in points[1:]:
        line += way.between(line[-1], stop, KINDS[leg.way], rivers() if leg.way == "river" else None)[1:]
    if leg.way == "sea":
        line = way.rounded(line, [places[stop].at for stop in leg.stops if isinstance(stop, str)])
    # Rounded here too, so that a first run gives the same files as a later one.
    line = [(round(x, 4), round(y, 4)) for x, y in line]
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps(line))
    return line


def _course(item: tuple[Leg, dict[str, Place]]) -> way.Line:
    return course(*item)


def _line(points: way.Line, level: Level) -> list[int]:
    """The line as whole numbers, in pieces of a degree at most, so that a long one follows the globe."""
    simple = shapely.simplify(shapely.linestrings(points), level.tolerance)
    return whole(shapely.get_coordinates(shapely.segmentize(simple, 1)), level.parts)


def bounds(lines: list[way.Line]) -> tuple[float, float, float, float]:
    """West, south, east and north of a route. Lines over the Pacific may be counted from either side, so all take the
    turn of the globe that brings them nearest to the first."""
    boxes = [shapely.bounds(shapely.linestrings(line)) for line in lines]
    middle = (boxes[0][0] + boxes[0][2]) / 2
    moved = [box - np.array([1, 0, 1, 0]) * 360 * round(((box[0] + box[2]) / 2 - middle) / 360) for box in boxes]
    return (*np.min(moved, axis=0)[:2], *np.max(moved, axis=0)[2:])


def merged(periods: Iterable[tuple[int, int]]) -> list[list[int]]:
    """The times when at least one of some periods runs, in order."""
    out: list[list[int]] = []
    for first, last in sorted(periods):
        if out and first <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], last)
        else:
            out.append([first, last])
    return out


def routes(record: SourceRecord, _files, data: Path, release: str) -> list[VectorSet]:
    entries, faults = everything()
    if faults:
        raise ValueError("content/routes has faults:\n" + "\n".join(faults))
    root = data / "web" / release
    folder = root / SOURCE_ID
    shutil.rmtree(folder, ignore_errors=True)
    legs = [(number, leg, places) for number, (route, places) in enumerate(entries) for leg in route.legs]
    # Before the workers start, so that they share them.
    way.water(), rivers(), _ground(), _riverbeds()
    with ProcessPoolExecutor(min(3, common.worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
        lines = list(pool.map(_course, [(leg, places) for _, leg, places in legs], chunksize=1))
    told = []
    for number, (route, _) in enumerate(entries):
        mine = [(leg, line) for (n, leg, _), line in zip(legs, lines) if n == number]
        box = bounds([line for _, line in mine])
        told.append({
            "id": route.id, "name": route.name, "goods": route.goods, "note": route.note, "sources": [s.title for s in route.sources],
            "years": [min(p[0] for leg, _ in mine for p in leg.periods), max(p[1] for leg, _ in mine for p in leg.periods)],
            "periods": merged([p for leg, _ in mine for p in leg.periods]),
            "box": [round(float(v), 2) for v in box],
        })
    write_json(folder / "routes.json", told)
    products = []
    for name, label, colour, ways in (("land", "Route over land or along a river", LAND_COLOUR, ("road", "track", "railway", "river", "canal")), ("sea", "Sea route", SEA_COLOUR, ("sea",))):
        rows = [(2 * CERTAINTIES.index(leg.certainty.capitalize()) + (0 if leg.way in ("road", "railway", "sea") else 1), first, last, line, number, leg.name, leg.way)
                for (number, leg, _), line in zip(legs, lines) if leg.way in ways for first, last in leg.periods]
        if not rows:
            continue
        rows.sort(key=lambda row: -row[0])
        write_json(folder / name / "far.json", [[[look, a, b, _line(line, FAR), number] for look, a, b, line, number, *_ in rows]])
        write_json(folder / name / "near.json", [[look, a, b, _line(line, NEAR), *rest] for look, a, b, line, *rest in rows])
        first_year, last_year = min(row[1] for row in rows), max(row[2] for row in rows)
        write_json(folder / name / "index.json", {
            "first_year": first_year, "last_year": last_year, "far": f"{SOURCE_ID}/{name}/far.json", "parts": {"far": FAR.parts, "near": NEAR.parts},
            "boxes": [{"box": [-180, -90, 180, 90], "path": f"{SOURCE_ID}/{name}/near.json"}], "routes": f"{SOURCE_ID}/routes.json",
        })
        product = VectorSet(
            id=f"{SOURCE_ID}-{name}", layer="routes", title="Trade routes" if name == "land" else "Sea routes", source_id=record.id,
            evidence_class="derived_estimate", method=METHOD, uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY),
            attribution=ATTRIBUTION, citation=str(record.citation), publishable=not publication_blockers(record),
            first_year=first_year, last_year=last_year if last_year < 2000 else None,
            legend=(LegendEntry(label=label, colour=colour),), index=f"{SOURCE_ID}/{name}/index.json",
        )
        write_vectors(root, product)
        products.append(product)
    build_catalogue(root)
    print(f"{len(entries)} routes with {len(legs)} legs")
    return products


STEPS = {"routes": routes}


def misplaced(route: Route, places: dict[str, Place]) -> list[str]:
    """Stops on the wrong side of the coast, by more than a port does."""
    wet, out = way.water(), []
    for leg in route.legs:
        if leg.straight:
            continue
        for stop, (lon, lat) in zip(leg.stops, stops(leg, places)):
            r, c, reach = int((90 - lat) * way.PARTS), int((lon + 180) * way.PARTS), 12
            near = wet[max(0, r - reach):r + reach + 1, max(0, c - reach):c + reach + 1]
            if leg.way == "sea" and not near.any():
                out.append(f"{route.id}: {stop} is a stop at sea, but no sea lies within 40 km")
            if leg.way != "sea" and near.all():
                out.append(f"{route.id}: {stop} is a stop on land, but lies more than 40 km out at sea")
    return out


def roundabout(route: Route, places: dict[str, Place]) -> list[str]:
    """Legs whose way is far longer than their stops ask for, as where the map lacks a river."""
    out = []
    for leg in route.legs:
        if leg.arm is not None:
            continue
        asked, found = _length(stops(leg, places)), _length(course(leg, places))
        if found > 2.2 * asked and found - asked > 150:
            out.append(f"{route.id}: the way of {leg.name or 'a leg'} by {leg.way} is {found:.0f} km for {asked:.0f} km between its stops. Look at it")
    return out


def _length(line: way.Line) -> float:
    lon, lat = np.radians(np.array(line)).T
    away = np.sin(np.diff(lat) / 2) ** 2 + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(np.diff(lon) / 2) ** 2
    return float(2 * 6371 * np.arcsin(np.sqrt(np.minimum(1, away))).sum())


def main(arguments: list[str]) -> int:
    if arguments[:1] != ["check"]:
        print(__doc__)
        return 2
    names = [a for a in arguments[1:] if not a.startswith("--")]
    entries, faults = everything([CONTENT / Path(name).name for name in names] or None)
    faults += [line for route, places in entries for line in misplaced(route, places) + roundabout(route, places)]
    if "--links" in arguments:
        faults += [f"Wikipedia has no article {title!r}" for title in missing_articles(s for r, _ in entries for s in r.sources)]
    print("\n".join([*faults, f"{len(entries)} routes with {sum(len(r.legs) for r, _ in entries)} legs, {len(faults)} faults"]))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
