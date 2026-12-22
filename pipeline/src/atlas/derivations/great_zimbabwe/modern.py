"""Today's buildings around Great Zimbabwe, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs of Google and Microsoft drew from
pictures from above. Hardly any has a year, and in open country the satellites that measured built-up ground saw next to nothing of a
homestead, so most years are drawn by chance: from the 1950s on in the old reserves to the south, and mostly since 2000 in the
north, where large farms were divided among many small farmers. In a homestead stand round kitchens under thatch and rectangular
houses of brick under sheets of iron or asbestos cement, so a small outline that is as long as it is wide is drawn as a round hut.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations import city
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.derivations.great_zimbabwe.fabric import hut
from atlas.fetch import raw_path
from atlas.importers import overture
from atlas.importers.osm import Feature

SOURCE_ID = "overture-great-zimbabwe-2026"
# Smaller outlines are bushes, boulders and latrines.
SMALLEST = 13
# North of this many metres from the middle lay large farms until about 2000.
FARMS = 2500
# Whole plots that the map calls buildings: the council and a bar in Nemanwa.
SITES = {"w1206007810", "w1206008110"}


def outlines(data_dir: Path, features: list[Feature], taken: set[str], site: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the walls and boulders of the monument that the programs took for houses. Most are smaller than the
    36 square metres below which a shared reader for large cities (baghdad/modern.py) leaves them out, so they are read here."""
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    out = []
    for house, shape in zip(houses, shapes, strict=True):
        osm = (house.record or "").split("@")[0] if house.dataset == "OpenStreetMap" else ""
        middle = shape.centroid
        if osm in taken or osm in SITES or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985:
            continue
        for part, piece in enumerate(shapely.get_parts(shape)):
            outline = clean(piece, 0.3)
            if outline is not None:
                out.append(today.Outline(f"{osm or house.id}.{part}", {"building": "yes", **tags.get(osm, {})}, outline, outline.centroid))
    return kept(out, site)


def kept(rows: list[today.Outline], site: BaseGeometry) -> list[today.Outline]:
    return [r for r in rows if r.shape.area >= SMALLEST and not (site.contains(r.middle) and set(r.tags) <= {"building"})]


def buildings(rows: list[today.Outline], geography: dict, seed: int = 1980) -> list[Building]:
    later = Growth(geography["later"], np.random.default_rng(seed), before=15)
    out = []
    for row in rows:
        own = dice(row.name)
        drawn = own.triangular(1975, 2008, 2024) if row.middle.y > FARMS else own.triangular(1950, 2005, 2024)
        year = started(row.tags, own) or later.year(row.middle) or int(drawn)
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    seed = int(rng.integers(1, 32000))
    if use in CHURCHES:
        return roofed(Building(row.shape, "plastered", min(4 + area**0.5 * 0.12, 7), year, place.NOW, seed=seed, paved=False), 0.6)
    box = shapely.box(*row.shape.bounds)
    square = min(1.0, 4 * np.pi * area / row.shape.length**2) > 0.7 and area / box.area > 0.55
    if use in ("hut", "cabin") or (area < 32 and square and rng.random() < 0.6 and use in ("yes", "house")):
        return hut(row.middle.x, row.middle.y, float(np.sqrt(area / np.pi)), year, place.NOW, rng)
    if use in HALLS or area > 450:
        return roofed(Building(row.shape, "hall", rng.uniform(4, 6), year, place.NOW, seed=seed, paved=False), 0.2)
    levels = number(row.tags.get("building:levels"))
    height = levels * 3.0 if levels and levels < 6 else rng.uniform(2.5, 3.2)
    # Brick under lime or paint, or bare, below a low roof of sheets.
    kind = "whitewashed" if rng.random() < 0.35 else "plastered" if rng.random() < 0.6 else "farm"
    return roofed(Building(row.shape, kind, height, year, place.NOW, seed=seed, paved=False), 0.25)
