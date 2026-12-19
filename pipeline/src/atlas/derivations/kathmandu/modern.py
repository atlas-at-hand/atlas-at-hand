"""Today's buildings of the Kathmandu valley, with the years they were built.

Their outlines are OpenStreetMap's, which Kathmandu Living Labs and many others drew for nearly every house of the
valley. Few have a year or a height. In the old towns, of the houses that stand, some were built again after the
earthquake of 1934 in the old way, of brick under tiles, and the rest since the 1960s of brick and concrete. Elsewhere
hand-drawn outlines of the growing city give the year before 1975, and satellites after it (city/built.py). Heights come
from tagged floors, or the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, SMALL, dice, number, started
from atlas.derivations.mexico_city.modern import front
from atlas.importers.osm import Feature

# Of today's houses in the old towns, this share is older than the earthquake of 1934, this share was built again after
# it in the old way, and the rest after the given years.
OLDER, REBUILT, LATER = 0.06, 0.3, (1962, 2000, 2020)
# Higher than this only with lifts and a frame of concrete.
TOWER = 30
# Smaller outlines are sheds and stairs. Beyond each distance from the middle, in metres, outlines smaller than so many
# square metres are left out too, to keep the files small: the valley has over 400,000 houses, most of them small.
SMALLEST = 28
FAR = ((5000, 45), (7000, 70), (9500, 110))
# Temples, rest houses and the wings of the palaces in the old towns, which OpenStreetMap marks as historic or as places
# of worship, are Newar buildings that stood before 1900; the year each was built is drawn from this span.
HISTORIC = (1650, 1900)


def historic(tags: dict[str, str]) -> bool:
    """A temple, shrine or old building, not a house."""
    return "historic" in tags or tags.get("amenity") in ("place_of_worship", "shelter") or tags.get("building") in ("temple", "religious", "shrine")


def outlines(features: list[Feature], taken: set[str]) -> list[today.Outline]:
    out = []
    for row in today.outlines(features, taken):
        away = float(np.hypot(row.middle.x, row.middle.y))
        named = bool(row.tags.get("name"))
        if row.shape.area < max([SMALLEST, *(least for far, least in FAR if away > far)]) and not named:
            continue
        if row.tags.get("building") in SMALL and row.shape.area < 40:
            continue
        out.append(row)
    return out


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1934) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    grown = front(geography["later"], x, y, np.random.default_rng(seed))
    out = []
    for row, drawn, usual, reached in zip(rows, seen.tolist(), mean.tolist(), grown.tolist(), strict=True):
        own, in_old = dice(row.name), old.contains(row.middle)
        throw = own.random()
        if known := started(row.tags, own):
            year = known
        elif in_old and historic(row.tags):
            year = int(own.integers(*HISTORIC))
        elif in_old:
            year = int(own.integers(1850, 1933)) if throw < OLDER else int(own.integers(1934, 1962)) if throw < OLDER + REBUILT else int(own.triangular(*LATER))
        else:
            year = drawn if np.isnan(reached) else int(reached)
            # Many houses of the first years of a quarter made way for higher ones.
            if year < 1975 and own.random() < 0.45:
                year = max(drawn, int(own.integers(1978, 2018)))
        year = min(year, place.NOW)
        kind, height = looks(row, year, usual, rng=own)
        building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
        if kind == "canal":
            building = roofed(building, 0.5)
        out.append(building)
    return out


def looks(row: today.Outline, year: int, usual: float, *, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and low houses too, and roofs lie on whole floors of about 2.9 m.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.85, 1.5) / 2.9), 1, 12)) * 2.9 + 0.6
    if area < 50:
        height = min(height, 9)
    if levels and levels < 40:
        height = levels * 2.9 + 0.8
    if tagged and 2 < tagged < 120:
        height = tagged
    if (use in CHURCHES or historic(row.tags)) and area < 400:
        return "canal", min(6 + area**0.5 * 0.4, 14)
    if historic(row.tags) and year < 1900:
        return "canal", float(np.clip(height, 7.5, 13.5))
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital", "college")):
        return "hall", min(height, rng.uniform(6, 12))
    if year < 1962:
        # Newar houses of brick and carved wood under tiles, of three or four storeys.
        return "canal", float(np.clip(height, 7.5, 13.5))
    if height > TOWER and year > 1985:
        return "slab", height
    if height > 16:
        return ("flats" if rng.random() < 0.5 else "painted"), height
    # Houses of brick in a frame of concrete, raised floor by floor, bare or painted.
    throw = rng.random()
    return ("redbrick" if throw < 0.5 else "painted" if throw < 0.85 else "dusty"), height
