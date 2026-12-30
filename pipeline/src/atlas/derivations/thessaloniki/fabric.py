"""The houses of Thessaloniki and its villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py).

The areas are drawn by hand in content/thessaloniki/geography.yaml, with the share of their lots built on in each year.
Each of the AGES has lots of its own between the streets of its time, and a house of a later age ends the older one on
its ground. A great fire ends every house on the ground that burned: after that of 1890 new ones were built at once,
after that of 1917 the ground lay open until the new plan was drawn.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.landmarks import replaced
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.hattusa.fabric import ranks
from atlas.importers.osm import Feature

# The styles that share one laying out of lots, oldest first, and a year whose streets those lots leave free.
AGES = ((("hut",), -1500), (("greek",), -175), (("roman",), 310), (("byzantine",), 1000), (("ottoman", "jewish"), 1800), (("neoclassical",), 1900))
# Houses were built anew when the city changed: Pydna, the civil wars, Galerius, the great earthquakes, the Arabs, the
# Normans, the Ottomans, the Jews of Spain and the reforms of the 19th century; the rest are rounded.
TURNS = (-1200, -700, -168, -45, 300, 625, 904, 1185, 1430, 1495, 1620, 1760, 1870)
LOT = 280
# How many years the rubble of a fire lay.
RUBBLE = (3, 9)
# Metres from one row of graves to the next, and from one grave to the next in a row.
ROWS, ALONG = 4.0, 3.2
# The rows run as the eastern wall does, a guess.
BEARING = 34.4
LANES = {"residential", "living_street", "pedestrian", "unclassified"}


def grids(geography: dict) -> list[dict]:
    """The straight streets of the geography's `grids` as entries of `streets`: parallel lines each way inside their area.
    On the ground `under` a later building they were given up in the year `lost`."""
    out = []
    for entry in geography["grids"]:
        middle, a = np.array(place.spot(entry["at"]), float), np.radians(entry["bearing"])
        north, east = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        area = place.area(entry["area"])
        if "open" in entry:
            area = area.difference(place.area(entry["open"]))
        under = place.area(entry["under"]) if "under" in entry else shapely.Polygon()
        for ahead, across, apart in ((north, east, entry["apart"][0]), (east, north, entry["apart"][1])):
            for i in range(-30, 31):
                at = middle + across * apart * i
                line = shapely.LineString([at - ahead * 2500, at + ahead * 2500]).intersection(area)
                for part, end in ((line.difference(under), entry["to"]), (line.intersection(under), entry.get("lost"))):
                    out += [_street(entry["name"], entry["from"], end, entry["width"], entry["surface"], piece)
                            for piece in shapely.get_parts(part) if piece.geom_type == "LineString" and piece.length > 25]
    return out


def lanes(features: list[Feature], geography: dict) -> list[dict]:
    """The small streets inside the walls, which the map of today has: those of the upper town, probably on old lines, from
    the Ottoman age on, and those of the lower town from the plan made after the fire of 1917."""
    entry = geography["lanes"]
    walled, upper = place.area(geography["walled"]), place.area(entry["old"])
    shapely.prepare(walled)
    out = []
    for f in features:
        if f.tags.get("highway") not in LANES or f.shape.geom_type != "LineString" or f.tags.get("tunnel"):
            continue
        shape = place.plane(f.shape)
        if not walled.intersects(shape):
            continue
        # One way can run from the upper town down into the lower.
        for part, since, width, surface in ((shape.intersection(upper), entry["old_from"], 3.4, "stone"), (shape.intersection(walled).difference(upper), entry["new_from"], 7.0, "asphalt")):
            out += [_street(f.tags.get("name", "Lane"), since, "now", width, surface, piece.simplify(0.8))
                    for piece in shapely.get_parts(part) if piece.geom_type == "LineString" and piece.length > 12]
    return out


def _street(name: str, start, end, width: float, surface: str, line: BaseGeometry) -> dict:
    lon, lat = place.to_globe(*np.array(line.coords).T)
    return {"name": name, "from": start, "to": end, "width": width, "surface": surface, "points": np.column_stack([lat, lon]).tolist()}


def closed(streets: list[dict], year: int) -> BaseGeometry:
    """The streets of a year, which the lots of a town of that age leave free."""
    return shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.8, cap_style="flat") for s in streets if place.year(s["from"]) <= year < place.year(s["to"])])


def towns(geography: dict, streets: list[dict], heights: ground.Ground, seed: int = 315) -> list[Building]:
    """Every quarter of every age, with what the fires took."""
    jobs, shut = [], []
    for age, (styles, year) in enumerate(AGES):
        entries = [e for e in geography["towns"] if e["style"] in styles]
        shut.append(closed(streets, year))
        for quarter, entry in zip(quarters(entries, lot=LOT), entries, strict=True):
            if entry["style"] in ("hut", "greek"):
                quarter.area = rough(quarter.area, 8, 110)
            jobs.append((quarter, entry["style"], age))
    SHARED.update(jobs=jobs, closed=shut, heights=heights, gardens=geography["gardens"], here=place.here())
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i][0].area.area)
    try:
        with ProcessPoolExecutor(min(len(jobs), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_town, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    houses: list[Building] = []
    for age in range(len(AGES)):
        own = [house for i, job in enumerate(jobs) if job[2] == age for house in done[i]]
        houses = [*(replaced(houses, own) if houses and own else houses), *own]
    for fire in geography["fires"]:
        houses = burned(houses, prep(place.area(fire["area"])), fire["year"], fire["rebuilt"])
    return houses


def _town(i: int, seed: int) -> list[Building]:
    with place.visit(SHARED["here"]):
        quarter, style, age = SHARED["jobs"][i]
        build = lambda q, shape, start, end, rng: house(style, shape, start, end, rng)  # noqa: E731
        dense = style == "jewish"
        return laid_out([quarter], SHARED["closed"][age], SHARED["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=2600 if style in ("roman", "neoclassical") else 1400,
                        lasts=(70, 190) if style in ("ottoman", "jewish") else (130, 330), ranks=lambda q, lots, rng: ranks(q, lots, rng, SHARED["heights"]), gap=2.0 if dense else 2.6)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    scaled = lambda by: shapely.affinity.scale(shape, by, by)  # noqa: E731
    if style == "hut":
        # Rooms of mud brick and timber, side by side on the mound.
        return Building(scaled(0.94), "mudbrick", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False)
    if style == "neoclassical":
        return roofed(Building(scaled(0.94), "neoclassical", rng.choice([8.6, 12.4, 12.4, 16.0]) * rng.uniform(0.94, 1.06), start, end, seed=seed), 0.4)
    if style == "jewish":
        # Tall houses of wood and lath around crowded yards.
        kind = "plastered" if throw < 0.5 else "wooden" if throw < 0.85 else "timbered"
        body = courtyard(shape, 4.0) if shape.area > 150 and throw < 0.3 else scaled(0.97)
        return roofed(Building(body, kind, rng.uniform(5.5, 9.6), start, end, seed=seed), 0.34)
    if style == "ottoman":
        # Stone below, and above it a floor of timber and plaster that juts out over the lane, with a garden behind.
        kind = "plastered" if throw < 0.42 else "whitewashed" if throw < 0.62 else "timbered" if throw < 0.82 else "wooden"
        return roofed(Building(scaled(0.74), kind, rng.uniform(3.4, 7.4), start, end, seed=seed), 0.38)
    if style == "byzantine":
        kind = "byzantine" if throw < 0.5 else "house"
        return roofed(Building(courtyard(shape, 4.0) if throw < 0.35 else scaled(0.88), kind, rng.uniform(3.2, 7), start, end, seed=seed), 0.38)
    if style == "greek":
        # Mud brick on stone around a small court, under tiles. Those of the villages were smaller and stood apart.
        if start < -320:
            return roofed(Building(scaled(0.72), "mudbrick", rng.uniform(2.6, 3.8), start, end, seed=seed, paved=False), 0.45)
        return roofed(Building(courtyard(shape, 4.0) if throw < 0.65 else scaled(0.92), "house" if throw < 0.65 else "mudbrick", rng.uniform(3.2, 6), start, end, seed=seed), 0.38)
    kind = "domus" if throw < 0.4 else "insula" if throw > 0.88 else "house"
    height = rng.uniform(8, 12) if kind == "insula" else rng.uniform(3.8, 7.6)
    return roofed(Building(courtyard(shape, 4.8) if throw < 0.65 else scaled(0.95), kind, height, start, end, seed=seed), 0.38)


def burned(houses: list[Building], ground_, year: int, rebuilt: str | None) -> list[Building]:
    """The houses after a fire in `year` on its ground: those that stood end as rubble, and on most of their lots new ones of
    the style `rebuilt` stand until the old ones would have ended. Without a style nothing is built there again."""
    out = []
    for b in houses:
        if b.end <= year or not ground_.contains(b.shape.centroid):
            out.append(b)
            continue
        rng, last = np.random.default_rng(b.seed + year), b.end
        if b.start < year:
            b.end = year
            out.append(b)
            again = year + int(rng.integers(*RUBBLE))
            # Of some houses the walls still stood, and the others were heaps.
            solid = shapely.Polygon(b.shape.exterior)
            if rng.random() < 0.35:
                left = Building(courtyard(solid, 0.9), "roofless", b.height * rng.uniform(0.35, 0.9), year, min(again, last), seed=b.seed)
            else:
                left = Building(shapely.affinity.scale(solid, *rng.uniform(0.6, 0.95, 2)), "harappan", rng.uniform(0.3, 1.2), year, min(again, last), seed=b.seed)
            out.append(left)
            if rebuilt and last - again > 5 and rng.random() < 0.9:
                out.append(house(rebuilt, shapely.Polygon(b.shape.exterior), again, last, rng))
        elif rebuilt:
            out.append(b)
    return out


def graves(geography: dict, streets: list[dict], seed: int = 1493) -> list[Building]:
    """The stones of the graveyards in rows. Those nearest the walls came first, and the ground was full in the year `full`."""
    rng = np.random.default_rng(seed)
    walled, out = place.area(geography["walled"]), []
    for entry in geography["graves"]:
        area = place.area(entry["area"]).difference(closed(streets, 1800))
        first, full, last = (place.year(entry[key]) for key in ("from", "full", "to"))
        middle, a = np.array(area.centroid.coords[0]), np.radians(BEARING)
        ahead, across = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        reach = int(area.length / 2)
        i, j = (grid.ravel() for grid in np.meshgrid(np.arange(-reach, reach, ROWS), np.arange(-reach, reach, ALONG)))
        spots = middle + i[:, None] * across + j[:, None] * ahead + rng.normal(0, 0.6, (len(i), 2))
        spots = spots[shapely.contains_xy(area, spots[:, 0], spots[:, 1])]
        away = shapely.distance(shapely.points(spots), walled)
        share = np.clip(away / away.max() + rng.normal(0, 0.08, len(away)), 0, 1)
        for (x, y), since, there in zip(spots.tolist(), (first + 5 + share * (full - first)).astype(int).tolist(), (rng.random(len(spots)) < 0.82).tolist(), strict=True):
            if there:
                stone = place.rectangle(x, y, rng.uniform(1.8, 2.7), rng.uniform(0.9, 1.6), 90 - BEARING + rng.normal(0, 12))
                out.append(Building(shapely.geometry.polygon.orient(stone), "adobe", rng.uniform(0.2, 0.55), since, last, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def villages(standing: list[Building], geography: dict, seed: int = 1478) -> list[Building]:
    """An earlier house before many of today's in the villages, from a year drawn for each square kilometre. The city's suburbs had none."""
    rng = np.random.default_rng(seed)
    young = prep(shapely.union_all([place.area(points) for entry in geography["later"] for points in entry["areas"]]))
    old = [prep(shapely.Point(place.spot(at)).buffer(450)) for at in geography["villages"]["at"]]
    first, last = (place.year(geography["villages"][key]) for key in ("from", "to"))
    begun = [int(rng.integers(first, last)) for _ in old]
    out = []
    for b in standing:
        at = b.shape.centroid
        if b.shape.area > 400 or b.kind in ("mosque", "farm", "hall", "block") or young.contains(at) or rng.random() > 0.5:
            continue
        since = next((year for area, year in zip(old, begun, strict=True) if area.contains(at)), None)
        if since is None:
            continue
        start = since + int(rng.integers(0, 120))
        if b.start - start >= 25:
            own = Building(shapely.affinity.scale(shapely.Polygon(b.shape.exterior), 0.8, 0.8), "mudbrick" if rng.random() < 0.6 else "whitewashed", rng.uniform(3, 5), start, b.start,
                           seed=int(rng.integers(1, 32000)), paved=False)
            out.append(roofed(own, 0.4))
    return out
