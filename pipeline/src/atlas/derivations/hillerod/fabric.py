"""The houses of Hillerød before today's, and the farms of the villages around it, of which nobody knows each, so they are estimates.

The town grew along the roads that met at the castle's gate, and its streets still run there, so its houses before
today's stand in rows along today's streets from the year the town reached a place (`growth` in
content/hillerod/geography.yaml), farther apart near its edge and along the roads out of it (`ribbons`), as Washington's
do (washington/fabric.py). Each stands until a building of today takes its ground. Where a fire burned the town
(`fires`), its houses of timber end in that year and are built again of brick within a few years.

The villages of north Zealand were rows of farms along a street or around a green with a pond. Their farms here stand
along today's roads near each village's middle, fewer the farther out, as many in each year as the village is thought
to have had (`villages`). After the land reforms of about 1790 many farms moved out to their fields; those are today's
farms, whose houses take their years in modern.py.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.london import fabric as london
from atlas.derivations.paris.fabric import until
from atlas.derivations.st_petersburg.fabric import on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.washington.fabric import Reach
from atlas.importers.osm import Feature

# Metres along the street and behind it: of a house in the town before 1800 or within 600 m of Torvet, and of one farther out.
NEAR, FAR = (10.0, 11.0), (16.0, 10.0)
TOWN = 600
TORVET = [55.9295, 12.3034]
# An old house that a building of today replaced within so many years was hardly there, and is left out.
SHORT = 20
# Years on average, after the town reached a place, before a block began to fill and before a lot in it was built on.
# No lot waits longer than LATEST.
BLOCK, FILL, LATEST = 6.0, 18.0, 1950
# Along the roads out of town: the years a lot waited on average, and the share of lots built on at all.
ROADSIDE = (25.0, 0.5)
# Half-timbered houses stood about this many years before they were built again.
TIMBER_LASTS = (60, 150)

# Roads of a village that farms stand along, and how far a farm's front stands from the road's middle.
VILLAGE_ROADS = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service", "track"}
SETBACK = 6.0
# A farm's front along the road and its depth, of four wings around a yard, and a smaller house's.
FARM, COTTAGE = (24.0, 22.0), (13.0, 8.0)
# Metres between two lots along a road.
SPACING = 34.0
# The share of a lot's rank that is its distance from the village's middle; the rest is chance.
DISTANCE = 0.65


def as_areas(growth: list[dict]) -> list[dict]:
    """The growth with its circles as areas too, since London's blocks read only areas."""
    out = []
    for entry in growth:
        areas = list(entry.get("areas", []))
        for c in entry.get("circles", []):
            ring = shapely.Point(place.spot(c["at"])).buffer(c["radius"], 8).exterior
            lon, lat = place.to_globe(*np.array(ring.coords).T)
            areas.append([[float(b), float(a)] for a, b in zip(lon, lat, strict=True)])
        out.append({"year": entry["year"], "areas": areas})
    return out


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, standing: list[Building], seed: int = 1622) -> list[Building]:
    """The houses along today's streets of the town before today's, until a building of today takes their ground."""
    rng = np.random.default_rng(seed)
    reach = Reach(geography["growth"], geography["ribbons"])
    last = place.year(geography["growth"][-1]["year"])
    parks = prep(green)
    torvet = place.spot(TORVET)
    fires = [(prep(place.area(f["area"])), place.year(f["year"])) for f in geography.get("fires", [])]
    lots, owns, aways = [], [], []
    shapes = dict(geography, opened=[], lost={"areas": []}, streets=[])
    for block in london.blocks(features, reach.with_roads(shapes), closed):
        middle = block.representative_point()
        first = reach.years(np.array([middle.coords[0]]))[0][0]
        first = last if np.isnan(first) else first
        away = float(np.hypot(middle.x - torvet[0], middle.y - torvet[1]))
        own = rng.exponential(BLOCK)
        for shape in london.rows(block, *(NEAR if first < 1800 or away < TOWN else FAR), rng):
            if not parks.contains(shape.centroid):
                lots.append(shape)
                owns.append(own)
                aways.append(away)
    at = np.array([lot.centroid.coords[0] for lot in lots]).reshape(-1, 2)
    reached, roadside = reach.years(at)
    out: list[Building] = []
    for i in np.flatnonzero(~np.isnan(reached)):
        if roadside[i] and rng.random() > ROADSIDE[1]:
            continue
        delay = rng.exponential(ROADSIDE[0]) if roadside[i] else owns[i] + rng.exponential(FILL)
        start = int(min(reached[i] + delay, LATEST))
        burned = next((year for area, year in fires if area.contains(lots[i].centroid) and year > start), None)
        out += _lot(lots[i], start, aways[i], rng, burned)
    old = until(out, standing, [])
    return [b for b in old if b.end - b.start >= SHORT or b.end < place.NOW and b.end - b.start >= 8 and b.kind == "timbered"]


