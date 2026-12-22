"""The lesser temples of Ayutthaya, whole until 1767 and in ruins since, from the outlines OpenStreetMap draws of their remains.

OpenStreetMap maps hundreds of ruined halls, stupas and towers on and around the island as buildings tagged
`historic=ruins`. Each becomes a building that stood from its temple's year until the city fell, and a low ruin of brick
after it. A long outline was a hall (`wat`): whitewashed brick under a steep roof of glazed tiles. A short one was a stupa
or a tower: a whitewashed foot under a tall point (`stupa`), which falls to a broken brick stump (`ruin`). The temples of
`temples` in the geography give their year to the ruins inside them; elsewhere a year is drawn between `FOUNDED`.
The great temples are landmarks of their own, which these give way to.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import HIP, Building, clean, roofed
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.today import dice
from atlas.importers.osm import Feature

FALL = 1767
# Most temples of the island were founded in these years, more of them in the 16th and 17th centuries.
FOUNDED = (1360, 1500, 1740)
# An outline longer than this many times its width was a hall, and smaller than this many square metres was a scrap.
LONG, SCRAP = 1.6, 12.0
# Metres: a square ruin wider than this is a platform, and no stump of a stupa stands higher than this.
PLATFORM, STUMP = 20.0, 12.0


def ruined(feature: Feature) -> bool:
    tags = feature.tags
    return "building" in tags and (tags.get("historic") in ("ruins", "archaeological_site") or tags.get("ruins") == "yes" or tags.get("building") == "ruins")


def ruins(features: list[Feature], geography: dict, taken: set[str]) -> list[Building]:
    """Every ruin of OpenStreetMap but the landmarks', whole before the fall and broken after it."""
    precincts = [(place.area(t["area"]), place.year(t["year"])) for t in geography["temples"] if "area" in t]
    tree = shapely.STRtree([shape for shape, _ in precincts]) if precincts else None
    out = []
    seen = set()
    for f in features:
        if f.id in taken or f.id in seen or not f.shape.geom_type.endswith("Polygon") or not ruined(f):
            continue
        seen.add(f.id)
        for part, piece in enumerate(place.polygons(place.plane(f.shape))):
            outline = clean(piece, 0.4)
            if outline is None or outline.area < SCRAP or max(abs(outline.centroid.x), abs(outline.centroid.y)) > place.HALF * 0.98:
                continue
            rng = dice(f"{f.id}.{part}")
            year = None
            if tree is not None:
                hits = tree.query(outline.centroid, predicate="within")
                if len(hits):
                    year = precincts[int(hits[0])][1]
            start = (year if year is not None else int(rng.triangular(*FOUNDED))) + int(rng.integers(0, 40))
            if start >= FALL:
                start = FALL - int(rng.integers(5, 30))
            out += _temple(outline, start, rng)
    return out


def _temple(shape: shapely.Polygon, start: int, rng: np.random.Generator, fall: int = FALL) -> list[Building]:
    """A hall or a stupa on its outline, whole until the year `fall` and what is left of it after."""
    corners = box_around(shape)
    sides = sorted([float(np.hypot(*(corners[1] - corners[0]))), float(np.hypot(*(corners[2] - corners[1])))])
    seed = int(rng.integers(1, 32000))
    if sides[1] > LONG * sides[0] and shape.area > 40:
        # A hall: whitewashed walls under a steep roof, then low walls and the stumps of its pillars.
        hall = roofed(Building(shape, "wat", float(np.clip(sides[0] * 0.55, 6, 14)), start, fall, seed=seed, paved=False), 0.95)
        stump = Building(shape, "ruin", float(rng.uniform(1.2, 3.0)), fall, place.NOW, seed=seed, paved=False)
        return [hall, stump]
    # A stupa or a tower on a square foot, about twice as high as it is wide, which the fire and the brick robbers left
    # as a stump of a third to two thirds of its height.
    box = shapely.geometry.polygon.orient(shapely.Polygon(corners))
    side = sides[0]
    if side > PLATFORM:
        # Too wide for a lesser stupa: the brick platform of a hall or a great stupa, as low as it is today.
        return [Building(box, "ruin", float(rng.uniform(1.5, 3.0)), start, place.NOW, seed=seed, paved=False)]
    foot = float(np.clip(side * 0.25, 1.5, 6))
    high = side * float(rng.uniform(1.4, 2.0))
    whole = Building(box, "stupa", foot, start, fall, roof=HIP, inset=side / 2 * 0.97, rise=high, seed=seed, paved=False)
    left = min(high * float(rng.uniform(0.3, 0.65)), STUMP)
    broken = Building(box, "ruin", foot, fall, place.NOW, roof=HIP, inset=side / 2 * 0.97, rise=left, seed=seed, paved=False)
    return [whole, broken]


def area(features: list[Feature]) -> BaseGeometry:
    """The ground of every ruin, which today's houses leave alone."""
    return shapely.union_all([place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon") and ruined(f)])
