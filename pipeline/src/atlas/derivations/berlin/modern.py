"""Today's buildings of Berlin: outlines from OpenStreetMap, heights and roofs from the State of Berlin's 3D model, and
years from its survey of the age of the houses of each block.

The survey counts, for each block, the houses built in each decade, but not which house is which. Within a block the
houses with pitched roofs take the oldest decades and those with flat roofs the youngest. Outside the city, in
Brandenburg, the years come from satellites (city/built.py) and the heights from OpenStreetMap or a guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations import city
from atlas.derivations.berlin.maps import city_kept
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, mansard, roofed
from atlas.derivations.london.modern import _joined, _outline
from atlas.importers import berlin_gdi

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (28, 48), 4000
# The decades of the survey, with the years a house of each can have. Most houses before 1900 that stand are from after 1860.
DECADES = (("x_bis_1900", 1860, 1900), ("x1901_1910", 1901, 1910), ("x1911_1920", 1911, 1920), ("x1921_1930", 1921, 1930),
           ("x1931_1940", 1931, 1940), ("x1941_1950", 1946, 1950), ("x1951_1960", 1951, 1960), ("x1961_1970", 1961, 1970),
           ("x1971_1980", 1971, 1980), ("x1981_1990", 1981, 1990), ("x1991_2000", 1991, 2000), ("x2001_2010", 2001, 2010),
           ("x2011_2015", 2011, 2015))
# The survey's types of block (typ).
TENEMENTS, REBUILT, MIXED_OLD = {1, 2, 3}, {7, 8}, {6, 29, 38}
LARGE_COURTS, ROWS_1920S, ESTATES, ROWS_1950S, NEW_FLATS = {10}, {72}, {9}, {11}, {73}
TERRACES, DETACHED, VILLAS, VILLAGE = {22}, {23, 25, 59}, {24}, {21}
# Schools built after 1945, offices of the state, culture and day care: inside the Ringbahn they mostly stand where
# tenements stood.
PUBLIC_LATER = {13, 43, 45, 47}
# Roofs of the 3D model that are pitched.
PITCHED = {"Satteldach", "Walmdach", "Mansarddach", "Krüppelwalmdach", "Zeltdach", "Kegeldach", "Pultdach", "Mischform"}
UNKNOWN = 1965
# The decades before this one are before the war's end.
POSTWAR = 5
# The years over which the houses of before 1901 of one place were built, in a block chosen from them.
OLD_SPREAD = 25
NAVE = 16.0


@dataclass
class House:
    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    x: float
    y: float
    start: int
    # Metres to the top of the roof, or 0 where nobody measured it.
    height: float
    # Whether the 3D model gives it a pitched roof.
    pitched: bool
    # The survey's type of its block, or 0.
    block: int
    # Whether it lies in what was East Berlin.
    east: bool


@dataclass
class Model:
    """The parts of the State of Berlin's 3D model of its buildings (LoD2) on the city's plane, with their heights to the
    top and whether their roof is pitched."""

    parts: np.ndarray
    tops: np.ndarray
    pitched: np.ndarray

    @classmethod
    def read(cls, data_dir: Path) -> Model:
        lock = city.lock(berlin_gdi.SOURCE_ID)
        key = "".join(f.sha256[:4] for f in lock.files if f.name.startswith("gebaeudehoehen"))[:24]
        return city_kept(data_dir, f"model-{key}", lambda: cls._read(lock, data_dir))

    @classmethod
    def _read(cls, lock, data_dir: Path) -> Model:
        shapes, tops, pitched = [], [], []
        for row in berlin_gdi.read(lock, data_dir, "gebaeudehoehen"):
            top = row.tags.get("hoehe")
            if top is None or top <= 0:
                continue
            for part in shapely.get_parts(row.shape):
                if part.geom_type == "Polygon":
                    shapes.append(part)
                    tops.append(float(top))
                    pitched.append(row.tags.get("dachart_txt") in PITCHED)
        parts = shapely.transform(np.array(shapes, dtype=object), lambda c: np.column_stack(place.to_plane(c[:, 0], c[:, 1])))
        return cls(shapely.make_valid(parts), np.array(tops), np.array(pitched))


@dataclass
class Blocks:
    """The survey's blocks with the houses built in each decade and the type of block."""

    shapes: np.ndarray
    counts: np.ndarray
    types: np.ndarray

    @classmethod
    def read(cls, data_dir: Path) -> Blocks:
        shapes, counts, types = [], [], []
        for row in berlin_gdi.read(city.lock(berlin_gdi.SOURCE_ID), data_dir, "gebaeudealter"):
            shapes.append(place.plane(row.shape))
            counts.append([_count(row.tags.get(name)) for name, _, _ in DECADES])
            types.append(int(row.tags.get("typ") or 0))
        return cls(shapely.make_valid(np.array(shapes, dtype=object)), np.array(counts, float), np.array(types))


