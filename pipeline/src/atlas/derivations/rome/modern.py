"""Today's buildings with the years they were built, and the houses that stood on the same lots before.

Outlines come from OpenStreetMap. For most buildings no year is known, so they take one from Istat's census: how many
homes of each census section were built in each period. The old centre takes its years from the hand-drawn outlines of
the city instead, and its houses before about 1450 are lower ones on today's lots, which is an assumption.
"""

from __future__ import annotations

import re
import zlib

import numpy as np
import shapely
from rasterio.warp import transform
from scipy.spatial import cKDTree

from atlas.derivations.rome import place
from atlas.derivations.rome.buildings import Building, clean, roofed
from atlas.derivations.rome.fabric import Growth, outlines
from atlas.importers import istat_2011
from atlas.importers.istat_2011 import PERIODS, Section
from atlas.importers.osm_rome import Feature

# Not houses, or not above the ground.
LEAVE = {"no", "roof", "ruins", "construction", "collapsed", "proposed", "bridge", "tent", "carport", "grandstand"}
HALLS = {"industrial", "warehouse", "retail", "supermarket", "hangar", "train_station", "commercial", "sports_hall", "sports_centre", "arena",
         "greenhouse", "storage_tank", "silo", "barn", "stable", "farm_auxiliary", "transportation", "parking", "stadium"}
SMALL = {"garage", "garages", "shed", "hut", "kiosk", "service", "cabin", "container", "toilets", "greenhouse", "guardhouse"}
HOUSES = {"house", "detached", "villa", "bungalow", "semidetached_house", "terrace", "farm"}
CHURCHES = {"church", "chapel", "basilica", "cathedral", "monastery", "convent", "mosque", "temple", "baptistery"}
# The census counts everything before 1919 in one period. Outside the old centre that is mostly the capital's first growth.
FIRST_PERIOD = 1873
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


class Census:
    """Draws years so that the buildings of a section share out over the periods as its homes do."""

    def __init__(self, sections: list[Section]):
        self.sections = [s for s in sections if sum(s.built)]
        corners = np.array([[p.x, p.y] for p in (s.shape.representative_point() for s in self.sections)])
        self.tree, self.areas = cKDTree(corners), shapely.STRtree([s.shape for s in self.sections])

    def find(self, east: np.ndarray, north: np.ndarray) -> np.ndarray:
        """The section each place lies in, or else the nearest one with homes."""
        out = self.tree.query(np.column_stack([east, north]))[1]
        inside, section = self.areas.query(shapely.points(east, north), predicate="within")
        out[inside] = section
        return out

    def years(self, sections: np.ndarray, ids: list[str]) -> np.ndarray:
        periods = [(start or FIRST_PERIOD, end) for start, end in PERIODS.values()]
        out = np.zeros(len(ids), int)
        order = np.argsort(sections, kind="stable")
        for group in np.split(order, np.flatnonzero(np.diff(sections[order])) + 1):
            counts = np.array(self.sections[sections[group[0]]].built, float)
            edges = np.cumsum(counts) / counts.sum()
            rng = dice(f"section {self.sections[sections[group[0]]].id}")
            # Evenly spread throws keep to the shares better than independent ones.
            throws = (rng.permutation(len(group)) + rng.random(len(group))) / len(group)
            for i, throw in zip(group, throws, strict=True):
                start, end = periods[min(int(np.searchsorted(edges, throw, side="right")), len(periods) - 1)]
                out[i] = rng.integers(start, end + 1)
        return out


