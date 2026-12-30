"""Today's buildings of Seville, with estimated years, and their looks.

Outlines come from OpenStreetMap, and where it has none from Spain's Instituto Geográfico Nacional through Overture Maps,
with the number of floors of nearly each. None has a year, since the Spanish cadastre's services, which know it, gave no
answers in December 2026. So a house takes its year from the outlines of the growing city drawn by hand (`later` in
geography.yaml), from its floors, and from the ground that satellites saw built on since 1975 (city/built.py).

The old town's houses stand around a patio, whitewashed or painted in ochre, and most have a flat roof behind a parapet
(azotea) rather than tiles, more so since the 18th century. The new avenues of 1910 to 1935 have tall houses of brick and
tiles. Los Remedios, Nervión and the estates of the 1950s to 1970s are blocks of brick and plaster of 5 to 12 floors.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations import city
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.madrid.modern import FLOOR, OLD_FLOOR, TOP, House
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-seville-2026"
TILES = 0.5
# Outside this many metres from the middle, outlines lose the corners that do not show, and small ones are left out: metres
# away, tolerance, and the smallest area in square metres.
DETAIL = ((4_000, 0.45, 16), (8_000, 1.2, 40), (99_000, 2.0, 60))
# An outline that shares more than this of its ground with one of OpenStreetMap's is the same building.
SAME = 0.12
# Houses with this many floors came with the concrete of the 1950s, but for the few on the avenues of the 1920s.
TALL, CONCRETE = 5, 1955
# Low buildings larger than this in square metres are workshops, shops and stores.
STORE = 500


def _drawn(shape: shapely.Geometry) -> list[shapely.Polygon]:
    """The polygons of an outline as they are drawn at their distance, without those too small to see there."""
    out = []
    for part in place.polygons(shape):
        far = max(abs(part.centroid.x), abs(part.centroid.y))
        if far > place.HALF * 0.985:
            continue
        tolerance, smallest = next((t, s) for reach, t, s in DETAIL if far < reach)
        outline = clean(part, tolerance)
        if outline is not None and outline.area >= smallest:
            out.append(outline)
    return out


def year(reached: int | None, seen: int, floors: int, rng: np.random.Generator) -> int:
    """An estimated year for a house of today. `reached` is when the city reached its place, or None outside every outline
    drawn by hand, and `seen` the year that satellites suggest for it."""
    if reached is None:
        return seen
    tall = floors >= TALL
    if reached < 1310:
        # Inside the walls and in Triana, half of the houses are from before the Civil War, few of them older than 1700.
        throw = rng.random()
        old = int(rng.integers(1700, 1900)) if throw < 0.35 else int(rng.integers(1900, 1936)) if throw < 0.55 else 0
        return old if old and not tall else int(rng.integers(CONCRETE, 2008))
    if tall:
        return max(seen, CONCRETE)
    if reached < 1900:
        return max(reached, 1840) if rng.random() < 0.3 else int(rng.integers(1900, 1936)) if rng.random() < 0.3 else seen
    # The first houses of a new quarter, or one that took the place of such a house later.
    return reached if seen < reached or rng.random() < 0.55 else seen


def houses(features: list[Feature], taken: set[str], sites: BaseGeometry, data_dir: Path, growth: Growth) -> list[House]:
    """Today's houses: OpenStreetMap's, and Overture's where OpenStreetMap has none. `taken` are the landmarks' outlines and
    `sites` their ground today."""
    rows = [(r.name, part, r.tags, today.number(r.tags.get("building:levels"))) for r in today.outlines(features, taken)
            if r.tags["building"] not in today.SMALL for part in _drawn(r.shape)]
    file = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    more = [h for h in overture.read(file) if not h.underground and h.dataset != "OpenStreetMap"]
    shapes = [shapely.make_valid(place.plane(h.shape)) for h in more]
    known = np.array([place.plane(f.shape) for f in features if f.tags.get("building") and f.shape.geom_type.endswith("Polygon")], dtype=object)
    known = np.append(shapely.make_valid(known), place.polygons(sites))
    mine, theirs = shapely.STRtree(known).query(shapes, predicate="intersects")
    shared = np.zeros(len(shapes))
    np.add.at(shared, mine, shapely.area(shapely.intersection(np.array(shapes, dtype=object)[mine], known[theirs])))
    for h, shape, same in zip(more, shapes, (shared > SAME * shapely.area(shapes)).tolist(), strict=True):
        if not same:
            rows += [(h.id, part, {"building": "industrial" if h.use == "industrial" else "yes"}, h.floors) for part in _drawn(shape)]

    x, y = np.array([part.centroid.coords[0] for _, part, _, _ in rows]).T
    dice = [today.dice(f"{name}{k}year") for k, (name, *_) in enumerate(rows)]
    seen, means = built.years(built.shares(data_dir, x, y), np.array([d.random() for d in dice])), built.heights(data_dir, x, y)
    out = []
    for (name, part, tags, floors), rng, late, mean in zip(rows, dice, seen.tolist(), means.tolist(), strict=True):
        levels = int(floors or 0) or max(1, round((mean or 6) / FLOOR))
        start = today.started(tags, rng) or year(growth.year(part.centroid, rng), late, levels, rng)
        use = "3_industrial" if levels == 1 and part.area > STORE and start > 1900 else "1_residential" if tags["building"] == "yes" else ""
        out.append(House(name, part, min(start, place.NOW), levels, use, tags, []))
    return out


def look(house: House, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height in metres, and the pitch of its roof or 0 for a flat one."""
    year, use, floors, area = house.start, house.tags.get("building", "yes"), house.floors, house.shape.area
    storey = OLD_FLOOR if year < 1940 else FLOOR
    height = floors * storey + TOP
    if use in today.CHURCHES:
        return "church", max(height, 10.0), 0.9
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "train_station", "parking", "farm_auxiliary") or house.use == "3_industrial":
        return "hall", min(height, 9.0) if floors <= 2 else height, 0.0
    home = use in today.HOUSES or (house.use == "1_residential" and floors <= 3 and area < 400)
    if year < 1900:
        return ("whitewashed" if rng.random() < 0.6 else "plastered"), height, TILES if rng.random() < 0.45 else 0.0
    if year < 1945:
        if floors <= 2:
            return ("whitewashed" if rng.random() < 0.55 else "villa"), height, TILES if rng.random() < 0.5 else 0.0
        return ("plastered" if rng.random() < 0.5 else "umbertine"), height, TILES if rng.random() < 0.3 else 0.0
    if home:
        return ("whitewashed" if rng.random() < 0.6 else "villa" if rng.random() < 0.5 else "semi"), height, TILES if rng.random() < 0.45 else 0.0
    if year < 1982:
        if floors <= 6 or rng.random() < 0.6:
            return ("redbrick" if rng.random() < 0.55 else "council"), height, 0.0
        return "slab", height, 0.0
    if house.use in ("4_1_office", "4_2_retail") and rng.random() < 0.4:
        return "glass", height, 0.0
    return ("flats" if rng.random() < 0.7 else "redbrick" if rng.random() < 0.6 else "slab"), height, 0.0


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    out = []
    for house in found:
        rng = today.dice(house.name + "look")
        kind, height, pitch = look(house, rng)
        seed = int(rng.integers(1, 32000))
        building = Building(house.shape, kind, height, house.start, place.NOW, seed=seed)
        if pitch:
            building = roofed(building, pitch)
            building.height = max(building.height - building.rise * 0.6, 2.6)
        out.append(building)
    return out
