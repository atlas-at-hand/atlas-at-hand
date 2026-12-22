"""Today's houses of Herat, with the years they were built.

OpenStreetMap has the outlines of nearly all of them, so none is laid out by rule. Hardly any has a year or a height. In the
old city and the first new town hand-drawn outlines give the year. Elsewhere satellites saw most of the ground built on in 1975 already,
which cannot be right for a city that has grown almost fivefold since 1979, as mud brick looks like the bare earth around it. So they only help
to say which houses came first, as does the way to the town and the villages, and how many stood in each year follows the
population. Heights are the mean of the houses in each hectare, seen from space. The west of the old city lay empty after 1983, so most of what stands there came later.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from scipy.stats import rankdata

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.importers.osm import Feature

# Most houses of the old city came between the first and the last of these years, most often about the middle one. Of the rest, a
# guess, some are from before the wall fell. The old city had been half empty since the siege of 1838.
REBUILT, KEPT, OLD = (1940, 1995, 2022), 0.22, (1860, 1935)
# The west of the old city was bombed and left in this year. This share of the houses there was lost, and came back between these years.
BOMBED, LOST, BACK = 1983, 0.75, (1993, 2014)
# The share of today's houses outside the hand-drawn outlines that stood by each year, from the city's population: about 140,000 in
# 1979, 494,000 in the 2010s and 673,000 today. The years before 1979 are guesses.
GROWTH = ((1930, 0.0), (1950, 0.06), (1965, 0.14), (1979, 0.24), (1992, 0.33), (2001, 0.45), (2013, 0.76), (2025, 1.0))
# A house smaller than this, in square metres, has no more than two floors.
SMALL = 90
# From this height on a building has a frame of concrete, and many have fronts of glass.
TALL = 13.0


def mapped(features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return today.outlines(features, taken)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1950) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = order(x, y, seen, geography)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old, west = place.area(geography["later"][0]["areas"][0]), place.area(next(t["area"] for t in geography["towns"] if t["name"].startswith("West")))
    shapely.prepare([old, west])
    out = []
    for row, drawn, usual in zip(rows, first.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(*OLD))
        else:
            year = later.year(row.middle) or drawn
        kind, height = looks(row, year, usual, own)
        house = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if year < BOMBED + 10 and west.contains(row.middle) and own.random() < LOST:
            if year < BOMBED:
                out.append(replace(house, end=BOMBED + int(own.integers(0, 3))))
            year = int(own.integers(*BACK))
            house = replace(house, start=year, kind=looks(row, year, usual, own)[0])
        out.append(house)
    return out


def order(x: np.ndarray, y: np.ndarray, seen: np.ndarray, geography: dict) -> np.ndarray:
    """A year for each house: first those that satellites saw early and that lie near the town of 1965 or a village, as many by each year as GROWTH says."""
    town = shapely.union_all([place.area(a) for a in geography["later"][-1]["areas"]])
    villages = [(*place.spot(v["at"]), v["radius"]) for v in geography["villages"]]
    away = np.min([shapely.distance(town, shapely.points(x, y)), *(np.hypot(x - vx, y - vy) - radius * 0.7 for vx, vy, radius in villages)], axis=0)

    # Equal values share a rank, so that the order of the map's numbers says nothing.
    score = rankdata(seen) * 0.4 + rankdata(np.maximum(away, 0)) * 0.6
    years, shares = np.array(GROWTH).T
    return np.interp(rankdata(score, method="ordinal") / len(score), shares, years).astype(int)


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare. Roofs are flat, or low vaults behind a parapet."""
    use, area = row.tags["building"], row.shape.area
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 4.5) * rng.uniform(0.8, 1.35) / 3.2), 1, 8)) * 3.2 + 0.7
    if area < SMALL:
        height = min(height, 7.1)
    if (levels := number(row.tags.get("building:levels"))) and levels < 40:
        height = levels * 3.2 + 0.7
    if (tagged := number(row.tags.get("height"))) and 2 < tagged < 200:
        height = tagged
    if use in HALLS or (area > 1500 and height < 8):
        return "hall", float(np.clip(height, 5, 11))
    if year < 1945:
        # Houses of mud brick around a yard under flat roofs or low vaults, of one or two floors.
        return "mudbrick", min(height, 7.1)
    if height >= TALL and year > 1990:
        return ("glass" if rng.random() < 0.3 else "flats"), height
    if year < 1975:
        return ("mudbrick" if rng.random() < 0.6 else "baghdadi"), min(height, 7.1)
    # Brick, plaster and concrete frames in the town, and still much mud brick in the villages.
    return ("dusty", "baghdadi", "mudbrick")[int(rng.choice(3, p=(0.4, 0.3, 0.3)))] if height < 8 else ("dusty" if rng.random() < 0.6 else "flats"), height


