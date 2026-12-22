"""Today's houses of Bayramaly and the villages around old Merv, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py), because OpenStreetMap has fewer than 700 of
them. The Russian town and its size in the middle of the 20th century are drawn by hand (`later` in
content/merv/geography.yaml). Elsewhere satellites only help to say which houses came first, as mud brick looks like the
bare earth around it, and how many stood in each year follows the population. No house stands inside the walls
of the ruins, where the maps have old ramparts as buildings.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.stats import rankdata

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-merv-2026"
# This share of the houses of the town of 1917 still stands. The others were built anew, most often about the middle year.
KEPT, REBUILT = 0.35, (1945, 1972, 2012)
# The share of today's houses outside the hand-drawn outlines that stood by each year. Bayramaly had 43,824 people in 1989 and
# 70,376 in 2022. The years before are guesses.
GROWTH = ((1890, 0.0), (1926, 0.03), (1950, 0.08), (1960, 0.16), (1975, 0.34), (1989, 0.55), (2000, 0.72), (2010, 0.87), (2025, 1.0))
# A house smaller than this, in square metres, has one floor.
SMALL = 110


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines without those among the ruins."""
    site = shapely.union_all([place.area(points) for points in geography["site"]])
    shapely.prepare(site)
    return [r for r in baghdad.outlines(data_dir, features, taken, SOURCE_ID) if not site.contains(r.middle)]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1887) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = order(x, y, seen, geography)
    town = Growth(geography["later"], np.random.default_rng(seed), before=20)
    out = []
    for row, drawn, usual in zip(rows, first.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        early = town.year(row.middle)
        if known := started(row.tags, own):
            year = known
        elif early:
            year = max(early, 1887) if own.random() < KEPT else int(own.triangular(*REBUILT))
        else:
            year = drawn
        kind, height = looks(row, year, usual, own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def order(x: np.ndarray, y: np.ndarray, seen: np.ndarray, geography: dict) -> np.ndarray:
    """A year for each house: first those that satellites saw early and that lie near the town or the middle of a village, as many by each year as GROWTH says."""
    town = shapely.union_all([place.area(a) for a in geography["later"][-1]["areas"]])
    villages = [(*place.spot(v["at"]), v["radius"]) for v in geography["villages"]]
    away = np.min([shapely.distance(town, shapely.points(x, y)), *(np.hypot(x - vx, y - vy) - radius * 0.7 for vx, vy, radius in villages)], axis=0)

    # Equal values share a rank, so that the order of the map's numbers says nothing.
    score = rankdata(seen) * 0.4 + rankdata(np.maximum(away, 0)) * 0.6
    years, shares = np.array(GROWTH).T
    return np.interp(rankdata(score, method="ordinal") / len(score), shares, years).astype(int)


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare. Most houses have one floor under a low roof."""
    use, area = row.tags["building"], row.shape.area
    height = float(np.clip(round((usual or 3.5) * rng.uniform(0.7, 1.2) / 3.2), 1, 5)) * 3.2 + 0.6
    if area < SMALL or rng.random() < 0.6:
        height = min(height, 3.8)
    if (levels := number(row.tags.get("building:levels"))) and levels < 20:
        height = levels * 3.0 + 0.8
    if use in HALLS or (area > 900 and height < 8):
        return "hall", float(np.clip(height, 4.5, 9))
    if year < 1940:
        return "mudbrick" if rng.random() < 0.7 else "pastel", min(height, 4.2)
    if height > 8:
        return "flats", height
    if year < 1965:
        return "mudbrick" if rng.random() < 0.6 else "dusty", min(height, 4.0)
    return ("dusty", "pastel", "mudbrick")[int(rng.choice(3, p=(0.55, 0.2, 0.25)))], height
