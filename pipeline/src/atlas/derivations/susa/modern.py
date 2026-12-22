"""Today's houses of Shush and the villages around, with the years they were built.

OpenStreetMap has nearly every street and lane but only a few hundred houses, and neither Overture Maps nor Microsoft's outlines cover
this part of Iran, as around Isfahan. So the rest are laid out on lots between the streets by Isfahan's rules (isfahan/modern.py), as
dense as satellites saw the built-up ground, and look as those of Marvdasht (persepolis/modern.py). No house has a year on the map.
About 1900 only the tomb of Daniel, a shrine and the castle of the archaeologists stood here. Satellites and the distance from the tomb
and the first streets say which house came first, and how many stood in each year follows the growth of the population.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.stats import rankdata
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import dice, started
from atlas.derivations.isfahan import modern as isfahan
from atlas.derivations.persepolis.modern import along_street, looks
from atlas.importers.osm import Feature

# The share of today's houses of Shush that stood by each year. About 5,000 people lived here about 1950, and censuses counted 53,897 in
# 2006, 59,161 in 2011 and 77,148 in 2016. The years between are guesses. The village by the tomb before 1960 is in fabric.py too.
GROWTH = ((1905, 0.0), (1930, 0.01), (1950, 0.035), (1963, 0.09), (1976, 0.24), (1986, 0.4), (1996, 0.6), (2006, 0.78), (2016, 0.95), (2025, 1.0))
# The villages were built anew in brick, most often about the middle year.
VILLAGES = (1960, 1992, 2024)


def buildings(features: list[Feature], taken: set[str], closed: BaseGeometry, data_dir: Path, geography: dict) -> list[Building]:
    """The mapped buildings, and between the streets houses laid out by rule where satellites saw built ground without any on the map.

    Nothing stands on `closed` ground."""
    rows = [r for r in today.outlines(features, taken) if not closed.contains(r.middle)]
    works = [place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon") and f.tags.get("landuse") == "industrial"]
    full = shapely.union_all([isfahan.open_ground(features), closed, *works, *(r.shape.buffer(1.5) for r in rows)])
    made = isfahan.made_up(isfahan.blocks(features, full), data_dir, seed=1901, part=along_street)
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows] + [b.shape.centroid.coords[0] for b in made]).T
    names = [r.name for r in rows] + [f"made-{b.seed}-{i}" for i, b in enumerate(made)]
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(name).random() for name in names]))
    mean = built.heights(data_dir, x, y)
    inside = shapely.contains_xy(place.area(geography["shush"]), x, y)
    core = shapely.union_all([place.area(a) for a in geography["first_streets"]])
    years = np.zeros(len(x), int)
    years[inside] = grown(seen[inside], shapely.distance(core, shapely.points(x[inside], y[inside])))
    out = []
    for i, name in enumerate(names):
        own = dice(name)
        shape, tags = (rows[i].shape, rows[i].tags) if i < len(rows) else (made[i - len(rows)].shape, {"building": "yes"})
        year = started(tags, own) or (int(years[i]) if inside[i] else int(own.triangular(*VILLAGES)))
        kind, height = looks(tags, shape.area, year, float(mean[i]), own)
        out.append(Building(shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)), paved=bool(inside[i])))
    return out


def grown(seen: np.ndarray, away: np.ndarray) -> np.ndarray:
    """The year of each house of the town: in the order of the year satellites saw its hectare built up and of its distance from the first streets."""
    at, shares = np.array(GROWTH).T
    score = rankdata(seen) * 0.35 + rankdata(away) * 0.65
    return np.interp(rankdata(score, method="ordinal") / max(1, len(seen)), shares, at).astype(int)
