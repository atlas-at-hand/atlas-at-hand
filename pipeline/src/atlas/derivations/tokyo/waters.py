"""The bay, the rivers, the canals and the moats of Edo and Tokyo through time.

Today's outlines are OpenStreetMap's. content/tokyo/geography.yaml holds the land won from the bay (`fills`), the forts
that stood in it for a time (`islands`), and the waters that were dug, each with the year it first held water and, for
those that are gone, the year it was filled (`dug`).
"""

from __future__ import annotations

import gc
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations import common
from atlas.derivations.city import ground, place, shores
from atlas.importers.osm import Feature

# The pictures of the water until each of these years. After the last one the map draws today's.
AGES = (1000, 1592, 1606, 1620, 1640, 1659, 1700, 1760, 1854, 1892, 1913, 1925, 1940, 1960, 1975, 1990, 2000)


def _is_water(feature: Feature) -> bool:
    return feature.tags.get("natural") == "water" and feature.shape.geom_type.endswith("Polygon")


def today(features: list[Feature], inland: list[BaseGeometry], heights: ground.Ground) -> tuple[BaseGeometry, BaseGeometry]:
    """The sea with the river mouths, and all of today's water."""
    sea = shores.sea(features, inland, heights)
    return sea, shapely.union_all([sea, *inland]).buffer(1).buffer(-1)


def waters(features: list[Feature], geography: dict, water: BaseGeometry) -> shores.Waters:
    """Today's water and the water until each of AGES."""
    known: dict[str, list[BaseGeometry]] = {}
    for f in features:
        if _is_water(f) and (name := f.tags.get("name")):
            known.setdefault(name, []).append(shapely.make_valid(place.plane(f.shape)))
    shapely.prepare(water)
    later, gone = [], []
    for entry in geography["dug"]:
        start = place.year(entry["from"])
        if "points" in entry:
            gone.append((start, place.year(entry["to"]), place.line(entry["points"]).buffer(entry["width"] / 2, cap_style="flat")))
            continue
        shapes = []
        for name in entry.get("osm", []):
            if name not in known:
                raise ValueError(f"OpenStreetMap has no water {name}")
            shapes += known[name]
        shape = shapely.union_all(shapes)
        if "within" in entry:
            shape = shape.intersection(place.area(entry["within"]))
        if "along" in entry:
            shape = shapely.union_all([shape, water.intersection(place.line(entry["along"]).buffer(entry["reach"]))])
        later.append((start, shape.buffer(2)))
    # Only the hand-drawn parts get their corners rounded: today's outlines are fine enough.
    fills = [(place.year(f["year"]), _round(place.area(f["area"]))) for f in geography["fills"]]
    gone = [(start, end, _round(shape)) for start, end, shape in gone]
    islands = [(place.year(i["from"]), place.year(i["to"]), place.area(i["area"])) for i in geography.get("islands", [])]
    ages = []
    for until in AGES:
        # What a year shows is the water just before it.
        at = until - 1
        extra = shapely.union_all([*(s for made, s in fills if made > at), *(s for start, end, s in gone if start <= at < end)])
        dry = shapely.union_all([*(s for start, s in later if start > at), *(s for start, end, s in islands if start <= at < end)])
        ages.append((until, shores.without_specks(shapely.union_all([water, extra]).difference(dry))))
    return shores.Waters(water, ages)


def _round(shape: BaseGeometry) -> BaseGeometry:
    return shape.buffer(4).buffer(-8).buffer(4)


def dry_since(water: shores.Waters, spots: np.ndarray) -> np.ndarray:
    """The last of AGES in which each place was water, or a year long ago."""
    out = np.full(len(spots), -9999)
    points = shapely.points(spots)
    for until, shape in water.ages:
        shapely.prepare(shape)
        out[shapely.contains(shape, points)] = until
    return out


def write(folder: Path, water: shores.Waters) -> list[dict]:
    """As shores.write, with the files made side by side."""
    years = water.years
    groups = [years[first:first + 3] for first in range(0, len(years), 3)]
    gc.freeze()
    with ProcessPoolExecutor(min(len(groups), common.worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
        jobs = [pool.submit(ground.write_shores, folder / f"shores-{n}.webp", [water.before(year) for year in group]) for n, group in enumerate(groups)]
        for job in jobs:
            job.result()
    return [{"until": year, "path": f"{folder.name}/shores-{n}.webp", "channel": i} for n, group in enumerate(groups) for i, year in enumerate(group)]
