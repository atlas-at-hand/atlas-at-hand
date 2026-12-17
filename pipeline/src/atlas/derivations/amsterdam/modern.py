"""Today's buildings of Amsterdam: outlines from OpenStreetMap, with years from the national register of buildings (BAG)
and heights and roofs from the 3D BAG.

Nearly every building in OpenStreetMap was imported from the BAG with its year of construction as `start_date`, and
the 3D BAG measured the same buildings from the air. Old houses in the register often have round years, and a few have
1005, which the register uses for an unknown year; those take a year from the houses around them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.london.modern import _joined, _outline
from atlas.importers.bag3d import Measured

# Sheds and garages are left out: square metres in the middle and beyond it, and where the middle ends in metres.
SMALLEST, MIDDLE = (24, 45), 4500
# Years before this one in the register are not years (1005 stands for an unknown one).
FIRST = 1200
UNKNOWN = 1965
NAVE = 16.0


@dataclass
class House:
    name: str
    tags: dict[str, str]
    shape: shapely.Polygon
    x: float
    y: float
    start: int
    # Metres from the ground to the top of the roof, or 0 where nobody measured it.
    height: float
    # How the 3D BAG found the roof: "slanted", "horizontal", "multiple horizontal" or "" where unknown.
    roof: str


def houses(features: list, taken: set[str], measured: dict[str, Measured]) -> list[House]:
    found = [o for o in today.outlines(features, taken) if o.tags["building"] not in today.SMALL and o.shape.area >= SMALLEST[int(np.hypot(o.middle.x, o.middle.y) > MIDDLE)]]
    spots = np.array([[o.middle.x, o.middle.y] for o in found])
    starts = np.zeros(len(found), int)
    for i, outline in enumerate(found):
        year = today.started(outline.tags, today.dice(outline.name + "year"))
        if year and FIRST <= year <= 2026:
            starts[i] = year
    _from_neighbours(starts, spots)
    out = []
    for i, outline in enumerate(found):
        seen = measured.get(_bag(outline.tags))
        top = seen.top - seen.ground if seen else 0.0
        if top <= 2.5:
            top = today.number(outline.tags.get("height")) or (today.number(outline.tags.get("building:levels")) or 0) * 3.1 + 1.5
        top = min(top, NAVE) if outline.tags["building"] in today.CHURCHES else top
        out.append(House(outline.name, outline.tags, outline.shape, *spots[i].tolist(), int(starts[i]), top if top > 2.5 else 0.0, seen.roof if seen else ""))
    return out


def _bag(tags: dict[str, str]) -> str:
    """The register's number of a building, as the 3D BAG writes it."""
    ref = tags.get("ref:bag", "")
    return f"NL.IMBAG.Pand.{int(ref):016d}" if ref.isdigit() else ""


def _from_neighbours(starts: np.ndarray, spots: np.ndarray) -> None:
    """Houses without a year take the median of the six nearest that have one, if they stand close."""
    known, open_ = np.flatnonzero(starts > 0), np.flatnonzero(starts == 0)
    if not len(open_) or not len(known):
        starts[open_] = UNKNOWN
        return
    away, near = cKDTree(spots[known]).query(spots[open_], k=min(6, len(known)))
    starts[open_] = np.where(away[:, 0] < 150, np.median(starts[known][near], axis=1), UNKNOWN).astype(int)


def look(house: House, rng: np.random.Generator) -> tuple[str, str, float]:
    """A kind, how its roof is, and its height where nobody measured it."""
    area, year, use = house.shape.area, house.start, house.tags["building"]
    home = use in today.HOUSES
    height = house.height or (7.5 if home or area < 110 else 9.0 if use in today.HALLS else 12.0) + float(rng.uniform(-1, 1))
    sloped = "sloped" if house.roof == "slanted" else "flat" if house.roof else ("sloped" if year < 1900 or home else "flat")
    central = np.hypot(house.x, house.y) < 2200
    if use in today.CHURCHES:
        return "church", "sloped", max(height, 9)
    if use in ("industrial", "warehouse", "hangar", "greenhouse", "retail", "supermarket", "commercial") and height < 14 and year > 1860:
        return "hall", "flat", height
    if height < 3.6:
        return "hall", "flat", height
    if height > 40 and year > 1960:
        return ("glass" if rng.random() < 0.6 or year >= 1990 else "slab"), "flat", height
    if year < 1860:
        # Brick houses with a gable to the street, and the warehouses along the water.
        return ("canal" if central or not home else "farm" if area > 250 else "canal"), sloped, height
    if year < 1915:
        if home and not central:
            return "villa", sloped, height
        return ("canal" if height < 11 and area < 140 else "redbrick"), sloped, height
    if year < 1945:
        if home:
            return ("semi" if rng.random() < 0.7 else "villa"), sloped, height
        # The brick blocks of the Amsterdam School and of the 1930s.
        return "council", sloped, height
    if home and height < 11.5:
        return ("semi" if rng.random() < 0.75 else "villa"), sloped, height
    if year < 1980:
        return ("slab" if height > 20 else "flats"), "flat" if height > 14 else sloped, height
    if year > 1990 and height > 18 and rng.random() < 0.35:
        return "glass", "flat", height
    return ("flats" if rng.random() < 0.75 else "slab"), sloped, height


def buildings(found: list[House]) -> list[Building]:
    """Everything that stands today."""
    looks = [look(h, today.dice(h.name + "look")) for h in found]
    out = []
    for group in _joined(found, [(("victorian" if kind in ("villa", "semi") else kind), roof, height) for kind, roof, height in looks]):
        first = found[group[0]]
        kind, roof, _ = looks[group[0]]
        height = float(np.median([looks[i][2] for i in group]))
        far = np.hypot(first.x, first.y) > MIDDLE
        for outline in _outline([found[i].shape for i in group], far=far):
            out.append(drawn(outline, kind, roof, height, first.start, first.name))
    return out


def drawn(outline: shapely.Polygon, kind: str, roof: str, height: float, start: int, name: str, end: int = place.NOW) -> Building:
    building = Building(outline, kind, height, start, end, seed=int(today.dice(name).integers(1, 32000)))
    if roof == "sloped":
        # Narrow houses with a ridge from the street to the back, as steep as the canal houses' roofs.
        building = roofed(building, 1.3 if kind in ("canal", "church") else 0.8)
    # Heights reach to the top of the roof.
    building.height = max(building.height - building.rise * 0.9, 2.6)
    return building
