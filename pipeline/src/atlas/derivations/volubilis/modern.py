"""Today's houses around Volubilis, with the years they were built.

Their outlines come from Overture Maps, most of them drawn by Microsoft's programs from satellite pictures. In the ruins
only the visitors' buildings stay, because the maps have ancient walls and restored houses as buildings there. On the hills of
Moulay Idriss they hold whole blocks or nothing, so the houses there are laid out by rule (fabric.py). A house takes its year from the growth
of the built-up ground, which satellites have seen since 1975, and its height from the mean of its hectare.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import Growth, lots
from atlas.derivations.city.today import HALLS, dice, number, started
from atlas.importers.osm import Feature

SOURCE_ID = "overture-volubilis-2026"

# This share of the houses that stood in 1940 still stands. The others were built anew, most often about the middle year.
KEPT, REBUILT = 0.35, (1950, 1985, 2012)
# Outlines without a name from this many square metres on that fill less than this share of the box around them are blocks of
# houses, each of about so many square metres.
LARGE, RAGGED, HOUSE = 380, 0.66, 105
# The years in which the visitors' buildings by the ruins opened, an estimate.
VISITORS = (2009, 2014)


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site = shapely.union_all([place.area(points) for points in geography["site"]])
    medina = shapely.union_all([place.area(e["area"]) for e in geography["towns"] if e["age"] == "idriss"]).buffer(4)
    shapely.prepare([site, medina])
    kept = [r for r in rows if not medina.contains(r.middle) and (not site.contains(r.middle) or beyond(r))]
    rng = np.random.default_rng(2026)
    return [part for row in kept for part in split(row, rng)]


def split(row: today.Outline, rng: np.random.Generator) -> list[today.Outline]:
    """A block of a village that the map has as one outline, cut into its houses. Its ragged shape tells it from a large hall."""
    if "name" in row.tags or row.shape.area < LARGE or row.shape.area > RAGGED * row.shape.minimum_rotated_rectangle.area:
        return [row]
    parts = lots(row.shape, block=1100, lot=HOUSE, gap=1.6, rng=rng)
    return [today.Outline(f"{row.name}.{i}", row.tags, shape, shape.centroid) for i, shape in enumerate(parts)]


def beyond(row: today.Outline) -> bool:
    """Whether a building in the ruins is one of the new ones for visitors, east of the stream."""
    return row.middle.x > -500 and row.middle.y < 175


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1912) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    first = Growth(geography["later"], np.random.default_rng(seed), before=60)
    site = shapely.union_all([place.area(points) for points in geography["site"]])
    out = []
    for row, year, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
        own = dice(row.name)
        early = first.year(row.middle)
        if known := started(row.tags, own):
            year = known
        elif site.contains(row.middle):
            year = int(own.integers(*VISITORS))
        elif early:
            year = early if own.random() < KEPT else int(own.triangular(*REBUILT))
        else:
            year = max(year, 1950 + int(own.integers(0, 25)))
        kind, height = looks(row, year, usual, own)
        out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000))))
    return out


def looks(row: today.Outline, year: int, usual: float, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    height = float(np.clip(round((usual or 3.6) * rng.uniform(0.8, 1.4) / 3.1), 1, 4)) * 3.1 + 0.6
    if area < 90:
        height = min(height, 6.8)
    if (levels := number(row.tags.get("building:levels"))) and levels < 20:
        height = levels * 3.1 + 0.6
    if use in HALLS or (area > 700 and height < 8):
        return "hall", float(np.clip(height, 4, 8))
    if year < 1965 and rng.random() < 0.6:
        return "mudbrick", min(height, 4.0)
    # Concrete frames filled with blocks, whitewashed, plastered in ochre or left bare.
    throw = rng.random()
    return ("adobe" if throw < 0.45 else "mudbrick" if throw < 0.6 else "dusty" if throw < 0.85 else "flats"), height
