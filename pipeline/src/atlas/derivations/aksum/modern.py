"""Today's buildings in and around Aksum, with the years they were built.

Their outlines come from Overture Maps, nearly all from a program of Google that drew them from pictures from above. Hardly any has a year,
and the satellite measurements of built-up ground that other cities use were not at hand, so the years are drawn by chance. The town had
about 20,000 people in the 1960s, 27,000 in 1994, 45,000 in 2007 and 67,000 in 2015, so most houses in the old quarters are given years in
the 20th century, those around them years from 1950 on, and those at the edge years since the 1990s.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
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

SOURCE_ID = "overture-aksum-2026"
# Smaller outlines are bushes, boulders and sheds.
SMALLEST = 13
# The earliest, the most common and the last year of a house, by the metres from the middle of the old town.
AGES = ((0, (1895, 1955, 2008)), (600, (1910, 1970, 2014)), (1100, (1950, 1996, 2020)), (1800, (1968, 2006, 2023)), (3200, (1978, 2012, 2025)), (4500, (1935, 2002, 2024)))
# Where more houses than this stand on a cell of 50 metres, the ground is town and not field.
CROWD = 2.0
# The middle of the old town, west of the church, in metres.
OLD = (-380.0, -160.0)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], ruins: BaseGeometry) -> list[today.Outline]:
    """Overture's outlines, without the ruins and stones that the programs took for houses."""
    path = raw_path(data_dir, city.lock(SOURCE_ID).get(overture.FILE).sha256)
    tags = {f.id: f.tags for f in features if "building" in f.tags}
    houses = [h for h in overture.read(path) if not h.underground]
    shapes = np.array(place.plane(shapely.GeometryCollection([h.shape for h in houses])).geoms)
    shapely.prepare(ruins)
    out = []
    for house, shape in zip(houses, shapes, strict=True):
        osm = (house.record or "").split("@")[0] if house.dataset == "OpenStreetMap" else ""
        middle = shape.centroid
        if osm in taken or max(abs(middle.x), abs(middle.y)) > place.HALF * 0.985 or ruins.contains(middle):
            continue
        for part, piece in enumerate(shapely.get_parts(shape)):
            outline = clean(piece, 0.3)
            if outline is not None and outline.area >= SMALLEST:
                out.append(today.Outline(f"{osm or house.id}.{part}", {"building": "yes", **tags.get(osm, {})}, outline, outline.centroid))
    return out


def drawn(x: float, y: float, rng: np.random.Generator) -> int:
    """A year by chance, the later the farther a house lies from the old town."""
    away = np.hypot(x - OLD[0], y - OLD[1])
    return int(rng.triangular(*(np.interp(away, [d for d, _ in AGES], [ages[i] for _, ages in AGES]) for i in range(3))))


def buildings(rows: list[today.Outline], geography: dict, seed: int = 1980) -> list[Building]:
    later = Growth(geography["later"], np.random.default_rng(seed), before=12)
    out = []
    for row in rows:
        own = dice(row.name)
        year = started(row.tags, own) or later.year(row.middle) or drawn(row.middle.x, row.middle.y, own)
        out.append(looks(row, year, own))
    return out


def looks(row: today.Outline, year: int, rng: np.random.Generator) -> Building:
    use, area = row.tags["building"], row.shape.area
    seed = int(rng.integers(1, 32000))

    def made(kind: str, height: float) -> Building:
        return Building(row.shape, kind, height, year, place.NOW, seed=seed, paved=False)

    if use in CHURCHES:
        return roofed(made("plastered", min(4 + area**0.5 * 0.12, 8)), 0.5)
    box = shapely.box(*row.shape.bounds)
    compact = min(1.0, 4 * np.pi * area / row.shape.length**2) > 0.7 and area / box.area > 0.55
    # Round houses under thatch were still built until about 1990, and later in villages only.
    if use == "hut" or (area < 45 and compact and rng.random() < np.interp(year, (1900, 1950, 1990, 2010), (0.6, 0.35, 0.12, 0.03))):
        return hut(row.middle.x, row.middle.y, float(np.sqrt(area / np.pi)), year, place.NOW, rng)
    levels = number(row.tags.get("building:levels"))
    away = np.hypot(row.middle.x - OLD[0], row.middle.y - OLD[1])
    # Blocks of concrete of some floors, mostly along the main roads of the town.
    if levels and levels > 1 or (180 < area < 900 and away < 3500 and year > 1985 and rng.random() < 0.3):
        return made("painted" if rng.random() < 0.6 else "dusty", 3.1 * min(levels or rng.integers(2, 5), 8))
    if use in HALLS or area > 450:
        return roofed(made("hall", rng.uniform(4, 6)), 0.2)
    # The old houses of the countryside: field stones under a flat roof of earth.
    if year < 1995 and away > 1200 and rng.random() < 0.45:
        return made("mudbrick", rng.uniform(2.5, 3.1))
    # Stone or blocks, bare or plastered, below a low roof of iron sheets.
    return roofed(made("stalinka" if rng.random() < 0.75 else "log", rng.uniform(2.6, 3.3)), 0.24)


def crowded(houses: list[Building], cell: float = 50.0) -> BaseGeometry:
    """The ground of today's town, where houses stand too close together for fields."""
    count = int(2 * place.HALF / cell)
    at = np.array([b.shape.centroid.coords[0] for b in houses])
    grid = np.histogram2d(at[:, 1], at[:, 0], bins=count, range=[[-place.HALF, place.HALF]] * 2)[0]
    rows, columns = np.nonzero(ndimage.uniform_filter(grid, 3) > CROWD)
    x, y = columns * cell - place.HALF, rows * cell - place.HALF
    return shapely.union_all(shapely.box(x, y, x + cell, y + cell)).buffer(cell * 0.6).buffer(-cell * 0.4)
