"""Today's buildings around Angkor, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs
drew from satellite pictures, with the pieces of one house joined and rows cut into lots (baghdad/modern.py). Hardly any
has a year or a height. Their years come from the growth of the built-up ground that satellites saw since 1975
(city/built.py), and their heights from the mean of each hectare. The halls of the Buddhist monasteries (wat) take a
year from their precinct, written in `wats` of the geography where it is known and drawn by rule where it is not.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-angkor-2026"
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly kitchens, granaries and sheds beside the houses.
FAR = ((0, 24), (4000, 36), (8000, 50), (10500, 64))
# The halls of a monastery are larger than this; smaller buildings in its grounds are the monks' houses.
HALL = 150
# The years of monasteries that the geography does not date.
WAT_YEARS = (1880, 1990)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], temples: list) -> list[today.Outline]:
    """Today's outlines, without the small ones far out, and without the parts of temples that OpenStreetMap maps as
    buildings, such as the galleries of Ta Prohm: those that touch a landmark's land or are tagged as historic or ruins."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    landmarks = shapely.STRtree(temples)
    out = []
    for row in rows:
        away = float(np.hypot(row.middle.x, row.middle.y))
        least = max(size for far, size in FAR if away >= far)
        old = row.tags.get("historic") or row.tags.get("building") == "ruins" or row.tags.get("tunnel") == "covered"
        if row.shape.area >= least and not old and not len(landmarks.query(row.shape, predicate="intersects")):
            out.append(row)
    return out


def precincts(features: list[Feature], geography: dict) -> list[tuple]:
    """The Buddhist monasteries whose halls take a year from them: those of the geography, and every one of OpenStreetMap
    with a year by rule."""
    out = [(place.area(w["area"]), place.year(w["year"])) for w in geography["wats"]]
    listed = prep(shapely.union_all([shape for shape, _ in out])) if out else None
    for f in features:
        if f.tags.get("amenity") != "place_of_worship" or f.tags.get("religion") != "buddhist" or not f.shape.geom_type.endswith("Polygon"):
            continue
        shape = shapely.make_valid(place.plane(f.shape))
        if shape.area < 1500 or (listed is not None and listed.contains(shape.centroid)) or f.tags.get("historic"):
            continue
        out.append((shape, int(dice(f.id).integers(*WAT_YEARS))))
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, features: list[Feature]) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    found = precincts(features, geography)
    member = np.full(len(rows), -1)
    if found:
        inside, which = shapely.STRtree([shape for shape, _ in found]).query(shapely.points(x, y), predicate="within")
        member[inside[::-1]] = which[::-1]
    town = prep(shapely.union_all([place.area(points) for points in geography["town"][-1]["areas"]]))
    out = []
    for row, drawn, usual, at in zip(rows, seen.tolist(), mean.tolist(), member.tolist(), strict=True):
        own = dice(row.name)
        if at >= 0 and row.shape.area >= HALL:
            year = found[at][1]
            height = float(np.clip(number(row.tags.get("height")) or own.uniform(9, 16), 6, 24))
            first = started(row.tags, own) or year + int(own.integers(0, 50))
            out.append(roofed(Building(row.shape, "wat", height, first, place.NOW, seed=int(own.integers(1, 32000))), 0.95))
            continue
        kind, height, pitch = looks(row, float(usual), own, town.contains(row.middle))
        year = started(row.tags, own) or int(drawn)
        if height > 25:
            # Few buildings higher than a few floors are older than the hotels of the 1990s.
            year = max(year, int(own.triangular(1995, 2008, 2024)))
        b = Building(row.shape, kind, height, min(year, 2025), place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(b, pitch) if pitch else b)
    return out


def looks(row: today.Outline, usual: float, rng: np.random.Generator, town: bool) -> tuple[str, float, float]:
    """A kind, a height and the pitch of a roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    height = float(np.clip(round((usual or 5) * rng.uniform(0.75, 1.3) / 3.3), 1, 12)) * 3.3 + 0.6
    if levels and levels < 40:
        height = levels * 3.3 + 0.8
    if tagged and 2 < tagged < 200:
        height = tagged
    if use in HALLS or (area > 1500 and height < 14):
        return "hall", min(height, rng.uniform(6, 11)), 0.0
    if not town and area < 160 and height < 9:
        # A house of wood on posts, or of concrete below and wood above, under corrugated iron or tiles.
        return ("mokuzo" if rng.random() < 0.7 else "jutaku"), min(height, rng.uniform(4.5, 7.0)), 0.55
    if use in HOUSES or (area < 200 and height < 10):
        return "jutaku", min(height, rng.uniform(5, 8.5)), 0.5 if rng.random() < 0.6 else 0.0
    if height > 14 and area > 400:
        # Hotels and blocks of flats, most of them white or cream.
        return ("polykatoikia" if rng.random() < 0.6 else "flats"), height, 0.0
    if area < 600:
        # Shophouses of two to four floors.
        return "plastered", min(max(height, 7), 14), 0.0
    return "flats", height, 0.4 if rng.random() < 0.5 else 0.0

