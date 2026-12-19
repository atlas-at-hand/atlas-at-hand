"""Today's buildings of Fez, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from
satellite pictures, with the pieces of one house joined and rows cut into lots (baghdad/modern.py). Hardly any has a
year or a height. In the medina and the quarters of the protectorate, hand-drawn outlines give the year, and elsewhere
satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.

In the walled medina the programs draw blobs a few metres apart where houses share their walls, so only the outlines
with a name or a use stand there, and the houses laid out by rule stand until today (fabric.py). In the ville nouvelle
they draw a whole block of flats as one outline, which is cut into the wings of the block around its court.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, lots, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import Growth, halves
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-fez-2026"
# In the medina most houses of today came after the first of these years and before the last.
REBUILT = (1850, 1920, 2005)
# One old house in so many is older than 1850.
KEPT = 0.3
# Higher than this only with steel and lifts.
TOWER = 40
# In the medina the programs make one outline of a whole block of houses that share walls. Larger ones without a name
# are left out there, so that the old houses laid out by rule stay.
BLOCK = 900
# Metres from the edge of a hand-drawn outline of the city within which houses may come before or after its year.
FRAY = 320.0
# Outlines of the ville nouvelle larger than this are blocks of flats, cut into wings this deep and about this long.
FLATS, WING, LENGTH = 1500.0, 12.0, 26.0


def outlines(data_dir: Path, features: list[Feature], taken: set[str], old: BaseGeometry, medina: BaseGeometry,
             source_id: str = SOURCE_ID) -> list[today.Outline]:
    """Today's outlines of Overture Maps, less the blocks of houses inside the walls. Marrakesh takes them from its own file."""
    rows = baghdad.outlines(data_dir, features, taken, source_id)
    shapely.prepare(old)
    shapely.prepare(medina)
    return [r for r in rows if not (set(r.tags) <= {"building"} and (medina.contains(r.middle) or (r.shape.area > BLOCK and old.contains(r.middle))))]


def wings(rows: list[today.Outline], area: BaseGeometry) -> list[today.Outline]:
    """The large outlines without a name or use inside `area` cut into the wings of a block of flats around its court."""
    shapely.prepare(area)
    out = []
    for row in rows:
        if row.shape.area <= FLATS or not set(row.tags) <= {"building"} or not area.contains(row.middle):
            out.append(row)
            continue
        ring = row.shape.difference(row.shape.buffer(-WING, join_style="mitre"))
        pieces = [clean(p, 0.5) for part in place.polygons(ring) for p in halves(part, WING * LENGTH, 0.0, dice(row.name))]
        out += [today.Outline(f"{row.name}-{i}", row.tags, p, p.representative_point()) for i, p in enumerate(q for q in pieces if q is not None and q.area > 60)]
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1916) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    mellah = prep(shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "mellah"]))
    poor = prep(shapely.union_all([place.area(points) for points in geography["crowded"]]))
    # How far each house lies inside or outside the edge of each hand-drawn outline of the growing city.
    steps = lots.outlines(geography["later"])
    edges = [(year, shapely.contains_xy(shape, x, y), shapely.distance(shape.boundary, shapely.points(x, y))) for year, shape in steps]
    out = []
    for i, (row, drawn, usual) in enumerate(zip(rows, seen.tolist(), mean.tolist(), strict=True)):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(1600, 1850))
        else:
            year = later.year(row.middle) or drawn
            year = ragged(year, [(step, inside[i], far[i]) for step, inside, far in edges], own)
            # Many houses of the first years of a quarter made way for larger ones.
            if year < 1960 and own.random() < 0.3:
                year = max(drawn, int(own.integers(1962, 2012)))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), old=in_old, jewish=mellah.contains(row.middle), rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def ragged(year: int, edges: list[tuple[int, bool, float]], rng: np.random.Generator) -> int:
    """The year of a house near the edge of a hand-drawn outline of the city, so that the edge is not a line.

    The city did not stop at a line, so some houses inside it near its edge come later than the outline's year, and some
    outside it come earlier. Fewer the further they lie from it.
    """
    for step, inside, far in edges:
        chance = 0.55 * (1 - far / FRAY)
        if far < FRAY and rng.random() < chance:
            return max(year, step + int(rng.integers(3, 20))) if inside else min(year, step - int(rng.integers(0, 15)))
    return year


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, old: bool, jewish: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.85, 1.45) / 3.2), 1, 14)) * 3.2 + 0.8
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
    if old and year < 1960:
        # Courtyard houses of the medina, plastered and whitewashed, and in the Mellah with balconies on the street.
        if jewish:
            return ("bayed" if rng.random() < 0.75 else "adobe"), float(np.clip(height, 7.2, 13.6))
        return ("adobe" if rng.random() < 0.7 else "mudbrick"), float(np.clip(height, 6.4, 13.6))
    if year < 1920:
        return "mudbrick", min(height, 7.2)
    if height > TOWER and year > 1975:
        return ("glass" if rng.random() < 0.3 else "slab"), height
    if crowded and year > 1960:
        # Houses of bare concrete and cinder block on small plots, built by their owners, many never plastered.
        return "dusty", min(height, 13.6)
    if year < 1960:
        # The ville nouvelle of the protectorate: white houses and flats with balconies and flat roofs.
        return ("khedival" if rng.random() < 0.55 else "villa"), height
    if use in HOUSES and height < 9:
        return "villa", height
    # Blocks of flats of four to six storeys, white or cream, with balconies.
    return ("polykatoikia" if rng.random() < 0.65 else "dusty"), height
