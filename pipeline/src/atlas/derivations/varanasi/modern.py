"""Today's buildings of Varanasi, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the old city and the quarters before 1965 hand-drawn outlines give
the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.agra.modern import Growth, looks
from atlas.derivations.cairo import modern as cairo
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import dice, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-varanasi-2026"
# In the old city most houses of today came after the first of these years and before the last.
REBUILT = (1860, 1955, 2005)
# One old house in so many still stands, and more of them near the river.
KEPT, KEPT_RIVERSIDE = 0.12, 0.35
# Square metres. Larger buildings of the old city are not among the old houses that still stand.
OLDEST = 900
# Metres. The houses near the river are as tall as they were two centuries ago.
RIVERSIDE, TALL = 420.0, (10.0, 18.0)

# No ordinary house taller than this many metres is older than this year.
TOWER, LIFTS = 20.0, 1975


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    """Overture's outlines, without those that OpenStreetMap has turned into building sites."""
    sites = {f.id for f in features if f.tags.get("landuse") == "construction" and "building" not in f.tags}
    return cairo.outlines(data_dir, features, taken | sites, SOURCE_ID)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, roads, river, seed: int = 1862) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], roads, np.random.default_rng(seed))
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    lines = prep(shapely.union_all([place.area(points) for points in geography["bungalows"]]))
    riverside = prep(river.buffer(RIVERSIDE))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old, near = dice(row.name), old.contains(row.middle), riverside.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            kept = own.random() <= (KEPT_RIVERSIDE if near else KEPT) and row.shape.area < OLDEST
            year = int(own.integers(1735, 1860)) if kept else int(own.triangular(*REBUILT))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for higher ones, except the bungalows in their compounds.
            if year < 1950 and own.random() < 0.4 and not lines.contains(row.middle):
                year = max(drawn, int(own.integers(1955, 2010)))
        kind, height = looks(row, year, usual, bungalow=lines.contains(row.middle), rng=own)
        if in_old and near and row.shape.area >= 50 and height < TALL[0]:
            height = float(own.uniform(*TALL))
        if height > TOWER and year < LIFTS:
            year = max(int(drawn), int(own.integers(LIFTS, 2015)))
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out
