"""Today's buildings of Trier, with the years they were built.

Outlines come from OpenStreetMap, and heights and roofs from the state's 3D model (importers/lod2_rlp.py), which also gives
the larger buildings that OpenStreetMap lacks. Neither has many years. The lists of cultural monuments give those of some 600
listed houses (content/trier/dated.yaml). Any other takes one by rule from its part of the city, by the share of the houses
there that is thought to be older than the war, and further out from the growth of the built-up ground that satellites saw
since 1975, or from its size and use. The rules are estimates and can be wrong by decades for a single house.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, SMALL, Outline, dice, number, started
from atlas.derivations.cologne.fabric import Reached
from atlas.importers import lod2_rlp
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres inside the old town and beyond it.
SMALLEST = (30, 90)
LEFT = {"garages", "garage", "construction", "wall", "ruins", "carport", "greenhouse"}
# The state's codes of buildings that are left out of those the map lacks: garages, and roofs without walls.
OUT = {"31001_2463", "51009_1610"}
# A building of the state's model that covers less than this share of an outline is a neighbour.
COVERED = 0.3
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
# A listed building's point lies in it or this close to it, in metres.
LISTED = 14.0
# Older years than this belong to a cellar or a front inside a new building, if that has a flat roof and more square metres
# than the first number, or more than the second under any roof.
KEPT, WITHIN = 1900, (900, 3000)
HIGH = 24
# A large building of these uses is a hall, unless its walls are this high in metres: then it has floors with windows.
FLOORED = {"yes", "office", "school", "university", "hospital", "retail", "commercial"}
STOREYS = 11


@dataclass
class Zone:
    """A part of the city with the share of its houses of today that are older than the war."""

    name: str
    survived: float
    since: tuple[int, int]
    area: object


@dataclass
class Measured:
    """What the state's model says of an outline: its walls, how far the roof rises over them, and whether that is flat."""

    walls: float
    rise: float
    flat: bool


def zones(geography: dict) -> list[Zone]:
    return [Zone(e["name"], e["survived"], tuple(e["since"]), prep(place.area(e["area"]))) for e in geography["zones"]]


def state(data_dir: Path) -> list[lod2_rlp.Measured]:
    """The buildings of the state's model on the city's plane."""
    rows = lod2_rlp.measured(data_dir)
    shapes = np.array([r.outline for r in rows], object)
    corners = shapely.get_coordinates(shapes)
    lon, lat = transform(lod2_rlp.CRS, "EPSG:4326", *corners.T)
    shapes = shapely.set_coordinates(shapes, np.column_stack(place.to_plane(np.array(lon), np.array(lat))))
    return [replace(r, outline=s) for r, s in zip(rows, shapes, strict=True) if max(map(abs, s.centroid.coords[0])) < place.HALF * 0.985]


def outlines(features: list[Feature], taken: set[str], ground: shapely.Geometry, inner: shapely.Geometry, model: list[lod2_rlp.Measured]) -> list[tuple[Outline, Measured | None]]:
    """Today's buildings but sheds, garages and the landmarks', each with its height in the state's model, and the model's larger
    buildings that the map lacks. None of those stands on the `ground` of a landmark."""
    near = prep(inner)
    rows = [o for o in today.outlines(features, taken) if o.tags["building"] not in SMALL and o.tags["building"] not in LEFT
            and o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1]]
    shapes = np.array([m.outline for m in model], object)
    tree = shapely.STRtree(shapes)
    found: list[Measured | None] = []
    for row in rows:
        close = tree.query(row.shape, predicate="intersects")
        shared = shapely.area(shapely.intersection(shapes[close], row.shape)) if len(close) else np.zeros(0)
        close, shared = close[shared > 4], shared[shared > 4]
        if shared.sum() < COVERED * row.shape.area:
            found.append(None)
            continue
        # The part that covers most of it says what its roof is like.
        largest = model[close[int(np.argmax(shared))]]
        found.append(Measured(float(np.clip(largest.eaves, 2.2, 90)), max(largest.top - largest.eaves, 0.0), largest.flat or largest.top - largest.eaves < 0.6))
    mapped = shapely.STRtree([place.plane(f.shape) for f in features if "building" in f.tags and f.shape.geom_type.endswith("Polygon")])
    closed = prep(ground)
    for i, m in enumerate(model):
        if m.use in OUT or m.outline.area < (60 if near.contains(m.outline.centroid) else 110) or closed.intersects(m.outline):
            continue
        middle = m.outline.representative_point()
        if len(mapped.query(m.outline, predicate="intersects")):
            continue
        shape = clean(m.outline, 0.45)
        if shape is not None and shape.geom_type == "Polygon":
            rows.append(Outline(f"lod2-{round(middle.x)}-{round(middle.y)}", {"building": "house" if m.use == "31001_1000" and m.outline.area < 260 else "yes"}, shape, m.outline.centroid))
            found.append(Measured(float(np.clip(m.eaves, 2.2, 90)), max(m.top - m.eaves, 0.0), m.flat or m.top - m.eaves < 0.6))
    return list(zip(rows, found, strict=True))


