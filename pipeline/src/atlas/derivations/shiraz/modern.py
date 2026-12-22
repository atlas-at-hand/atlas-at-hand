"""Today's buildings of Shiraz, with the years they were built.

OpenStreetMap has nearly every house of the old city and of the quarters around it, and few elsewhere. So in the rest of the city houses are
laid out by rule on lots between today's streets, as Isfahan's are (isfahan/modern.py): as many as the built-up share of
each hectare that satellites saw, as high as its mean height. The year in which its built-up ground grew says which houses come first, and
the censuses how many stand by each year. Where the outlines of a hectare
cover a fair part of what satellites saw there, no house is added, since the gaps between them are yards.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.stats import rankdata
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import built, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline
from atlas.derivations.isfahan import modern

# Metres across a cell in which the outlines are counted, and the share of the built ground they must cover for the cell to count as mapped.
CELL, MAPPED = 100.0, 0.4
# The earthquake of 1853 left few houses of the old city standing.
QUAKE = 1854
# The share of today's houses outside the old city that stood by each year. It follows the censuses, from 170,659 people in 1956 to 1,565,572 in
# 2016, a little ahead of them, since more people once shared a house. Satellites saw nearly twice as much built ground in 1975 as the people
# of that year fit, because bare earth looks like roofs of mud. The years before 1956 are guesses.
GROWTH = ((1920, 0.0), (1938, 0.03), (1956, 0.1), (1966, 0.19), (1976, 0.32), (1986, 0.56), (1996, 0.7), (2006, 0.83), (2016, 0.97), (2025, 1.0))


def mapped(rows: list[Outline], data_dir: Path) -> BaseGeometry:
    """The ground whose houses OpenStreetMap has."""
    side = int(2 * place.HALF / CELL)
    area = np.zeros((side, side))
    at = np.array([[r.middle.x, r.middle.y] for r in rows])
    i, j = np.clip(((at + place.HALF) / CELL).astype(int), 0, side - 1).T
    np.add.at(area, (i, j), [r.shape.area for r in rows])
    own = np.argwhere(area > 0)
    x, y = (own.T + 0.5) * CELL - place.HALF
    seen = built.shares(data_dir, x, y)[:, -1]
    full = own[area[tuple(own.T)] > MAPPED * np.maximum(seen, 1500.0)]
    x0, y0 = full.T * CELL - place.HALF
    return shapely.union_all(shapely.box(x0, y0, x0 + CELL, y0 + CELL))


def buildings(features: list, rows: list[Outline], closed: BaseGeometry, data_dir: Path, geography: dict) -> list[Building]:
    """The mapped houses, and the made-up ones off `closed` ground, each with its year, height and look."""
    ground = shapely.union_all([modern.open_ground(features), closed, mapped(rows, data_dir), *(r.shape.buffer(1.5) for r in rows)])
    made = modern.made_up(modern.blocks(features, ground), data_dir, seed=1766)
    out = modern.dated(made, rows, data_dir, geography, seed=1853)
    old = place.area(geography["later"][0]["areas"][0])
    shapely.prepare(old)
    middles = shapely.centroid(np.array([b.shape for b in out]))
    inside = shapely.contains(old, middles)
    for b, drawn, here in zip(out, grown(np.array([b.start for b in out]), shapely.distance(old, middles)), inside.tolist(), strict=True):
        if not here:
            b.start = int(drawn)
        elif b.start < QUAKE:
            b.start = QUAKE + b.seed % 45
    return out


def grown(starts: np.ndarray, away: np.ndarray) -> np.ndarray:
    """A year for each house outside the old city, in the order of the years they were given and of their distance from it, as many by each year as GROWTH says."""
    out = np.array(starts)
    new = np.flatnonzero(away > 0)
    score = rankdata(starts[new]) * 0.35 + rankdata(away[new]) * 0.65
    years, shares = np.array(GROWTH).T
    out[new] = np.interp(rankdata(score, method="ordinal") / max(len(new), 1), shares, years).astype(int)
    return out
