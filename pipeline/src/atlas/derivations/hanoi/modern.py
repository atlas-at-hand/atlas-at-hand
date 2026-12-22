"""Today's buildings of Hanoi, with the years they were built.

Their outlines come from Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs
drew from satellite pictures, with the pieces of one house joined and rows cut into lots (baghdad/modern.py). Hardly any
has a year or a height. In the old quarter and the city of before 1985, hand-drawn outlines give the year, and elsewhere
satellites (city/built.py). Heights are the mean of the houses in each hectare, seen from space.

There are about 900,000 of them, too many for the map. Within MIDDLE of the city's middle each stands on its own.
Farther out, low houses close together are joined into one block per group, as Tokyo's are (tokyo/modern.py).
"""

from __future__ import annotations

import gc
import multiprocessing
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations import common
from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import built, landmarks, place, today
from atlas.derivations.city.buildings import Building, clean, roofed, tile_of
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.tokyo.modern import _join
from atlas.importers.osm import Feature

SOURCE_ID = "overture-hanoi-2026"
# In the old quarter most houses of today came after the first of these years and before the last.
REBUILT = (1890, 1996, 2020)
# One old house there in so many is older than 1890.
KEPT = 0.12
# Higher than this only with steel and lifts.
TOWER = 40
# Metres from the middle within which every building stands on its own, and beyond which blocks take in narrow lanes too.
MIDDLE, FAR = 3500.0, 8000.0
# Outside the middle, buildings this high, or this large, stand on their own.
HIGH, LARGE = 22.0, 600.0
JOIN, SMOOTH, FAR_JOIN, FAR_SMOOTH = 2.0, 2.5, 4.0, 8.0


