"""Today's buildings and roads from OpenStreetMap. Each city's own module says when they were built."""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import clean
from atlas.importers.osm import Feature

# Not houses, or not above the ground.
LEAVE = {"no", "roof", "ruins", "construction", "collapsed", "proposed", "bridge", "tent", "carport", "grandstand"}
HALLS = {"industrial", "warehouse", "retail", "supermarket", "hangar", "train_station", "commercial", "sports_hall", "sports_centre", "arena",
         "greenhouse", "storage_tank", "silo", "barn", "stable", "farm_auxiliary", "transportation", "parking", "stadium"}
SMALL = {"garage", "garages", "shed", "hut", "kiosk", "service", "cabin", "container", "toilets", "greenhouse", "guardhouse"}
HOUSES = {"house", "detached", "villa", "bungalow", "semidetached_house", "terrace", "farm"}
CHURCHES = {"church", "chapel", "basilica", "cathedral", "monastery", "convent", "mosque", "temple", "baptistery"}
CENTURY = re.compile(r"^C(\d{1,2})$")


def dice(name: str) -> np.random.Generator:
    """The same throws for the same building in every run."""
    return np.random.default_rng(zlib.crc32(name.encode()))


def started(tags: dict[str, str], rng: np.random.Generator) -> int | None:
    """The year of `start_date`, where it says one or a century."""
    text = tags.get("start_date", "").strip("~ ")
    if match := CENTURY.match(text):
        century = int(match[1])
        return int(rng.integers(century * 100 - 99, century * 100 + 1))
    if match := re.match(r"^(1[0-9]{3}|20[0-2][0-9])\b", text):
        return int(match[1])
    return None


def number(text: str | None) -> float | None:
    match = re.match(r"^\s*(\d+(?:[.,]\d+)?)", text or "")
    return float(match[1].replace(",", ".")) if match else None


@dataclass(frozen=True)
class Outline:
    """A building of today. A feature with several areas gives several."""

    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    middle: shapely.Point


def outlines(features: list[Feature], taken: set[str]) -> list[Outline]:
    """Every building above the ground but those in `taken`, which are the landmarks'."""
    out = []
    for feature in features:
        use = feature.tags.get("building")
        if use is None or use in LEAVE or feature.id in taken or not feature.shape.geom_type.endswith("Polygon"):
            continue
        if feature.tags.get("location") == "underground" or (number(feature.tags.get("layer")) or 0) < 0 or feature.tags.get("layer", "").startswith("-"):
            continue
        for part, shape in enumerate(shapely.get_parts(place.plane(feature.shape))):
            middle = shape.centroid
            if shape.area < 14 or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
                continue
            outline = clean(shape, 0.45)
            if outline is not None and outline.area >= 14:
                out.append(Outline(f"{feature.id}.{part}", feature.tags, outline, middle))
    return out


# Width in metres and the class of `Way` on the map, per kind of road.
ROADS = {"motorway": (12, "asphalt"), "trunk": (13, "asphalt"), "primary": (13, "asphalt"), "secondary": (11, "asphalt"), "tertiary": (8.5, "asphalt")}


def ways(features: list[Feature], old_town, built: cKDTree, starts: np.ndarray, *, rail_from: int, old_from: int, motorways_from: int, water=None, tolerance: float = 0.8, earliest: int = 1880, whole: bool = False) -> list[dict]:
    """Today's larger roads and railways. A road takes its year from the houses along it, not before `earliest`, and those through the old town have one for all.

    Nothing of a road is drawn on `water`, where a bridge carries it. With `whole`, a road of one name has one year from end
    to end, so that it does not stop between two crossings, and short pieces of railway between two tunnels are left out.
    """
    if whole:
        features = _without_openings(features)
    named: dict[tuple[str, str], list[tuple[int, float]]] = {}
    found: list[tuple[tuple[str, str], int, float, str, BaseGeometry]] = []
    groups: dict[tuple, list] = {}
    for feature in features:
        kind = feature.tags.get("highway")
        rail = feature.tags.get("railway") == "rail" and "service" not in feature.tags
        if feature.shape.geom_type != "LineString" or feature.tags.get("tunnel") or (kind not in ROADS and not rail):
            continue
        shape = place.plane(feature.shape)
        shape = shape.intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF))
        if water is not None and shape.intersects(water):
            shape = shape.difference(water)
        for piece in shapely.get_parts(shape):
            if piece.geom_type != "LineString" or piece.length < 8:
                continue
            middle = piece.interpolate(0.5, normalized=True)
            if rail:
                year = rail_from
            else:
                _, near = built.query([middle.x, middle.y], k=25)
                year = int(np.clip(np.quantile(starts[near], 0.3) // 10 * 10, earliest, 2000))
                if kind == "motorway":
                    year = max(year, motorways_from)
            if old_town.contains(middle):
                year = old_from
            width, surface = (5.0, "rail") if rail else ROADS[kind]
            name = (feature.tags.get("name", ""), "rail" if rail else "road")
            found.append((name, year, width, surface, piece))
            named.setdefault(name, []).append((year, piece.length))
    # Half of a road's length has houses from before its year.
    years = {name: _middle(pieces) for name, pieces in named.items() if name[0]} if whole else {}
    for name, year, width, surface, piece in found:
        groups.setdefault((years.get(name, year), width, surface), []).append(piece)
    out = []
    for (year, width, surface), pieces in sorted(groups.items()):
        merged = shapely.line_merge(shapely.union_all(pieces))
        for piece in shapely.get_parts(merged):
            points = np.array(piece.simplify(tolerance).coords)
            out.append({"from": year, "to": place.NOW, "width": width, "surface": surface, "points": np.round(points, 1).tolist()})
    return out


def _middle(pieces: list[tuple[int, float]]) -> int:
    pieces = sorted(pieces)
    lengths = np.cumsum([length for _, length in pieces])
    return pieces[int(np.searchsorted(lengths, lengths[-1] / 2))][0]


# A railway in the open for less than this many metres is a gap between two tunnels.
OPENING = 250


def _without_openings(features: list[Feature]) -> list[Feature]:
    """The features without railways that come into the open only for a moment, which look like a road that nobody finished."""
    rails = [i for i, f in enumerate(features) if f.tags.get("railway") == "rail" and "service" not in f.tags and not f.tags.get("tunnel") and f.shape.geom_type == "LineString"]
    if not rails:
        return features
    lines = [place.plane(features[i].shape) for i in rails]
    joined = place.polygons(shapely.union_all([line.buffer(4, quad_segs=1) for line in lines]))
    small = [p for p in joined if max(np.ptp(np.array(p.exterior.coords), axis=0)) < OPENING]
    hit = shapely.STRtree(small).query(lines, predicate="intersects")[0] if small else []
    out = {rails[i] for i in hit}
    return [f for i, f in enumerate(features) if i not in out]
