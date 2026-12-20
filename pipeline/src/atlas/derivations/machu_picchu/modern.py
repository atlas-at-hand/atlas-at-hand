"""Today's buildings around Machu Picchu: Aguas Calientes, Santa Teresa and the farms of the valleys, from OpenStreetMap.

None has a year or a height. Their years come from the growth of the built-up ground that satellites saw since 1975
(city/built.py), and not before the year their town began (`towns` in content/machu_picchu/geography.yaml). In a town
older than built.FIRST, the houses that stood by 1975 take a year between its beginning and 1975 by chance instead. Heights are the
mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import dice, started
from atlas.derivations.cusco.modern import looks
from atlas.importers import ghsl_built
from atlas.importers.osm import Feature

# Corrugated iron and concrete slabs, with low pitched roofs on some of the older houses.
PITCH = 0.35
# The first year in which satellites saw the built-up ground.
EPOCH = ghsl_built.EPOCHS[0]


def buildings(features: list[Feature], data_dir: Path, geography: dict, inca: BaseGeometry, taken: set[str]) -> list[Building]:
    rows = [r for r in today.outlines(features, taken) if not inca.contains(r.middle)]
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    towns = [(place.area(t["area"]), place.year(t["from"])) for t in geography["towns"]]
    out = []
    for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        first = next((year for shape, year in towns if shape.contains(row.middle)), built.FIRST)
        if first < built.FIRST and drawn < EPOCH:
            drawn = first + int(own.random() * (EPOCH - first))
        year = min(max(started(row.tags, own) or drawn, first), place.NOW)
        kind, height = looks(row, year, usual, old=False, rng=own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if year < 1970 and own.random() < 0.5:
            building = roofed(building, PITCH)
        out.append(building)
    return out