def looks(tags: dict[str, str], area: float, year: int, old: bool, away: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height for a building. Tagged heights and floors win over what is usual for its age and size."""
    use = tags["building"]
    levels = number(tags.get("building:levels"))
    if use in CHURCHES:
        kind, height = "church", min(9 + area**0.5 * 0.35, 24)
    elif use in SMALL or area < 45:
        kind, height = "house" if old else "hall", 3.2
    elif use in HALLS or (area > 3500 and not old and year > 1945):
        kind, height = "hall", rng.uniform(6, 11)
    elif old:
        kind, height = "palazzo", (rng.uniform(17, 23) if area > 700 else rng.uniform(13, 20))
    elif use in HOUSES or area < 190:
        kind, height = "villa", rng.uniform(5.5, 9.5)
    elif year <= 1930 and away < 5000:
        kind, height = "umbertine", rng.uniform(18, 24)
    else:
        top = 25 if away < 7000 and 1946 <= year <= 1975 else 20 if away < 9000 else 15
        kind, height = "flats", rng.uniform(top * 0.55, top) if area > 260 else rng.uniform(9, 15)
    if levels and levels < 60:
        height = levels * (4.2 if old else 3.5 if kind == "umbertine" else 3.2) + 0.8
        if kind == "villa" and levels > 3:
            kind = "flats"
    tagged = number(tags.get("height"))
    if tagged and 2 < tagged < 220 and not number(tags.get("min_height")):
        height = tagged
    if height > 45 and year > 1960:
        kind = "glass"
    return kind, height


def buildings(features: list[Feature], sections: list[Section], geography: dict, taken: set[str], seed: int = 1950) -> list[Building]:
    """Everything that stands today and what stood on the lots of the old centre before. `taken` are the landmarks' outlines."""
    rows = []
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
                rows.append((f"{feature.id}.{part}", feature.tags, outline, middle))
    lon, lat = place.to_globe([r[3].x for r in rows], [r[3].y for r in rows])
    census = Census(sections)
    east, north = transform("EPSG:4326", istat_2011.CRS, lon, lat)
    years = census.years(census.find(np.array(east), np.array(north)), [r[0] for r in rows])
    rng = np.random.default_rng(seed)
    later = Growth(geography["later"], rng, before=100)
    old_town = shapely.prepared.prep(outlines(geography["later"])[-1][1])
    dated = [(e, shapely.prepared.prep(place.line(e["along"]).buffer(e["beside"]))) for e in geography["dated"]]
    out: list[Building] = []
    for (name, tags, shape, middle), drawn in zip(rows, years.tolist(), strict=True):
        own = dice(name)
        known = started(tags, own) or next((e["year"] for e, area in dated if area.contains(middle) and shape.area > 250), None)
        old = old_town.contains(middle)
        reached = later.year(middle) if old else None
        year = known or drawn
        if old and reached is not None and known is None:
            # One in eight houses of the old town is from after 1870, when streets were cut through it.
            if own.random() < 0.12:
                year = int(own.integers(1872, 1940))
            elif reached < 1450:
                year = int(own.integers(1450, 1760))
            else:
                year = reached
        kind, height = looks(tags, shape.area, year, old or year < 1871, float(np.hypot(middle.x, middle.y)), own)
        sloped = kind in ("palazzo", "umbertine", "church", "house") or (kind == "villa" and own.random() < 0.75) or (kind == "flats" and year > 1985 and own.random() < 0.5)
        building = Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(building, 0.45 if kind == "church" else 0.34) if sloped else building)
        if reached is None or reached >= year - 15 or shape.area < 45:
            continue
        # What stood on the lot before.
        low = shapely.Polygon(shape.exterior) if shape.area < 500 else shape
        if reached < 1450:
            before = Building(low, "medieval", own.uniform(5, 10.5), reached, year, seed=int(own.integers(1, 32000)))
            out.append(roofed(before, 0.4))
            if own.random() < 0.05:
                side = own.uniform(5.5, 8)
                box = shapely.geometry.polygon.orient(place.rectangle(middle.x, middle.y, side, side, own.uniform(0, 90)))
                out.append(Building(box, "tower", own.uniform(20, 38), int(own.integers(1050, 1260)), int(own.integers(1300, 1600)), seed=int(own.integers(1, 32000))))
        else:
            before = Building(low, "palazzo", min(height, own.uniform(8, 14)), reached, year, seed=int(own.integers(1, 32000)))
            out.append(roofed(before, 0.36))
    return out


# Width in metres and the class of `Way` on the map, per kind of road.
ROADS = {"motorway": (12, "asphalt"), "trunk": (13, "asphalt"), "primary": (13, "asphalt"), "secondary": (11, "asphalt"), "tertiary": (8.5, "asphalt")}


def ways(features: list[Feature], old_town, built: cKDTree, starts: np.ndarray) -> list[dict]:
    """Today's larger roads and railways. A road takes its year from the houses along it."""
    groups: dict[tuple, list] = {}
    for feature in features:
        kind = feature.tags.get("highway")
        rail = feature.tags.get("railway") == "rail" and "service" not in feature.tags
        if feature.shape.geom_type != "LineString" or feature.tags.get("tunnel") or (kind not in ROADS and not rail):
            continue
        shape = place.plane(feature.shape)
        shape = shape.intersection(shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF))
        for piece in shapely.get_parts(shape):
            if piece.geom_type != "LineString" or piece.length < 8:
                continue
            middle = piece.interpolate(0.5, normalized=True)
            if rail:
                year = 1890
            else:
                _, near = built.query([middle.x, middle.y], k=25)
                year = int(np.clip(np.quantile(starts[near], 0.3) // 10 * 10, 1880, 2000))
                if kind == "motorway":
                    year = max(year, 1962)
            if old_town.contains(middle):
                year = 1888
            width, surface = (5.0, "rail") if rail else ROADS[kind]
            groups.setdefault((year, width, surface), []).append(piece)
    out = []
    for (year, width, surface), pieces in sorted(groups.items()):
        merged = shapely.line_merge(shapely.union_all(pieces))
        for piece in shapely.get_parts(merged):
            points = np.array(piece.simplify(0.8).coords)
            out.append({"from": year, "to": place.NOW, "width": width, "surface": surface, "points": np.round(points, 1).tolist()})
    return out
