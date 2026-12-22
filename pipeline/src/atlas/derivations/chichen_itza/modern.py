"""Today's buildings around Chichen Itza: Pisté and the other villages, the hotels and the buildings for visitors.

Their outlines come from Overture Maps, joined and read as Baghdad's are (baghdad/modern.py), without the ruins, which
OpenStreetMap maps as buildings. Their years come from the growth of the built-up ground that satellites saw since 1975
(city/built.py). What stood already in 1975 gets a year between the first motor road of 1923 and then.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, number
from atlas.importers.osm import Feature

SOURCE_ID = "overture-chichen-itza-2026"
# The road from Mérida, and the smallest outline that is drawn, in square metres.
ROAD, LEAST = 1923, 16
# Up to this size, in square metres, an outline can be a house of poles and palm leaves, and so many of them are.
SMALL, THATCHED = 45, 0.45


def outlines(data_dir: Path, features: list[Feature], ruins: list, source: str = SOURCE_ID) -> list[today.Outline]:
    """Today's outlines, without those on a landmark's land or tagged as historic."""
    landmarks = shapely.STRtree(ruins)
    return [row for row in baghdad.outlines(data_dir, features, set(), source)
            if row.shape.area >= LEAST and not row.tags.get("historic") and not row.tags.get("ruins") and not len(landmarks.query(row.shape, predicate="intersects"))]


def buildings(rows: list[today.Outline], data_dir: Path) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        year = int(own.integers(ROAD, 1975)) if drawn <= 1975 else int(drawn)
        levels = number(row.tags.get("building:levels")) or 1
        height = min(levels, 4) * 3.0 + own.uniform(-0.2, 0.5)
        seed = int(own.integers(1, 32000))
        if row.shape.area < SMALL and own.random() < THATCHED:
            out.append(roofed(Building(row.shape, "kayabuki", own.uniform(2.3, 2.9), min(year, 2025), place.NOW, seed=seed), 1.1))
        else:
            out.append(Building(row.shape, "adobe", height, min(year, 2025), place.NOW, seed=seed))
    return out