def listed(rows: list[Outline], dated: list[tuple], flat: list[bool]) -> dict[int, tuple[int, int]]:
    """The years of the listed buildings by the number of their row. The nearest outline takes them, unless it is a new
    building with an old part."""
    tree = shapely.STRtree([r.shape for r in rows])
    out = {}
    for lat, lon, first, last in dated:
        at = shapely.Point(place.spot((lat, lon)))
        i = int(tree.nearest(at))
        if rows[i].shape.distance(at) < LISTED and not (first < KEPT and rows[i].shape.area > WITHIN[0 if flat[i] else 1]):
            out.setdefault(i, (first, last))
    return out


def _postwar(height: float, rng: np.random.Generator) -> int:
    """A year after 1945 for a house of the inner city."""
    if height > HIGH:
        return int(rng.integers(1964, 1980))
    throw = rng.random()
    return int(rng.integers(1948, 1963)) if throw < 0.6 else int(rng.integers(1963, 1990)) if throw < 0.85 else int(rng.integers(1990, 2024))


def _by_size(height: float, area: float, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of this size, outside the zones."""
    if use not in HOUSES and area > 700:
        # Halls, shops and schools.
        return int(rng.triangular(1948, 1972, 2020))
    if use in HOUSES or height < 7:
        throw = rng.random()
        return int(rng.integers(1890, 1940)) if throw < 0.22 else int(rng.integers(1950, 1990)) if throw < 0.78 else int(rng.integers(1990, 2023))
    return int(rng.triangular(1905, 1965, 2018)) if height < 15 else int(rng.triangular(1960, 1972, 2015))


def buildings(found: list[tuple[Outline, Measured | None]], data_dir: Path, parts_of_city: list[Zone], reached: Reached, dated: list[tuple]) -> list[Building]:
    """Today's buildings with their years, heights and roofs."""
    rows = [row for row, _ in found]
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    known = listed(rows, dated, [m is not None and m.flat for _, m in found])
    # A house in Luxembourg, which the state's model does not cover, is about as high as its neighbours over there.
    out = []
    for i, ((row, measured), drawn) in enumerate(zip(found, seen.tolist(), strict=True)):
        own = dice(row.name)
        walls = _walls(row, measured, own)
        zone = next((z for z in parts_of_city if z.area.contains(row.middle)), None)
        year = started(row.tags, own)
        if i in known:
            first, last = known[i]
            year = first if last <= first else int(own.integers(first, last + 1))
        if year is None:
            year = _year(row, zone, drawn, walls, reached, own)
        kind, flat = looks(row, year, walls, own)
        building = Building(row.shape, kind, walls, year, place.NOW, seed=int(own.integers(1, 32000)))
        if measured is not None:
            flat = measured.flat
        if not flat and row.shape.area < 4000:
            building = roofed(building, 0.75)
            if measured is not None and building.rise:
                building.rise = float(np.clip(measured.rise, 1.0, 9.0))
        out.append(building)
    return out


def _walls(row: Outline, measured: Measured | None, rng: np.random.Generator) -> float:
    if measured is not None:
        return measured.walls
    levels = number(row.tags.get("building:levels"))
    if levels and levels < 40:
        return levels * 3.0 + 0.8
    return float(rng.uniform(4.5, 6.5) if row.shape.area < 400 else rng.uniform(6, 9))


def _year(row: Outline, zone: Zone | None, drawn: int, walls: float, reached: Reached, own: np.random.Generator) -> int:
    """The year of a house without one: by its zone, by the satellites or by its size, and no older than the city there."""
    if zone is not None and own.random() < zone.survived and 5 <= walls <= 19 and row.shape.area < 1500:
        year = int(own.integers(*zone.since))
    elif zone is not None:
        year = max(_postwar(walls, own), drawn if drawn > SEEN else 0)
    elif drawn > SEEN:
        year = drawn
    else:
        year = _by_size(walls, row.shape.area, row.tags["building"], own)
    since = reached.year(row.middle)
    return since + int(own.integers(0, 20)) if since is not None and since > year else year


def looks(row: Outline, year: int, walls: float, rng: np.random.Generator) -> tuple[str, bool]:
    """A kind, and whether its roof is flat where nobody measured it."""
    use, area = row.tags["building"], row.shape.area
    if use in CHURCHES:
        return "church", False
    if (use in HALLS or (use in FLOORED and area > 2500)) and not (use in FLOORED and walls >= STOREYS):
        return "hall", True
    if use in HOUSES or (area < 170 and walls < 7.5 and year >= 1880):
        return "villa" if year < 1945 or rng.random() < 0.4 else "semi", False
    if year < 1790:
        return "plastered", False
    if year < 1865:
        return "biedermeier", False
    if year < 1919:
        return "gruenderzeit", False
    if year < 1945:
        return "gemeindebau", False
    return ("panel" if walls > HIGH else "flats"), year > 1965 and rng.random() < 0.5
