"""Today's buildings of Tunis and its suburbs, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that the programs of Microsoft and Google
drew from satellite pictures, with the pieces of one house joined and rows cut into lots (baghdad/modern.py). Hardly any
has a year or a height. Hand-drawn outlines of the growing city give the year of those inside them (`later` in
content/tunis/geography.yaml), and satellites that of the rest (city/built.py). Heights are the mean of the houses in
each hectare, seen from space.

In the medina the programs draw blobs where houses share their walls, so only the outlines with a name or a use stand
there, and the houses laid out by rule stand until today (fabric.py), as in Fez. In the ville nouvelle they draw a whole
block of flats as one outline, which is cut into the wings of the block around its court (fez/modern.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, lots, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.fez.modern import ragged
from atlas.importers.osm import Feature

SOURCE_ID = "overture-tunis-2026"
# Higher than this only with steel and lifts.
TOWER = 40
# Outlines without a name larger than this in the old villages are blocks of houses that share walls.
BLOCK = 900
# The French protectorate began in 1881 and ended in 1956.
PROTECTORATE = (1881, 1956)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], medina: BaseGeometry, old: BaseGeometry) -> list[today.Outline]:
    """Today's outlines, without the blobs of the medina and the largest ones of the old villages."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    shapely.prepare(medina)
    shapely.prepare(old)
    return [r for r in rows if not (set(r.tags) <= {"building"} and (medina.contains(r.middle) or (r.shape.area > BLOCK and old.contains(r.middle))))]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1881) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=40)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    ville = prep(shapely.union_all([place.area(points) for points in geography["ville"]]))
    villas = prep(shapely.union_all([place.area(points) for points in geography["villas"]]))
    poor = prep(shapely.union_all([place.area(points) for points in geography["crowded"]]))
    steps = lots.outlines(geography["later"])
    edges = [(year, shapely.contains_xy(shape, x, y), shapely.distance(shape.boundary, shapely.points(x, y))) for year, shape in steps]
    out = []
    for i, (row, drawn, usual) in enumerate(zip(rows, seen.tolist(), mean.tolist(), strict=True)):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(1750, 1900, 2010)) if own.random() > 0.3 else int(own.integers(1500, 1800))
        else:
            year = later.year(row.middle) or drawn
            year = ragged(year, [(step, inside[i], far[i]) for step, inside, far in edges], own)
            # Many houses of a quarter's first years made way for larger ones.
            if year < 1960 and own.random() < 0.25 and not ville.contains(row.middle):
                year = max(drawn, int(own.integers(1962, 2015)))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), old=in_old, ville=ville.contains(row.middle),
                             villas=villas.contains(row.middle), rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, old: bool, ville: bool, villas: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = float(np.clip(round((usual or 7) * rng.uniform(0.85, 1.4) / 3.2), 1, 14)) * 3.2 + 0.8
    if area < 60:
        height = min(height, 7.2)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if levels and levels < 60:
        height = levels * 3.2 + 0.8
    if tagged and 2 < tagged < 300:
        height = tagged
    if old and year < 1900:
        # The whitewashed courtyard houses of the medina and the old villages.
        return "adobe", float(np.clip(height, 4.2, 11))
    if year < PROTECTORATE[0]:
        return "adobe", min(height, 8)
    if ville and year < 1960:
        # The ville nouvelle of the protectorate: white blocks of four to six storeys with balconies and ornament, some
        # Art Nouveau and Art Deco, and arcades along the main avenues.
        return "khedival", float(np.clip(height, 10, 24))
    if height > TOWER and year > 1975:
        return ("glass" if rng.random() < 0.35 else "slab"), height
    if villas or (use in HOUSES and height < 9):
        # Villas in gardens, white under flat roofs, in La Marsa, Carthage and Sidi Bou Said, and in the newer suburbs.
        return ("villa" if rng.random() < 0.7 else "adobe"), min(height, 9.6)
    if crowded and year > 1960:
        # Houses of bare brick and concrete on small plots, built by their owners, many never plastered.
        return "dusty", min(height, 13.6)
    if year < 1960:
        return ("khedival" if rng.random() < 0.4 else "villa"), height
    # Blocks of flats of four to eight storeys, white or cream, with balconies.
    return ("polykatoikia" if rng.random() < 0.7 else "dusty"), height
