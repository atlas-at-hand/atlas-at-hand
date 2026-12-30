"""The houses of Hillerød before today's, and the farms of the villages around it, of which nobody knows each, so they are estimates.

The town grew along the roads that met at the castle's gate, and its streets still run there, so its houses before
today's stand in rows along today's streets from the year the town reached a place (`growth` in
content/hillerod/geography.yaml), farther apart near its edge and along the roads out of it (`ribbons`), as Washington's
do (washington/fabric.py). They are long and low, one storey and a loft with the ridge along the street. Each stands
until a building of today takes its ground. Where a fire burned the town (`fires`), its houses of timber end in that year
and are built again, of timber after the fires before 1800 and of brick after 1834.

The villages of north Zealand were rows of farms along a street or around a green with a pond. Their farms here stand
along the village roads of today near each village's middle, the nearest first, as many as the cadastre of 1682 counts
where that is known (`villages`), and as many in each year as the village is thought to have had. A farm was two or
three long houses apart around its yard until about 1550, three wings around an open yard until the land reforms, and a
closed yard of four wings after. After the reforms of about 1790 many farms moved out to their fields; those are today's
farms, whose houses take their years in modern.py.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.london import fabric as london
from atlas.derivations.paris.fabric import until
from atlas.derivations.st_petersburg.fabric import on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.washington.fabric import Reach
from atlas.importers.osm import Feature

# Metres the edges of the growth are warped by: less than Washington's, since the first outlines are narrow strips.
WARP = 35.0
# Metres along the street and behind it: of a house in the town before 1800 or within 600 m of Torvet, and of one farther out.
NEAR, FAR = (15.0, 8.0), (18.0, 8.0)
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
# Half-timbered houses have gable roofs of straw until about these years, in the town and in the villages, and of red
# tiles after. Brick farms come in from about BRICK_FARMS.
THATCH_UNTIL, VILLAGE_THATCH_UNTIL, BRICK_FARMS = 1750, 1870, 1880
TIMBERED = ("danish_thatched", "danish_tiled")

# Roads of a village that farms stand along, and how far a farm's front stands from the road's middle.
VILLAGE_ROADS = {"primary", "secondary", "tertiary", "unclassified"}
# Village streets by name, whatever their kind.
VILLAGE_STREETS = ("Bygade", "Byvej", "Bytorv", "Gadekær")
# Lots for farms and houses in a village whose counts are not known.
FARMS, HOUSES = 12, 6
SETBACK = 6.0
# A farm's front along the road and its depth, of four wings around a yard, and a smaller house's.
FARM, COTTAGE = (26.0, 24.0), (13.0, 7.0)
# Metres between two lots along a road.
SPACING = 34.0
# The share of a lot's rank that is its distance from the village's middle; the rest is chance.
DISTANCE = 0.65
# Country roads get asphalt from about this year, and small roads in the kings' forests are no older than the hunting roads.
ASPHALT, FOREST_ROADS = 1930, 1680
# Metres across a village road that today.ways leaves out.
LANE = 4.5
# A road out of town keeps its own young year where so many houses stand within so many metres of its middle.
CROWD = (120.0, 12)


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
    reach = Reach(geography["growth"], geography["ribbons"], warp=WARP)
    last = place.year(geography["growth"][-1]["year"])
    parks = prep(green)
    torvet = place.spot(TORVET)
    fires = [(prep(place.area(f["area"])), place.year(f["year"]), f.get("rebuilt", "brick"), tuple(f.get("within", (1, 7))))
             for f in sorted(geography.get("fires", []), key=lambda f: f["year"])]
    lots, owns, aways = [], [], []
    shapes = dict(geography, opened=[], lost={"areas": []}, streets=[])
    for block in london.blocks_today(features, reach.with_roads(shapes), closed):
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
        burned = [(year, kind, within) for area, year, kind, within in fires if year > start and area.contains(lots[i].centroid)]
        out += _lot(lots[i], start, aways[i], rng, burned)
    old = until(out, standing, [])
    return [b for b in old if b.end - b.start >= SHORT or b.end < place.NOW and b.end - b.start >= 8 and b.kind in TIMBERED]


def _lot(shape: shapely.Polygon, start: int, away: float, rng: np.random.Generator, burned: list[tuple[int, str, tuple[int, int]]] | None = None) -> list[Building]:
    """Half-timbered houses under thatch and tiles first, then a house of brick that stands until it is replaced.

    Each of the fires in `burned`, as (year, rebuilt, within), ends the house standing then, and the lot is built again
    of timber or of brick so many years later.
    """
    out, end = [], place.NOW
    fires = sorted(burned or [])
    while start < 1860:
        lasts = int(rng.integers(*TIMBER_LASTS))
        fire = next(((year, kind, within) for year, kind, within in fires if start < year < start + lasts), None)
        if fire is not None:
            year, kind, within = fire
            out.append(_house(shape, start, year, away, rng, "timbered"))
            start = year + int(rng.integers(within[0], within[1] + 1))
            fires = [f for f in fires if f[0] > year]
            if kind == "brick":
                out.append(_house(shape, start, end, away, rng, "danish_brick"))
                return out
            continue
        out.append(_house(shape, start, min(start + lasts, end), away, rng, "timbered"))
        start += lasts
    out.append(_house(shape, start, end, away, rng, "danish_brick" if start < 1900 else "villa"))
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, kind: str) -> Building:
    near = away < TOWN
    if kind == "timbered":
        # One storey and a loft, the ridge along the street; a fifth of those near the market have two.
        kind = TIMBERED[start >= THATCH_UNTIL]
        height, pitch = (5.5 if near and rng.random() < 0.2 else rng.uniform(3.0, 3.8)), 1.1 if kind == "danish_thatched" else 0.9
    elif kind == "danish_brick":
        # One or two storeys of brick under red tiles, after the fire of 1834 and in the town that grew after.
        height, pitch = (rng.uniform(4.0, 4.5) if rng.random() < 0.33 else rng.uniform(6.0, 8.5) if near else rng.uniform(4.0, 6.5)), 0.8
    else:
        height, pitch = rng.uniform(6, 8), 0.8
        shape = london.part(shape, rng)
    return roofed(Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), pitch)


def villages(geography: dict, features: list[Feature], closed: BaseGeometry, dry: Dry, seed: int = 1688) -> list[Building]:
    """The farms and houses of the villages along their roads, each standing while the village had more of its lots built on than the lot's rank."""
    rng = np.random.default_rng(seed)
    roads = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and "highway" in f.tags
             and (f.tags["highway"] in VILLAGE_ROADS or any(word in f.tags.get("name", "") for word in VILLAGE_STREETS))]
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
        # Places along the roads for a lot: where its front meets the road, which way the road runs and which side.
        spots = []
        for line in (roads[i].intersection(reach) for i in tree.query(reach)):
            for piece in shapely.get_parts(line):
                if piece.geom_type != "LineString" or piece.length < 20:
                    continue
                for along in np.arange(rng.uniform(0, SPACING), piece.length, SPACING * rng.uniform(0.8, 1.25)):
                    p, q = piece.interpolate(along), piece.interpolate(min(along + 2, piece.length))
                    dx, dy = q.x - p.x, q.y - p.y
                    length = float(np.hypot(dx, dy))
                    if length < 0.5:
                        continue
                    side = 1 if rng.random() < 0.5 else -1
                    spots.append((float(np.hypot(p.x - x, p.y - y)) + rng.uniform(0, r * 0.25), p.x, p.y, dx / length, dy / length, side))
        farms, houses = entry.get("farms", FARMS), entry.get("houses", HOUSES)
        taken: list[shapely.Polygon] = []
        placed = [0, 0]
        for away, px, py, ux, uy, side in sorted(spots):
            if placed[0] >= farms and placed[1] >= houses:
                break
            farm = placed[0] < farms
            along, deep = FARM if farm else COTTAGE
            along, deep = along * rng.uniform(0.85, 1.15), deep * rng.uniform(0.85, 1.15)
            vx, vy = uy * side, -ux * side
            middle = np.array([px + vx * (SETBACK + deep / 2), py + vy * (SETBACK + deep / 2)])
            a = np.radians(rng.uniform(-6, 6))
            u = np.array([ux * np.cos(a) - uy * np.sin(a), ux * np.sin(a) + uy * np.cos(a)])
            v = np.array([vx * np.cos(a) - vy * np.sin(a), vx * np.sin(a) + vy * np.cos(a)])
            frame = (middle, u, v, along, deep)
            lot = _part(frame, 0, 0, along, deep)
            if blocked.intersects(lot) or any(lot.intersects(t) for t in taken):
                continue
            taken.append(lot.buffer(4))
            placed[0 if farm else 1] += 1
            rank = DISTANCE * min(away / r, 1.6) / 1.6 + (1 - DISTANCE) * rng.random()
            for start, end in village.spans(rank, rng):
                out += _farm(lot, farm, start, end, rng, frame)
    return on_land(out, dry)