def _count(value) -> float:
    """A count of the survey. Small ones are given as a range, such as "1 - 3"."""
    if value is None:
        return 0.0
    if isinstance(value, str):
        numbers = [float(v) for v in value.replace(" ", "").split("-") if v]
        return sum(numbers) / len(numbers) if numbers else 0.0
    return float(value)


def _measured(shapes: np.ndarray, model: Model) -> tuple[np.ndarray, np.ndarray]:
    """The height of each outline and whether its roof is pitched: those of the parts of the model that cover most of it,
    reaching up to the highest part that covers a third of it. A part counts for the outline that holds a point inside it."""
    b, a = shapely.STRtree(shapes).query(shapely.point_on_surface(model.parts), predicate="within")
    share = shapely.area(model.parts[b]) / np.maximum(shapely.area(shapes[a]), 1)
    keep = share >= 0.02
    a, b, share = a[keep], b[keep], share[keep]
    order = np.lexsort((-model.tops[b], a))
    a, b, share = a[order], b[order], share[order]
    total = np.cumsum(share)
    first = np.r_[0, np.flatnonzero(np.diff(a)) + 1] if len(a) else np.array([], int)
    total -= np.repeat(total[first] - share[first], np.diff(np.r_[first, len(a)]))
    hits = np.flatnonzero(total >= 0.33)
    tops, pitched = np.zeros(len(shapes)), np.zeros(len(shapes), bool)
    reached, at = np.unique(a[hits], return_index=True)
    tops[reached] = model.tops[b[hits[at]]]
    # The roof of the part that covers most of the outline.
    most = np.lexsort((share, a))
    last = np.r_[np.flatnonzero(np.diff(a[most])), len(most) - 1] if len(a) else np.array([], int)
    pitched[a[most][last]] = model.pitched[b[most][last]]
    # An outline inside a larger part takes its height.
    open_ = np.flatnonzero(tops == 0)
    i, j = shapely.STRtree(model.parts).query(shapely.point_on_surface(shapes[open_]), predicate="within")
    tops[open_[i]] = model.tops[j]
    pitched[open_[i]] = model.pitched[j]
    return tops, pitched


def _block_years(shapes: np.ndarray, pitched: np.ndarray, tops: np.ndarray, homes: np.ndarray, blocks: Blocks, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """A year for each house in a block with counts, and the block's type. Houses of a block share out its decades,
    the oldest to those with pitched roofs and to the lowest."""
    starts, types = np.zeros(len(shapes), int), np.zeros(len(shapes), int)
    a, b = shapely.STRtree(blocks.shapes).query(shapely.point_on_surface(shapes), predicate="within")
    first = np.unique(a, return_index=True)[1]
    a, b = a[first], b[first]
    types[a] = blocks.types[b]
    members: dict[int, list[int]] = {}
    for house, block in zip(a.tolist(), b.tolist(), strict=True):
        if homes[house]:
            members.setdefault(block, []).append(house)
    for block, houses in members.items():
        counts = blocks.counts[block]
        if counts.sum() <= 0:
            continue
        houses = np.array(houses)
        # Old houses first: pitched roofs, then lower ones, with some chance. In a block built after the war the tall
        # houses are the estate itself, and the low ones were added later.
        height = tops[houses] + rng.uniform(0, 6, len(houses))
        if counts[:POSTWAR].sum() == 0:
            order = houses[np.argsort(-height)]
        else:
            order = houses[np.lexsort((height, ~pitched[houses]))]
        share = np.cumsum(counts) / counts.sum()
        # The city grew outwards a block at a time: what stands of before 1901 is older near the middle, and the old
        # houses of a block are of about one age.
        middle = blocks.shapes[block].centroid
        oldest = int(np.clip(1825 + np.hypot(middle.x, middle.y) / 1000 * 12, 1835, 1885))
        old = int(rng.integers(oldest, min(oldest + OLD_SPREAD, 1900) + 1))
        for rank, house in enumerate(order.tolist()):
            decade = int(np.searchsorted(share, (rank + 0.5) / len(order)))
            decade = min(decade, len(DECADES) - 1)
            _, low, high = DECADES[decade]
            if decade == 0:
                low, high = max(old - 4, 1835), min(old + 4, 1900)
            starts[house] = int(rng.integers(low, high + 1))
    return starts, types


def houses(features: list, taken: set[str], data_dir: Path, inside: shapely.Geometry, east: shapely.Geometry) -> list[House]:
    """Today's houses. `inside` is the ground of the State of Berlin, which its data cover, and `east` that of East Berlin."""
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.tags["building"] != "allotment_house"
             and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    shapes = np.array([o.shape for o in found], dtype=object)
    spots = shapely.get_coordinates(shapely.centroid(shapes))
    tops, pitched = _measured(shapes, Model.read(data_dir))
    rng = np.random.default_rng(1237)
    homes = np.array([o.tags["building"] in ("yes", "apartments", "residential", "house", "detached", "semidetached_house", "terrace", "bungalow", "villa", "farm")
                      for o in found])
    starts, types = _block_years(shapes, pitched, tops, homes, Blocks.read(data_dir), rng)
    shapely.prepare(inside)
    shapely.prepare(east)
    within = shapely.contains_xy(inside, *spots.T)
    eastern = shapely.contains_xy(east, *spots.T)
    # Outside the city and where the survey has no count, satellites give a year.
    open_ = np.flatnonzero(starts == 0)
    if len(open_):
        throws = np.array([today.dice(found[i].name + "year").random() for i in open_])
        guessed = built.years(built.shares(data_dir, *spots[open_].T), throws)
        # What stood in 1975 inside the city is often older: the halls and schools among the tenements.
        near = cKDTree(spots[starts > 0]) if (starts > 0).any() else None
        if near is not None:
            away, which = near.query(spots[open_], k=min(8, int((starts > 0).sum())))
            middle = np.median(starts[starts > 0][which], axis=1)
            guessed = np.where(within[open_] & (guessed <= 1975) & (away[:, 0] < 200), np.minimum(guessed, middle.astype(int) + rng.integers(-8, 9, len(open_))), guessed)
        starts[open_] = guessed
    for i, outline in enumerate(found):
        if year := today.started(outline.tags, today.dice(outline.name)):
            starts[i] = year
    starts[starts == 0] = UNKNOWN
    out = []
    for i, outline in enumerate(found):
        top = float(tops[i]) or (today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * 3.2 + 1.0)
        top = min(top, NAVE) if outline.tags["building"] in today.CHURCHES else top
        out.append(House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(starts[i]), top if top > 2.5 else 0.0, bool(pitched[i]),
                         int(types[i]), bool(eastern[i])))
    return out