def _lot(shape: shapely.Polygon, start: int, away: float, rng: np.random.Generator, burned: int | None = None) -> list[Building]:
    """Half-timbered houses under thatch and tiles first, then a plastered house of brick that stands until it is replaced.

    A fire in `burned` ends the timbered house standing then, and the lot is built again of brick from one to six years later.
    """
    out, end = [], place.NOW
    while start < 1860:
        lasts = int(rng.integers(*TIMBER_LASTS))
        if burned is not None and start < burned < start + lasts:
            out.append(_house(shape, start, burned, away, rng, "timbered"))
            start = burned + int(rng.integers(1, 7))
            break
        out.append(_house(shape, start, min(start + lasts, end), away, rng, "timbered"))
        start += lasts
    out.append(_house(shape, start, end, away, rng, "biedermeier" if away < TOWN and start < 1900 else "plastered" if start < 1900 else "villa"))
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, kind: str) -> Building:
    near = away < TOWN
    if kind == "timbered":
        # One storey and a loft, two in the street at the castle's gate.
        height, pitch = (rng.uniform(5, 8) if near else rng.uniform(4, 6)), 0.9
    elif kind == "biedermeier":
        height, pitch = rng.uniform(8, 11), 0.6
    elif kind == "plastered":
        height, pitch = rng.uniform(6, 8.5), 0.7
    else:
        height, pitch = rng.uniform(6, 8), 0.8
        shape = london.part(shape, rng)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def villages(geography: dict, features: list[Feature], closed: BaseGeometry, dry: Dry, seed: int = 1688) -> list[Building]:
    """The farms and houses of the villages along today's roads, each standing while the village had more of its lots built on than the lot's rank."""
    rng = np.random.default_rng(seed)
    roads = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in VILLAGE_ROADS]
    tree = shapely.STRtree(roads)
    blocked = prep(closed)
    out: list[Building] = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        village = Quarter(entry["name"], shapely.Point(x, y).buffer(r), years, shares, 0)
        reach = shapely.Point(x, y).buffer(r * 1.5)
        lines = [roads[i].intersection(reach) for i in tree.query(reach)]
        taken: list[shapely.Polygon] = []
        for line in lines:
            for piece in shapely.get_parts(line):
                if piece.geom_type != "LineString" or piece.length < 20:
                    continue
                for along in np.arange(rng.uniform(0, SPACING), piece.length, SPACING * rng.uniform(0.8, 1.25)):
                    p, q = piece.interpolate(along), piece.interpolate(min(along + 2, piece.length))
                    dx, dy = q.x - p.x, q.y - p.y
                    if np.hypot(dx, dy) < 0.5:
                        continue
                    turn = float(np.degrees(np.arctan2(dx, dy)))
                    side = 1 if rng.random() < 0.5 else -1
                    away = float(np.hypot(p.x - x, p.y - y)) / r
                    farm = away < 0.7 and rng.random() < 0.7 or rng.random() < 0.25
                    wide, deep = FARM if farm else COTTAGE
                    nx, ny = dy / np.hypot(dx, dy) * side, -dx / np.hypot(dx, dy) * side
                    middle = (p.x + nx * (SETBACK + deep / 2), p.y + ny * (SETBACK + deep / 2))
                    lot = shapely.geometry.polygon.orient(place.rectangle(*middle, wide * rng.uniform(0.85, 1.15), deep * rng.uniform(0.85, 1.15), turn + rng.uniform(-6, 6)))
                    if blocked.intersects(lot) or any(lot.intersects(t) for t in taken):
                        continue
                    taken.append(lot.buffer(4))
                    rank = DISTANCE * min(away, 1.6) / 1.6 + (1 - DISTANCE) * rng.random()
                    for start, end in village.spans(rank, rng):
                        out += _farm(lot, farm, start, end, rng)
    return on_land(out, dry)


def _farm(lot: shapely.Polygon, farm: bool, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """Long houses of posts and wattle before about 1200, then half-timbered farms around their yards, built again now and then."""
    out = []
    while end - start >= 10:
        until_ = end if end - start < 160 else start + int(rng.integers(60, 160))
        kind = "hut" if start < 1200 else "timbered"
        shape = courtyard(lot, 6.5) if farm and kind == "timbered" else london.part(lot, rng) if not farm else lot
        out.append(roofed(Building(shape, kind, rng.uniform(4.2, 6) if farm else rng.uniform(3.6, 5), start, until_, seed=int(rng.integers(1, 32000)), paved=False), 0.9 if not farm else 0.36))
        start = until_
    return out


def road_years(roads: list[dict], geography: dict) -> list[dict]:
    """The railways with the year of the line they belong to, and the roads between the villages from their own year.

    A road out in the country takes its year from the houses along it, which are mostly of today; but the roads between the
    villages are old, so none outside the town of 1950 is younger than COUNTRY, unless it is a road of today by name.
    """
    lines = [(place.line(r["points"]), place.year(r["from"])) for r in geography["railways"]]
    town = prep(shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]]))
    for road in roads:
        line = shapely.LineString(road["points"])
        middle = line.interpolate(0.5, normalized=True)
        if road["surface"] == "rail":
            road["from"] = min(lines, key=lambda pair: pair[0].distance(middle))[1]
        elif road["width"] < 12 and not town.contains(middle):
            road["from"] = min(road["from"], geography["country_roads"])
    return roads
