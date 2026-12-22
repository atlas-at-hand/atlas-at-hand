"""Today's buildings of Antakya, with the years they were built and what the earthquakes of February 2023 left of them.

The outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from satellite pictures (baghdad/modern.py). They
show the city as it was before the earthquakes: the old town, of which hardly a fifth is left, is complete in them. Nobody has published which houses fell or were
taken down, house by house, under a licence that the atlas can use. So the map takes a share of the houses of each quarter by chance (`quake` in
content/antioch/geography.yaml), after the figures for the whole city. No house that is missing on the map is evidence of a lost one.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth, box_around
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-antioch-2026"
# In the old town most houses of today came after the first of these years and before the last.
REBUILT = (1874, 1925, 1995)
# In the old town one outline can hold a whole block of houses that share walls. Larger ones without a name are left out there, so the old houses laid out by
# rule stay.
BLOCK = 1400
TOWER = 40
QUAKE = 2023
# The share of the lost houses that fell at once. The others were taken down in the following years, until the last of them.
FELL, CLEARED = 0.3, 2025


def outlines(data_dir: Path, features: list[Feature], taken: set[str], old: BaseGeometry) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(old)
    return [r for r in rows if not (r.shape.area > BLOCK and set(r.tags) <= {"building"} and old.contains(r.middle))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1939) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for blocks of flats.
            if year < 1970 and own.random() < 0.6:
                year = max(drawn, int(own.integers(1975, 2012)))
        kind, height = looks(row, year, usual, old=in_old, rng=own)
        house = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(house, 0.3) if in_old and year < 1960 and height < 9 else house)
    return out


def looks(row: today.Outline, year: int, usual: float, *, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = float(np.clip(round((usual or 6) * rng.uniform(0.85, 1.5) / 3.1), 1, 12)) * 3.1 + 0.8
    if area < 90:
        height = min(height, 7.0)
    if use == "greenhouse":
        return "glass", 3.4
    if use in CHURCHES:
        return "church", min(6 + area**0.5 * 0.35, 16)
    if use in HALLS or (area > 2000 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 40:
        height = levels * 3.1 + 0.8
    if tagged and 2 < tagged < 150:
        height = tagged
    if old and year < 1960:
        return ("bayed" if rng.random() < 0.6 else "mudbrick"), min(height, 7.6)
    if year < 1950:
        return "mudbrick", min(height, 6.5)
    if height > TOWER:
        return "slab", height
    if use in HOUSES and height < 9:
        return "villa", height
    if height < 7.5:
        return ("dusty" if rng.random() < 0.7 else "villa"), height
    # Blocks of flats of four to eight floors, plastered, with deep balconies.
    return ("polykatoikia" if rng.random() < 0.65 else "flats"), height


def after_the_quake(houses: list[Building], geography: dict, seed: int = 20230206) -> tuple[list[Building], list[Building]]:
    """The houses with the years in which the lost ones ended, and the heaps where houses fell at once."""
    rng = np.random.default_rng(seed)
    zones = [(prep(place.area(z["area"])), z["gone"]) for z in geography["quake"]]
    out, fallen = [], []
    for house in houses:
        middle = house.shape.centroid
        share = next((gone for zone, gone in zones if zone.contains(middle)), geography["elsewhere_gone"])
        # Higher houses did worse than houses of one floor, and the newest did better.
        share *= 1.12 if house.height > 9 else 0.9
        if house.start >= 2008:
            share *= 0.75
        throw = rng.random()
        if house.end < place.NOW or house.start >= QUAKE or throw >= share:
            out.append(house)
        elif throw < share * FELL:
            out.append(dataclasses.replace(house, end=QUAKE))
            fallen.append(Building(shapely.Polygon(house.shape.exterior), "adobe", float(np.clip(house.height * 0.2, 1, 3.6)), QUAKE, QUAKE + int(rng.integers(1, 3)), seed=house.seed, paved=False))
        else:
            out.append(dataclasses.replace(house, end=int(rng.integers(QUAKE + 1, CLEARED + 1))))
    return out, fallen


def containers(features: list[Feature], geography: dict, taken: BaseGeometry) -> list[Building]:
    """Rows of dwellings of 3 by 7 metres in the camps that OpenStreetMap maps. How many stood in each is an estimate."""
    entry = geography["containers"]
    camps = [shapely.make_valid(place.plane(f.shape)) for f in features if f.shape.geom_type.endswith("Polygon") and any(name in f.tags.get("name", "") for name in entry["names"])]
    camps = [c for camp in camps for c in place.polygons(camp) if c.area > 1500]
    out = []
    for camp in _apart(camps):
        out += _rows(camp.difference(taken).buffer(-5), (7.0, 3.0), (4.2, 5.5), None, lambda shape, rng: Building(
            shape, "whitewashed", 2.7, place.year(entry["from"]), place.NOW, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def new_flats(geography: dict, taken: BaseGeometry) -> list[Building]:
    """Blocks of flats of the state's housing agency on the sites that OpenStreetMap maps as under construction. Their plans are estimates."""
    out = []
    for entry in geography["rebuilt"]:
        year = place.year(entry["year"])
        out += _rows(place.area(entry["area"]).difference(taken), (24.0, 19.0), (22.0, 24.0), entry["bearing"], lambda shape, rng, year=year: Building(
            shape, "flats", 3.1 * int(rng.integers(4, 6)) + 0.8, year + int(rng.integers(0, 2)), place.NOW, seed=int(rng.integers(1, 32000))), entry["share"])
    return out


def _apart(shapes: list) -> list:
    """The camps without the ground that a larger one already holds."""
    out, held = [], shapely.Polygon()
    for shape in sorted(shapes, key=lambda s: -s.area):
        rest = shape.difference(held)
        held = held.union(shape)
        out += [p for p in place.polygons(rest) if p.area > 1500]
    return out


def _rows(area: BaseGeometry, size: tuple[float, float], gaps: tuple[float, float], bearing: float | None, make, share: float = 0.92) -> list[Building]:
    """Buildings of one size in even rows over an area, along its longer side where no bearing is given."""
    if area.is_empty:
        return []
    middle = area.centroid
    rng = np.random.default_rng(int(abs(middle.x) * 7 + abs(middle.y)) + 11)
    if bearing is None:
        box = box_around(shapely.convex_hull(area))
        ahead = max(box[1] - box[0], box[2] - box[1], key=lambda side: np.hypot(*side))
        bearing = float(np.degrees(np.arctan2(-ahead[1], ahead[0])))
    a = np.radians(bearing)
    u, v = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
    reach = np.hypot(area.bounds[2] - area.bounds[0], area.bounds[3] - area.bounds[1]) / 2
    step = (size[0] + gaps[0], size[1] + gaps[1])
    shapely.prepare(area)
    out = []
    for i in np.arange(-reach, reach, step[0]):
        for j in np.arange(-reach, reach, step[1]):
            at = np.array([middle.x, middle.y]) + i * u + j * v
            shape = shapely.geometry.polygon.orient(place.rectangle(at[0], at[1], *size, bearing))
            if area.contains(shape) and rng.random() < share:
                out.append(make(shape, rng))
    return out
