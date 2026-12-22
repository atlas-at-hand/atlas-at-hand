"""Today's houses of Aleppo, with the years they were built.

OpenStreetMap has the outlines of nearly all of them, about 247,000. Hardly any has a year or a height. In the old city and the
quarters of before 1960 hand-drawn outlines give the year. Elsewhere pale stone and concrete look like the bare earth around them to
satellites, so they only help to say which houses came first, as does the way to the town and the villages, and how many stood in each
year follows the population. Heights are the mean of the houses in each hectare, seen from space.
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
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.importers.osm import Feature

# Most of today's old houses came between the first and the last of these years, most often about the middle one, as the earthquake of
# 1822 broke more than half of the old city. This share is older, from between the years of OLD. All are guesses.
REBUILT, KEPT, OLD = (1823, 1880, 1995), 0.25, (1600, 1822)
# The share of today's houses outside the hand-drawn outlines that stood by each year, from the city's population: about 425,000 in
# 1960, 640,000 in 1970, 1.1 million in 1985, 1.5 million in 1994, 2.1 million in 2004 and 2.5 million in 2011.
GROWTH = ((1930, 0.0), (1960, 0.07), (1970, 0.17), (1985, 0.41), (1994, 0.6), (2004, 0.84), (2012, 0.98), (2025, 1.0))
# A house smaller than this, in square metres, has no more than two floors, and one higher than this, in metres, is a tower.
SMALL, TOWER = 80, 36
# An outline in the old city larger than this, in square metres, is a whole block of houses that the map draws as one. The houses that
# fabric.py lays out stand there until a year between these.
BLOCK, MERGED = 900, (1925, 1965)


def mapped(features: list[Feature], taken: set[str]) -> tuple[list[today.Outline], shapely.Geometry]:
    """The outlines of today, with those of the houses that the map shows as ruins, and the ground of these."""
    fallen = {f.id for f in features if f.tags.get("building") in ("ruins", "collapsed", "destroyed", "damaged") and f.shape.geom_type.endswith("Polygon")}
    rows = today.outlines([replace(f, tags={**f.tags, "building": "yes"}) if f.id in fallen else f for f in features], taken)
    return rows, shapely.union_all([r.shape for r in rows if r.name.rsplit(".", 1)[0] in fallen])


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1950) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = order(x, y, seen, geography)
    later = Growth(geography["later"], np.random.default_rng(seed), before=25)
    old = shapely.union_all([place.area(a) for a in geography["later"][0]["areas"]])
    poor = shapely.union_all([place.area(a) for a in geography["crowded"]])
    shapely.prepare([old, poor])
    out = []
    for row, drawn, usual in zip(rows, first.tolist(), mean.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        if known := started(row.tags, own):
            year = known
        elif in_old and row.shape.area > BLOCK:
            year = int(own.integers(*MERGED))
        elif in_old:
            year = int(own.triangular(*REBUILT)) if own.random() > KEPT else int(own.integers(*OLD))
        else:
            year = later.year(row.middle) or drawn
            # Many houses of the first years of a quarter made way for flats.
            if year < 1955 and own.random() < 0.35:
                year = int(own.integers(1960, 2008))
        kind, height = looks(row, year, usual, crowded=poor.contains(row.middle), old=in_old, rng=own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def order(x: np.ndarray, y: np.ndarray, seen: np.ndarray, geography: dict) -> np.ndarray:
    """A year for each house: first those that satellites saw early and that lie near the town of 1960 or a village, as many by each year as GROWTH says."""
    town = shapely.union_all([place.area(a) for a in geography["later"][-1]["areas"]])
    villages = [(*place.spot(v["at"]), v["radius"]) for v in geography["villages"]]
    away = np.min([shapely.distance(town, shapely.points(x, y)), *(np.hypot(x - vx, y - vy) - radius * 0.7 for vx, vy, radius in villages)], axis=0)
    # Equal values share a rank, so that the order of the map's numbers says nothing.
    score = rankdata(seen) * 0.4 + rankdata(np.maximum(away, 0)) * 0.6
    years, shares = np.array(GROWTH).T
    return np.interp(rankdata(score, method="ordinal") / len(score), shares, years).astype(int)


def looks(row: today.Outline, year: int, usual: float, *, crowded: bool, old: bool, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare. The city builds in pale limestone to this day."""
    use, area = row.tags["building"], row.shape.area
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.8, 1.4) / 3.2), 1, 14)) * 3.2 + 0.8
    if area < SMALL:
        height = min(height, 7.2)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 20)
    if old and area > BLOCK and use in ("yes", *HOUSES):
        return stone(rng), min(height, 9.6)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital")):
        return "hall", min(height, rng.uniform(7, 13))
    if (levels := number(row.tags.get("building:levels"))) and levels < 60:
        height = levels * 3.2 + 0.8
    if (tagged := number(row.tags.get("height"))) and 2 < tagged < 200:
        height = tagged
    if old and year < 1925:
        return stone(rng), min(height, 9.6)
    if year < 1920:
        return ("mudbrick" if rng.random() < 0.5 else "baghdadi"), min(height, 7.2)
    if height > TOWER and year > 1975:
        return "slab", height
    if crowded and year > 1955:
        # Blocks of bare concrete and cinder block on small plots, built by their owners.
        return "dusty", min(height, 16.8)
    if year < 1960:
        return ("khedival" if rng.random() < 0.65 else "villa"), height
    if use in HOUSES and height < 9:
        return "villa", height
    # Blocks of flats of four to six storeys faced with stone, with deep balconies.
    return ("polykatoikia" if rng.random() < 0.6 else "dusty"), height


def stone(rng: np.random.Generator) -> str:
    """The look of an old house of the city: limestone, in some streets with bays of wood over the lane."""
    return str(rng.choice(["baghdadi", "adobe", "bayed"], p=[0.5, 0.3, 0.2]))
