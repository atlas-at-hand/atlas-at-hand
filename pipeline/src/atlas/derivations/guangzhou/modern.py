"""Today's houses of Guangzhou, from Overture Maps, with years by Seoul's and Xi'an's rules (seoul/modern.py, xian/modern.py).

OpenStreetMap has few houses here, so nine in ten outlines are those that Shi and others drew from satellite pictures.
On the streets that were rebuilt with arcades in the 1920s and 1930s, a share of the lower houses still are those rows
(fabric.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.buildings import Building
from atlas.derivations.guangzhou import fabric
from atlas.derivations.seoul import modern as seoul
from atlas.derivations.xian import gaps
from atlas.derivations.xian import modern as xian
from atlas.importers.osm import Feature

SOURCE_ID = "overture-guangzhou-2026"
# Beyond each distance from the middle, in metres, outlines smaller than so many square metres are left out, to keep the
# files small. Far out they are mostly sheds and the low houses of villages, seen only from high up.
FAR = ((2500, 60), (4000, 130), (6000, 220), (8000, 360), (10000, 520))
# Above each height in metres hardly any building is older than the first year. One whose year came out earlier gets a
# year between these instead. The Oi Kwan of 1937 and a few others that are taller are landmarks.
TALLER = ((22, 1957, 1985, 2015), (45, 1982, 2000, 2020), (100, 1992, 2008, 2023))
PARTS = 8
BLOCKS = {"council", "dusty", "flats", "glass", "slab"}


# What the forked processes read, so that nobody sends it to them.
GIVEN: list = []


def _outlines(at: int) -> tuple[list, list]:
    sheds: list = []
    return seoul.outlines(*GIVEN, SOURCE_ID, FAR, sheds, slice(at, None, PARTS)), sheds


def _filled(at: int) -> list:
    return gaps.filled(*GIVEN, cells=5, part=slice(at, None, PARTS))


def _least(middle) -> float:
    return max([0, *(least for beyond, least in FAR if np.hypot(middle.x, middle.y) > beyond)])


def buildings(data_dir: Path, features: list[Feature], taken: set[str], geography: dict, closed: BaseGeometry) -> list[Building]:
    # Nearly half a million outlines and 15,000 hectares with gaps, so several processes share them.
    GIVEN[:] = data_dir, features, taken
    with ProcessPoolExecutor(PARTS, mp_context=multiprocessing.get_context("fork")) as pool:
        parts = list(pool.map(_outlines, range(PARTS)))
    rows, sheds = ([row for part in parts for row in part[i]] for i in (0, 1))
    # The small outlines left out still count as built ground, so that no house is made up in their place.
    GIVEN[:] = [*rows, *sheds], data_dir, closed
    with ProcessPoolExecutor(PARTS, mp_context=multiprocessing.get_context("fork")) as pool:
        made = [row for part in pool.map(_filled, range(PARTS)) for row in part]
    GIVEN.clear()
    rows += [r for r in made if r.shape.area >= _least(r.middle)]
    houses = xian.buildings(rows, data_dir, geography)
    rng = np.random.default_rng(1978)
    for house in houses:
        for height, low, likely, high in TALLER:
            if house.kind in BLOCKS and house.height > height and house.start < low:
                house.start = int(rng.triangular(low, likely, high))
    return fabric.kept(houses, geography, features)