def _part(frame: tuple, a: float, b: float, along: float, deep: float) -> shapely.Polygon:
    """A rectangle in a lot: `a` metres along the road from its middle and `b` away from the road, `along` by `deep`."""
    middle, u, v = frame[:3]
    c = middle + u * a + v * b
    return shapely.geometry.polygon.orient(shapely.Polygon([c + u * sa * along / 2 + v * sb * deep / 2 for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))


def _frame(lot: shapely.Polygon) -> tuple:
    ring = np.array(lot.exterior.coords)[:4]
    e0, e1 = ring[1] - ring[0], ring[3] - ring[0]
    return np.array(lot.centroid.coords[0]), e0 / np.hypot(*e0), e1 / np.hypot(*e1), float(np.hypot(*e0)), float(np.hypot(*e1))


def _ranges(frame: tuple, year: int, farm: bool, rng: np.random.Generator) -> list[shapely.Polygon]:
    """The houses of a farm or of a smaller holding in a year: long houses apart, three wings, or four around a yard."""
    _, _, _, along, deep = frame
    front = -deep / 2
    if not farm:
        return [_part(frame, 0, front + 3, min(along * 0.9, 14 if year >= 1200 else 12), 5.5 if year < 1200 else 6)]
    if year < 1200:
        # A long house of posts and wattle along the road, and a smaller one behind it.
        return [_part(frame, 0, front + 3.4, min(along + 4, rng.uniform(24, 32)), 6.5), _part(frame, rng.uniform(-6, 6), deep / 2 - 3, 10, 5)]
    if year < 1550:
        parts = [_part(frame, 0, front + 3.3, along * 0.75, 6.5), _part(frame, rng.uniform(-3, 3), deep / 2 - 3.3, along * 0.65, 6.5)]
        if rng.random() < 0.5:
            parts.append(_part(frame, (along / 2 - 3) * (1 if rng.random() < 0.5 else -1), 0, 6, deep * 0.4))
        return parts
    if year < 1790:
        wing = deep - 6.5 - 1
        return [_part(frame, 0, front + 3.25, along, 6.5), *(_part(frame, x * (along / 2 - 3.25), front + 6.5 + 1 + wing / 2, 6.5, wing) for x in (-1, 1))]
    return [courtyard(_part(frame, 0, 0, along, deep), 6.5)]


def _farm(lot: shapely.Polygon, farm: bool, start: int, end: int, rng: np.random.Generator, frame: tuple | None = None) -> list[Building]:
    """Long houses of posts and wattle before about 1200, then half-timbered farms around their yards under straw, later
    under tiles, and some of brick from about 1880, built again now and then."""
    frame = frame or _frame(lot)
    out = []
    while end - start >= 10:
        until_ = end if end - start < 160 else start + int(rng.integers(60, 160))
        kind = "hut" if start < 1200 else TIMBERED[start >= VILLAGE_THATCH_UNTIL]
        closed = farm and start >= 1790
        for shape in _ranges(frame, start, farm, rng):
            look = "danish_brick" if start >= BRICK_FARMS and rng.random() < 0.5 else kind
            height = rng.uniform(1.8, 2.2) if kind == "hut" else rng.uniform(3.0, 3.8) if closed else rng.uniform(2.4, 3.0)
            out.append(roofed(Building(shape, look, height, start, until_, seed=int(rng.integers(1, 32000)), paved=False), 1.0 if look == "danish_brick" else 1.1))
        start = until_
    return out


def road_years(roads: list[dict], geography: dict, near: cKDTree | None = None, forests: BaseGeometry | None = None) -> list[dict]:
    """The railways with the year of the line they belong to, and the roads between the villages from their own year.

    A road out in the country takes its year from the houses along it, which are mostly of today; but the roads between the
    villages are old, so none outside the town of 1950 is younger than `country_roads`, unless today's houses crowd along
    it (`near`, the middles of all houses) and are young, away from the villages' middles. Small roads in the kings' forests (`forests`) are no older than
    the hunting roads of 1680. Before asphalt, a road is of earth, or of cobbles in the old town from 1700 (`surfaces`).
    """
    lines = [(place.line(r["points"]), place.year(r["from"])) for r in geography["railways"] if not r.get("draw")]
    town = prep(shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]]))
    old = prep(place.area(geography["old"])) if "old" in geography else None
    woods = prep(forests) if forests is not None else None
    villages = prep(shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"]) for v in geography.get("villages", [])]))
    out = []
    for road in roads:
        line = shapely.LineString(road["points"])
        middle = line.interpolate(0.5, normalized=True)
        if road["surface"] == "rail":
            road["from"] = min(lines, key=lambda pair: pair[0].distance(middle))[1]
            out.append(road)
            continue
        if road["width"] < 12 and not town.contains(middle):
            crowded = near is not None and road["from"] >= 1950 and not villages.contains(middle) and len(near.query_ball_point([middle.x, middle.y], CROWD[0])) >= CROWD[1]
            if not crowded:
                road["from"] = min(road["from"], geography["country_roads"])
            if woods is not None and road["width"] < 9 and woods.contains(middle):
                road["from"] = max(road["from"], FOREST_ROADS)
        out += surfaces(road, old is not None and old.contains(middle))
    return out


def surfaces(road: dict, in_old_town: bool) -> list[dict]:
    """A road of asphalt as it was before: earth until ASPHALT, cobbles in the old town from 1700, and narrower."""
    if road["surface"] != "asphalt" or road["from"] >= ASPHALT:
        return [road]
    out, start = [], road["from"]
    if in_old_town and start < 1700:
        out.append(dict(road, surface="earth", to=1700, width=min(road["width"], 7)))
        start = 1700
    out.append(dict(road, surface="stone" if in_old_town else "earth", **{"from": start, "to": ASPHALT}, width=min(road["width"], 8 if in_old_town else 6)))
    out.append(dict(road, **{"from": ASPHALT}))
    return out


def lanes(features: list[Feature], geography: dict) -> list[Feature]:
    """The village roads that farms stand along (`VILLAGE_ROADS`, `VILLAGE_STREETS`) and that today.ways leaves out, as
    roads it draws, for `lane_surfaces` to make narrow."""
    reach = prep(shapely.union_all([shapely.Point(place.spot(v["at"])).buffer(v["radius"] * 1.5) for v in geography["villages"]]))
    out = []
    for f in features:
        kind = f.tags.get("highway")
        if f.shape.geom_type != "LineString" or kind is None or kind in today.ROADS:
            continue
        if (kind in VILLAGE_ROADS or any(word in f.tags.get("name", "") for word in VILLAGE_STREETS)) and reach.intersects(place.plane(f.shape)):
            out.append(Feature(f.id, {**f.tags, "highway": "tertiary"}, f.shape))
    return out


def old_lanes(roads: list[dict], geography: dict) -> list[dict]:
    """The village roads of `lanes` as old as the villages, even where today's houses crowd along them."""
    return [dict(r, **{"from": min(r["from"], geography["country_roads"])}) for r in roads]


def lane_surfaces(roads: list[dict]) -> list[dict]:
    """The village roads of `lanes` after road_years: LANE metres wide, and grey without a middle line once paved."""
    return [dict(r, width=min(r["width"], LANE), surface="stone" if r["surface"] == "asphalt" else r["surface"]) for r in roads]


def drawn_railways(geography: dict) -> list[dict]:
    """The railways that are gone, drawn by hand (`draw`), from their opening until they closed."""
    return [{"from": place.year(r["from"]), "to": place.year(r["to"]), "width": 5.0, "surface": "rail",
             "points": np.round(np.array(place.line(r["points"]).coords), 1).tolist()} for r in geography["railways"] if r.get("draw")]
