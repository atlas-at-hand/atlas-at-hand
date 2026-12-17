"""The Yamuna at Delhi in every age, and the tanks and lakes that the sultans dug and that dried up again.

The river ran along the walls of Firozabad, Purana Qila and Shahjahanabad, and has since moved east by up to a
kilometre. content/delhi/geography.yaml has its channels of each age as lines with widths, drawn by hand, and the tanks
with their years. Today's river is OpenStreetMap's.
"""

from __future__ import annotations

import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# How far the beds of the old tanks are smoothed, in metres.
BED = 150
# Smaller water of today is ponds and pools, which the map would draw as specks.
SMALLEST = 6000
# Points in the Yamuna. OpenStreetMap calls drains and canals rivers too, and only what touches these is the Yamuna.
YAMUNA = ((28.6230, 77.2555), (28.5900, 77.2750), (28.7270, 77.2370), (28.5290, 77.3330))


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The river, and all water of today that is large enough to read as water."""
    rivers = []
    for f in features:
        flowing = f.tags.get("water") == "river" or f.tags.get("waterway") == "riverbank"
        if flowing and f.shape.geom_type.endswith("Polygon"):
            rivers.append(shapely.make_valid(place.plane(f.shape)))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    joined = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    seeds = [shapely.Point(place.spot(p)) for p in YAMUNA]
    river = shapely.union_all([p for p in place.polygons(joined) if any(p.buffer(20).contains(s) for s in seeds)])
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def tanks(geography: dict, year: int) -> list[BaseGeometry]:
    """The tanks and lakes of the geography that held water in a year, without the islands in them."""
    out = []
    for t in geography["tanks"]:
        if place.year(t["from"]) <= year < place.year(t["to"]):
            islands = shapely.union_all([place.area(points).buffer(12) for points in t.get("islands", [])])
            out.append(rough(place.area(t["area"]).buffer(-20).buffer(20), 8, 90).difference(islands))
    return out


def waters(geography: dict, river: BaseGeometry, whole: BaseGeometry) -> Waters:
    """Today's water, and all water until each year in which the river moved or a tank was dug or dried up."""
    entry = geography["river"]
    south, north = (place.spot([lat, place.here().lon])[1] for lat in entry["between"])
    half = place.HALF
    window = shapely.box(-half, -half, half, half)
    beyond = river.intersection(shapely.union_all([shapely.box(-half, -half, half, south), shapely.box(-half, north, half, half)]))
    courses = [(place.year(age["until"]), age) for age in entry["ages"]]
    last = courses[-1][0]
    edges = sorted({until for until, _ in courses} | {place.year(t[key]) for t in geography["tanks"] for key in ("from", "to") if place.year(t[key]) < last})
    ages = []
    for until in edges:
        age = next(a for u, a in courses if until <= u)
        course = river if age.get("today") else shapely.union_all([beyond, *(channel(entry["channels"][name]) for name in age["channels"])])
        ages.append((until, shapely.union_all([course, *tanks(geography, until - 1)]).intersection(window)))
    return Waters(whole, ages)


def beds(heights: ground.Ground, geography: dict) -> ground.Ground:
    """The ground with smooth beds where the old tanks lay. Today's roads cross them, and would show as lines in the water."""
    lakes = shapely.union_all([place.area(t["area"]).buffer(30) for t in geography["tanks"]])
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        cell = 2 * half / grid.shape[0]
        inside = shapely.contains_xy(lakes, x, y).astype(float)
        if not inside.any():
            grids.append(grid)
            continue
        weight = ndimage.gaussian_filter(inside, max(1.0, 20 / cell))
        smooth = ndimage.gaussian_filter(grid, max(1.0, BED / cell))
        grids.append(grid * (1 - weight) + smooth * weight)
    return ground.Ground(*grids)
