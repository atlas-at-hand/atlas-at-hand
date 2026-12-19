"""Today's buildings of Lahore, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that computers drew from satellite
pictures. Hardly any has a year or a height. In the walled city and the quarters drawn in content/lahore/geography.yaml
the hand-drawn outlines give the year, and elsewhere satellites (city/built.py). Heights are the mean of the houses in
each hectare, seen from space. The kinds and heights follow Delhi's (delhi/modern.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.cairo import modern as cairo
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import dice, started
from atlas.derivations.delhi.modern import KEPT, OLDEST, looks
from atlas.importers.osm import Feature

SOURCE_ID = "overture-lahore-2026"
# In the walled city most houses of today came after the first of these years and before the last.
REBUILT = (1870, 1950, 2010)


def outlines(data_dir: Path, features: list[Feature], taken: set[str]) -> list[today.Outline]:
    """Overture's outlines, without those that OpenStreetMap has since turned into building sites."""
    sites = {f.id for f in features if f.tags.get("landuse") == "construction" and "building" not in f.tags}
    return cairo.outlines(data_dir, features, taken | sites, SOURCE_ID)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1849) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    gardens = prep(shapely.union_all([place.area(points) for points in geography["bungalows"]]))
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        bungalow = gardens.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            # Only houses are this old. The large halls of the walled city came later.
            kept = own.random() <= KEPT and row.shape.area < OLDEST
            year = int(own.integers(1800, 1849)) if kept else int(own.triangular(*REBUILT))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1950 and own.random() < 0.4 and not bungalow:
                year = max(drawn, int(own.integers(1955, 2010)))
        kind, height = looks(row, year, usual, bungalow=bungalow, rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out
