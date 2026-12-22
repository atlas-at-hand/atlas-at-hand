"""Today's buildings of Delphi, Arachova, Amfissa, Itea, Galaxidi and the villages, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures, with the
pieces of one house joined (baghdad/modern.py). Hardly any has a year. In the old middles of the towns (`cores`) a share of them is from
before 1935, around these hand-drawn outlines say when the ground was reached, and elsewhere satellites do (city/built.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.derivations.mycenae.modern import sites
from atlas.importers.osm import Feature

SOURCE_ID = "overture-delphi-2026"
PITCH = 0.4
# The middles of Amfissa and Itea, around which blocks of flats stand, and how far they reach.
MIDDLES, REACH = ((-8020, 7420), (-3800, -3020)), 1000
# Outside the towns outlines lose the corners that do not show, and sheds are left out: tolerance and smallest area.
PLAIN, SHED = 1.2, 50
# The lanes of today that today.ways leaves out, with their widths.
LANES = {"residential": 5.0, "unclassified": 5.0, "living_street": 4.4, "pedestrian": 4.0}


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    shut = sites(geography)
    grown = prep(shapely.union_all([place.area(a) for e in geography["later"] for a in e["areas"]]))
    out = []
    for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID):
        if shut.contains(r.middle):
            continue
        if grown.contains(r.middle) or r.tags["building"] in CHURCHES:
            out.append(r)
        elif (shape := clean(r.shape, PLAIN)) is not None and shape.area >= SHED:
            out.append(today.Outline(r.name, r.tags, shape, r.middle))
    return out


def nearness(at: shapely.Point) -> float:
    """1 in the middle of Amfissa or Itea, 0 from REACH metres away on."""
    return max(max(1 - np.hypot(at.x - x, at.y - y) / REACH for x, y in MIDDLES), 0.0)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1892) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    later = Growth(geography["later"], np.random.default_rng(seed), before=15)
    cores = [(prep(place.area(c["area"])), c["from"], c["to"], c["share"]) for c in geography["cores"]]
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own, area = dice(row.name), row.shape.area
        known, reached = started(row.tags, own), later.year(row.middle)
        core = next((c for c in cores if c[0].contains(row.middle)), None)
        if known:
            year = known
        elif core and own.random() < core[3]:
            year = int(own.integers(core[1], core[2]))
        elif reached is not None and own.random() < 0.15 and area < 300:
            year = max(reached, 1830) + int(own.integers(0, 40))
        elif reached is not None:
            year = max(int(own.triangular(1950, 1972, 2004)), reached)
        else:
            year = drawn
        out.append(looks(row, year, nearness(row.middle), core is not None, own))
    return out


def looks(row: today.Outline, year: int, near: float, old: bool, rng: np.random.Generator) -> Building:
    use, area, seed = row.tags["building"], row.shape.area, int(rng.integers(1, 32000))
    levels = number(row.tags.get("building:levels")) or 0
    levels = levels if levels <= 8 else 0
    if use in CHURCHES:
        return roofed(Building(row.shape, "church", min(4 + area**0.5 * 0.3, 12), year, place.NOW, seed=seed), PITCH)
    if use in SMALL or area < 34:
        return Building(row.shape, "farm", rng.uniform(2.4, 3.2), year, place.NOW, seed=seed, paved=False)
    if use in HALLS or (area > 700 and use not in ("apartments", "residential", "hotel") and not old):
        return roofed(Building(row.shape, "farm" if near == 0 else "hall", levels * 3.2 + 0.9 if levels else rng.uniform(4.5, 7.5), year, place.NOW, seed=seed, paved=near > 0), 0.2)
    if year < 1936:
        floors = levels or rng.choice([1, 2, 2, 3] if old else [1, 1, 2])
        return roofed(Building(row.shape, "neoclassical" if near > 0 or row.middle.y < -8500 else "medieval", floors * 3.4 + 0.6, year, place.NOW, seed=seed), PITCH)
    if near > 0 and rng.random() < 0.25 + near:
        return Building(row.shape, "polykatoikia", 3.2 * (levels or max(2, round(1.6 + 2 * near + rng.normal(0, 0.7)))) + 0.9, year, place.NOW, seed=seed)
    height = 3.2 * (levels or (1 if rng.random() < (0.3 if old else 0.5) else 2)) + 0.6
    own = Building(row.shape, "plastered" if rng.random() < 0.6 else "villa", height, year, place.NOW, seed=seed, paved=old)
    return roofed(own, PITCH) if rng.random() < 0.85 else own


def lanes(features: list[Feature], tree: cKDTree, starts: np.ndarray, shut) -> list[dict]:
    """The lanes of today's towns and villages, each from the years of the houses along it, as today.ways does for the larger roads.

    None is drawn on `shut` ground: the sea, and the excavations, where they are paths for visitors.
    """
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple, list] = {}
    for f in features:
        width = LANES.get(f.tags.get("highway"))
        if width is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel"):
            continue
        for piece in shapely.get_parts(place.plane(f.shape).intersection(window).difference(shut)):
            if piece.geom_type != "LineString" or piece.length < 8:
                continue
            middle = piece.interpolate(0.5, normalized=True)
            far, near = tree.query([middle.x, middle.y], k=12)
            year = int(np.clip(np.quantile(starts[near], 0.2) // 10 * 10, 1840, 2000)) if np.median(far) < 150 else 1970
            groups.setdefault((year, width, "earth" if f.tags.get("surface") in ("unpaved", "gravel", "dirt", "ground") else "asphalt"), []).append(piece)
    out = []
    for (year, width, surface), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            points = np.array(piece.simplify(1.5).coords)
            # Before tar came the same lanes were earth.
            if surface == "asphalt" and year < 1930:
                out.append({"from": year, "to": 1940, "width": 4.0, "surface": "earth", "points": np.round(points, 1).tolist()})
            out.append({"from": max(year, 1940) if surface == "asphalt" else year, "to": place.NOW, "width": width, "surface": surface, "points": np.round(points, 1).tolist()})
    return out
