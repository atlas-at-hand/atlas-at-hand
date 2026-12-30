"""Today's buildings of Begrawiya, Kabushiya and the villages on both banks of the Nile, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs of Google and Microsoft drew from pictures from
above. None has a year, and the server with the satellites' measurements of built-up ground was down when this city was built, so every
year is an estimate: those near the middle of an old village are older, and most were built since the 1970s, as the country's
people grew many times over. Among the ruins the programs took pyramids and walls for houses, so there only named outlines stay.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations import city
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-meroe-2026"
# Smaller outlines are latrines, pens and trees: up to so many metres from the middle, and beyond it.
SMALLEST, SMALLEST_FAR, NEAR = 12, 24, 5000
# Google's program took fields and sandbanks on the west bank for roofs of up to 18,000 square metres. OpenStreetMap has nothing this large there.
LARGEST_DRAWN_BY_PROGRAM = 1500


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    site = shapely.union_all([place.area(area) for area in geography["site"]])
    shapely.prepare(site)
    kept = set(geography["site_houses"])
    out = []
    for house, shape in zip(houses, shapes, strict=True):
        osm = (house.record or "").split("@")[0] if house.dataset == "OpenStreetMap" else ""
        middle = shape.centroid
        if osm in taken or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985 or (site.contains(middle) and osm not in kept):
            continue
        if not osm and shape.area > LARGEST_DRAWN_BY_PROGRAM:
            continue
        for part, piece in enumerate(shapely.get_parts(shape)):
            outline = clean(piece, 0.3)
            if outline is not None and outline.area >= (SMALLEST if middle.distance(shapely.Point(0, 0)) < NEAR else SMALLEST_FAR):
                out.append(today.Outline(f"{osm or house.id}.{part}", {"building": "yes", **tags.get(osm, {})}, outline, outline.centroid))
    return out


def buildings(rows: list[today.Outline], geography: dict) -> list[Building]:
    cores = np.array([(*place.spot(v["at"]), v["radius"]) for v in geography["villages"] if place.year(v["levels"][-1][0]) > 1900])
    out = []
    for row in rows:
        own = dice(row.name)
        # How far from the nearest old village, in its radii.
        away = float(np.min(np.hypot(cores[:, 0] - row.middle.x, cores[:, 1] - row.middle.y) / cores[:, 2]))
        first, most = (1935, 1978) if away < 1 else (1958, 1998) if away < 3 else (1968, 2008)
        year = started(row.tags, own) or int(own.triangular(first, most, 2024))
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    """Houses of mud brick under earth plaster, some painted or whitewashed, and halls under sheets of iron."""
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    if use in CHURCHES or use == "mosque":
        return Building(row.shape, "adobe", min(4 + area**0.5 * 0.1, 7), year, place.NOW, seed=seed, paved=False)
    if use in HALLS or area > 420:
        return roofed(Building(row.shape, "hall", rng.uniform(4, 6), year, place.NOW, seed=seed, paved=False), 0.2)
    levels = number(row.tags.get("building:levels"))
    height = levels * 3.2 if levels and levels < 5 else rng.uniform(2.8, 3.9)
    throw = rng.random() - (0.15 if year > 1990 else 0)
    kind = "painted" if throw < 0.12 else "adobe" if throw < 0.32 else "dusty" if throw < 0.42 else "mudbrick"
    return Building(row.shape, kind, height, year, place.NOW, seed=seed, paved=False)