def _look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use, block = house.shape.area, house.start, house.tags["building"], house.block
    home = use in today.HOUSES or block in DETACHED | VILLAS or (block in TERRACES and area < 220)
    height = house.height or (7.5 if home or area < 120 else 9.5 if use in today.HALLS else 15.0) + float(rng.uniform(-1, 1))
    roof = "sloped" if house.pitched else "flat"
    if use in today.CHURCHES:
        return "church", "sloped", max(height, 9)
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "retail", "supermarket") and height < 16 and year > 1840:
        return "hall", "flat", height
    if height < 3.6:
        return "hall", "flat", height
    if height > 45 and year > 1955:
        return ("glass" if year >= 1985 or rng.random() < 0.4 else "slab"), "flat", height
    if year < 1850:
        return ("biedermeier" if home or height < 13 else "palazzo"), "sloped", height
    if year < 1919:
        if home or block in VILLAS:
            return "villa", "sloped", height
        if block in VILLAGE and height < 10:
            return "plastered", "sloped", height
        return ("gruenderzeit" if height > 9 else "biedermeier"), ("steep" if house.pitched else "flat"), height
    if year < 1946:
        if home:
            return ("villa" if block in VILLAS or rng.random() < 0.5 else "semi"), "sloped", height
        return ("gemeindebau" if block in LARGE_COURTS | ROWS_1920S or rng.random() < 0.4 else "flats"), roof, height
    if home and height < 11.5:
        return ("villa" if rng.random() < 0.6 else "semi"), roof if year > 1960 else "sloped", height
    if house.east and 1950 < year < 1959 and height > 14:
        # The flats of the Stalinallee and the streets around it, in the style that Moscow built in.
        return "stalinka", "flat", height
    if house.east and 1959 <= year < 1991 and height > 11:
        return "panel", "flat", height
    if year < 1977:
        return ("slab" if height > 22 else "flats"), roof, height
    if year > 1990 and height > 18 and rng.random() < 0.35:
        return "glass", "flat", height
    return ("flats" if rng.random() < 0.7 else "slab"), roof, height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    looks = [_look(h, today.dice(h.name + "look")) for h in found]
    out = []
    for group in _joined(found, [(("victorian" if kind in ("villa", "semi") else kind), roof, height) for kind, roof, height in looks]):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        far = np.hypot(first.x, first.y) > MIDDLE
        for outline in _outline([found[i].shape for i in group], far=far):
            out.append(_drawn(outline, kind, roof, height, first))
    return out


def _drawn(outline: shapely.Polygon, kind: str, roof: str, height: float, house: House) -> Building:
    building = Building(outline, kind, height, house.start, place.NOW, seed=int(today.dice(house.name).integers(1, 32000)))
    if roof == "sloped":
        building = roofed(building, 1.1 if kind == "church" else 0.75)
    elif roof == "steep":
        # The tenements have a steep roof along the street and every court, and a flat top.
        building = mansard(building, 2.5, 3.6) if height > 12 else roofed(building, 0.75)
    building.height = max(building.height - building.rise * 0.9, 2.6)
    return building