def outlines(data_dir: Path, features: list[Feature], taken: set[str], source: str = SOURCE_ID) -> list[today.Outline]:
    return baghdad.outlines(data_dir, features, taken, source)


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, land: list, dated: Callable[..., Building] | None = None) -> list[Building]:
    """Every building of today with its years, kind and height, without those whose ground `land` takes, the low ones
    outside the middle joined into blocks. A tile of the map at a time, in parallel. A city whose houses are not Hanoi's gives
    `dated`, which makes the building of an outline from the outline, the year that satellites saw it and the mean height around it."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    mean = built.heights(data_dir, x, y)
    tiles: dict[tuple[int, int], list[int]] = {}
    for i, (px, py) in enumerate(zip(x.tolist(), y.tolist(), strict=True)):
        tiles.setdefault(tile_of(px, py), []).append(i)
    common.SHARED.clear()
    common.SHARED.update(rows=rows, seen=seen, mean=mean, geography=geography, land=land, dated=dated, here=place.here())
    try:
        gc.freeze()
        with ProcessPoolExecutor(common.worker_count(), mp_context=multiprocessing.get_context("fork")) as pool:
            return [b for group in pool.map(_tile, tiles.values(), chunksize=1) for b in group]
    finally:
        common.SHARED.clear()
        gc.unfreeze()


def _areas(entries: list) -> BaseGeometry:
    return shapely.union_all([place.area(e["area"]) for e in entries])


def _dated(indices: list[int]) -> list[Building]:
    shared = common.SHARED
    geography = shared["geography"]
    old = prep(_areas([t for t in geography["towns"] if t["name"] in geography.get("old_town", ["Old quarter"])]))
    french = prep(_areas(geography["french"]))
    later = Growth(geography["later"], np.random.default_rng(indices[0]), before=25)
    bombed = [(prep(place.area(b["area"])), place.year(b["year"]), b.get("share")) for b in geography["bombed"]]
    out = []
    for i in indices:
        row = shared["rows"][i]
        own = dice(row.name)
        if known := started(row.tags, own):
            year = known
        elif old.contains(row.middle):
            kept = own.random() < KEPT and row.shape.area < 400
            year = int(own.integers(1850, 1890)) if kept else int(own.triangular(*REBUILT))
            if row.shape.area > 800:
                # Large outlines there are rows of houses joined by the programs, or blocks of our time.
                year = max(year, int(own.integers(1990, 2016)))
        else:
            drawn = int(shared["seen"][i])
            # Outside the old quarter nothing of today stands from before the French city.
            year = max(later.year(row.middle) or drawn, int(own.integers(1890, 1900)))
            # Most houses of before Đổi Mới made way for higher ones after it.
            if year < 1986 and own.random() < (0.35 if french.contains(row.middle) else 0.6):
                year = max(drawn, int(own.integers(1988, 2022)))
        for area, when, share in bombed:
            if area.contains(row.middle) and year <= when and (share is None or own.random() < share):
                year = int(own.integers(when + 1, when + 12))
        kind, height, pitch = looks(row, year, float(shared["mean"][i]), french=french.contains(row.middle), rng=own)
        b = Building(row.shape, kind, height, min(year, 2025), place.NOW, seed=int(own.integers(1, 32000)))
        out.append(roofed(b, pitch) if pitch else b)
    return out


def _tile(indices: list[int]) -> list[Building]:
    shared = common.SHARED
    with place.visit(shared["here"]):
        if shared["dated"]:
            out = [shared["dated"](shared["rows"][i], int(shared["seen"][i]), float(shared["mean"][i])) for i in indices]
        else:
            out = _dated(indices)
        if shared["land"]:
            out = landmarks.cleared(out, shared["land"])
        if not out:
            return out
        away = float(np.hypot(*out[0].shape.centroid.coords[0]))
        alone = [b for b in out if single(b)]
        if away > FAR:
            for b in alone:
                if not b.rise:
                    b.shape = clean(b.shape, 1.2) or b.shape
        return alone + _join([b for b in out if not single(b)], *((FAR_JOIN, FAR_SMOOTH) if away > FAR else (JOIN, SMOOTH)))


def single(b: Building) -> bool:
    """Whether a building stands on its own, or joins its neighbours in a block."""
    away = float(np.hypot(*b.shape.centroid.coords[0]))
    if away < MIDDLE or b.rise:
        return True
    return b.height > HIGH or b.shape.area > LARGE or b.kind in ("hall", "church", "villa")


def looks(row: today.Outline, year: int, usual: float, *, french: bool, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of a roof, or 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    use, area = row.tags["building"], row.shape.area
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    # The mean counts sheds and walls too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 8) * rng.uniform(0.8, 1.5) / 3.4), 1, 16)) * 3.4 + 0.6
    if levels and levels < 100:
        height = levels * 3.4 + 0.6
    if tagged and 2 < tagged < 400:
        height = tagged
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 22), 0.0
    if use in HALLS or (area > 2500 and height < 16 and year >= 1955):
        return "hall", min(height, rng.uniform(7, 13)), 0.0
    if year < 1890:
        # A tube house of brick under tiles, one or two storeys.
        return "courtyard", min(height, rng.choice([4.2, 6.8])), 0.5
    if year < 1955:
        if french and 120 < area < 700 and use in HOUSES | {"yes", "residential"} and height < 14:
            # A villa of the French years in its garden.
            return "villa", min(height, rng.choice([7.4, 10.6])), 0.6
        if french and area >= 700:
            return "biedermeier", min(height, 16), 0.0
        # Shophouses of two or three storeys with plastered fronts.
        return "plastered", min(height, 10.8), 0.45 if rng.random() < 0.5 else 0.0
    if height > TOWER and year > 1990:
        return ("glass" if rng.random() < 0.45 else "slab"), height, 0.0
    if year < 1992 and area > 350 and 9 < height < 24:
        # Blocks of flats of four or five storeys built by the state (khu tập thể).
        return "panel", height, 0.0
    if area < 260 and height < 30:
        # The narrow tube houses of today, four to six storeys of painted concrete.
        return "painted", max(height, 7.4 if year > 1990 else 4.0), 0.0
    if use in HOUSES and height < 14:
        return "villa", height, 0.0
    return ("flats" if year < 2000 or rng.random() < 0.5 else "slab"), height, 0.0
