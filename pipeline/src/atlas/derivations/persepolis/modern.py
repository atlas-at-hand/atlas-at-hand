"""Today's houses of Marvdasht and the villages of the plain, with the years they were built.

OpenStreetMap has nearly every street and lane but only a part of the houses, as around Isfahan, so the rest are laid out on lots between the streets
by Isfahan's rules (isfahan/modern.py), as dense as satellites saw the built-up ground. Marvdasht began with the sugar factory of 1935 and had
hardly more than its workers' houses until about 1950. No house has a year on the map, so satellites and the distance from the first streets say
which came first, and how many stood in each year follows the city's population. Before 1970 most were of mud brick, and since then of brick and
concrete under flat roofs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from scipy.stats import rankdata
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.derivations.isfahan import modern as isfahan
from atlas.importers.osm import Feature

# The share of today's houses of Marvdasht that stood by each year. The factory opened in 1935, and censuses counted 123,858 people in 2006,
# 138,649 in 2011 and 148,858 in 2016. The years before are guesses.
GROWTH = ((1934, 0.0), (1950, 0.02), (1960, 0.07), (1970, 0.17), (1979, 0.32), (1990, 0.56), (2006, 0.82), (2016, 0.95), (2025, 1.0))
# The villages were built anew in brick, most often about the middle year.
VILLAGES = (1955, 1988, 2024)
MUD = 1970


def buildings(features: list[Feature], taken: set[str], closed: BaseGeometry, empty: BaseGeometry, data_dir: Path,
              geography: dict) -> list[Building]:
    """The mapped buildings, and between the streets houses laid out by rule where satellites saw built ground without any on the map.

    Nothing stands on `closed` ground, and none are laid out on `empty` ground."""
    rows = [r for r in today.outlines(features, taken) if not closed.contains(r.middle)]
    works = [place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon") and f.tags.get("landuse") == "industrial"]
    full = shapely.union_all([isfahan.open_ground(features), closed, empty, *works, *(r.shape.buffer(1.5) for r in rows)])
    made = isfahan.made_up(isfahan.blocks(features, full), data_dir, seed=1935, part=along_street)
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows] + [b.shape.centroid.coords[0] for b in made]).T
    names = [r.name for r in rows] + [f"made-{b.seed}-{i}" for i, b in enumerate(made)]
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(name).random() for name in names]))
    mean = built.heights(data_dir, x, y)
    inside = shapely.contains_xy(place.area(geography["marvdasht"]), x, y)
    core = shapely.union_all([place.area(a) for entry in geography["later"] for a in entry["areas"]])
    away = shapely.distance(core, shapely.points(x, y))
    years = np.zeros(len(x), int)
    score = rankdata(seen[inside]) * 0.35 + rankdata(away[inside]) * 0.65
    at, shares = np.array(GROWTH).T
    years[inside] = np.interp(rankdata(score, method="ordinal") / max(1, inside.sum()), shares, at).astype(int)
    out = []
    for i, name in enumerate(names):
        own = dice(name)
        shape, tags = (rows[i].shape, rows[i].tags) if i < len(rows) else (made[i - len(rows)].shape, {"building": "yes"})
        year = started(tags, own) or (int(years[i]) if inside[i] else int(own.triangular(*VILLAGES)))
        kind, height = looks(tags, shape.area, year, float(mean[i]), own)
        out.append(Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)), paved=bool(inside[i])))
    return out


def along_street(plot: shapely.Polygon) -> shapely.Polygon | None:
    """The northern part of a lot, cut in line with its own sides, for Marvdasht's streets run aslant."""
    box = list(shapely.minimum_rotated_rectangle(plot).exterior.coords)
    side = max(zip(box, box[1:], strict=False), key=lambda s: np.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
    angle = (np.degrees(np.arctan2(side[1][1] - side[0][1], side[1][0] - side[0][0])) + 45) % 90 - 45
    middle = plot.centroid
    straight = shapely.affinity.rotate(plot, -angle, origin=middle)
    x0, y0, x1, y1 = straight.bounds
    part = straight.intersection(shapely.box(x0 - 1, y1 - (y1 - y0) * isfahan.DEPTH, x1 + 1, y1 + 1))
    if part.geom_type != "Polygon" or part.area < 30:
        return None
    return clean(shapely.affinity.rotate(part, angle, origin=middle).buffer(-0.4, join_style="mitre"), 0.5)


def looks(tags: dict[str, str], area: float, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use = tags["building"]
    height = float(np.clip(round((usual or 4.0) * rng.uniform(0.8, 1.35) / 3.2), 1, 5)) * 3.2 + 0.6
    if area < 90:
        height = min(height, 7.0)
    if (levels := number(tags.get("building:levels"))) and levels < 40:
        height = levels * 3.2 + 0.6
    if (tagged := number(tags.get("height"))) and 2 < tagged < 200:
        height = tagged
    if use == "mosque":
        return "mosque", float(np.clip(height, 6, 10))
    if use in HALLS or area > 900:
        return "hall", float(np.clip(height, 4.5, 11))
    if year < MUD:
        return "mudbrick", min(height, 4.4)
    if height > 12:
        return "flats", height
    return ("dusty", "baghdadi", "mudbrick")[int(rng.choice(3, p=(0.55, 0.35, 0.1)))], height
