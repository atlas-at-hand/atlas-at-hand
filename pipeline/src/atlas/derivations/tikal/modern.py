"""Today's buildings around Tikal: the camp, inns and museums among the ruins, and the villages at the southern edge.

Their outlines come from Overture Maps, joined and read as Baghdad's are (baghdad/modern.py), without the ruins that
OpenStreetMap maps as buildings. Their years come from the growth of the built-up ground that satellites saw since 1975
(city/built.py). In the national park nothing is older than the camp of 1956.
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

SOURCE_ID = "overture-tikal-2026"
# The first camp of the archaeologists, and the smallest outline that is drawn, in square metres.
CAMP, LEAST = 1956, 20


def outlines(data_dir: Path, features: list[Feature], ruins: list) -> list[today.Outline]:
    """Today's outlines, without those on a landmark's land or tagged as historic."""
    landmarks = shapely.STRtree(ruins)
    return [row for row in baghdad.outlines(data_dir, features, set(), SOURCE_ID)
            if row.shape.area >= LEAST and not row.tags.get("historic") and not row.tags.get("ruins") and not len(landmarks.query(row.shape, predicate="intersects"))]


def buildings(rows: list[today.Outline], data_dir: Path) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    out = []
    for row, drawn in zip(rows, seen.tolist(), strict=True):
        own = dice(row.name)
        levels = number(row.tags.get("building:levels")) or 1
        # One floor of blocks or boards under corrugated iron, or thatch over the cabins of the inns.
        thatch = row.tags["building"] == "cabin" or own.random() < 0.15
        height = min(levels, 4) * 2.9 + own.uniform(-0.2, 0.4)
        out.append(roofed(Building(row.shape, "kayabuki" if thatch else "jutaku", height, int(np.clip(drawn, CAMP, 2025)), place.NOW, seed=int(own.integers(1, 32000))),
                          0.9 if thatch else 0.45))
    return out
