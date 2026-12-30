"""Today's buildings of Oxford, with the years they were built.

Outlines come from OpenStreetMap, and the heights of eaves and ridges from England's laser survey (lidar.py). Few buildings
have a year there. content/oxford/dated.yaml gives the years of some large ones by their number and those of the colleges'
grounds. Any other takes one by rule from its part of the city, by the share of the houses there that is thought to be from
the years in which that part was built, and further out from the growth of the built-up ground that satellites saw since
1975, or from its size and use. The rules are estimates and can be wrong by decades for a single house.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import (
    CHURCHES,
    HALLS,
    HOUSES,
    SMALL,
    Outline,
    dice,
    number,
    started,
)
from atlas.derivations.cologne.fabric import Reached
from atlas.derivations.oxford import lidar
from atlas.importers.osm import Feature

# Sheds, garages and kiosks are left out: square metres inside the middle of the city and beyond it.
SMALLEST = (30, 55)
LEFT = {"garages", "garage", "construction", "wall", "ruins", "carport", "greenhouse", "tent", "marquee"}
# Satellites saw a hectare built up after this year: the house is that new.
SEEN = 1985
# A roof that rises less than this over its eaves is flat, in metres, and one over a wide building needs more.
FLAT, WIDE = 1.3, 2.6
# A large building of these uses is a hall, unless its walls are this high in metres: then it has floors with windows.
FLOORED = {"yes", "office", "school", "university", "college", "hospital", "retail", "commercial"}
STOREYS = 10
# No wide hall with a flat roof is older than this, and no building of so many square metres among the houses of the town.
HALL, LARGE = 1880, 700
# How far the old town reaches from its middle, in metres on the plane.
MIDDLE, TOWN = (700.0, -450.0), 1100
# Beyond it, the share of houses of each look that count as paved ground. The rest stand in gardens, so that a suburb is grey and green.
PAVED = {"victorian": 0.6, "redbrick": 0.6, "semi": 0.3, "villa": 0.15, "cotswold": 0.2, "plastered": 0.2, "church": 0.0}
# Before this year people built with rubble under stone slates, in the town until the first and in the villages until the second.
STONE = (1730, 1840)


@dataclass
class Zone:
    """A part of the city with the share of its houses of today that are of the years `since`. The others are of the years `later`."""

    name: str
    survived: float
    since: tuple[int, int]
    later: tuple[int, int]
    area: object
    # Whether a college or another large owner has it, whose old buildings are large too.
    owned: bool = False

    def year(self, rng: np.random.Generator) -> int:
        return int(rng.integers(*(self.since if rng.random() < self.survived else self.later)))


def zones(geography: dict) -> list[Zone]:
    return [Zone(e["name"], e["survived"], tuple(e["since"]), tuple(e["later"]), prep(place.area(e["area"]))) for e in geography["zones"]]


def grounds(dated: dict, features: list[Feature]) -> list[Zone]:
    """The colleges and other large owners, whose buildings are of other years than the houses around them."""
    shapes = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    if missing := {e["osm"] for e in dated["grounds"]} - shapes.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    return [Zone(e["name"], e["survived"], tuple(e["since"]), tuple(e["later"]), prep(shapes[e["osm"]]), owned=True) for e in dated["grounds"]]


def outlines(features: list[Feature], taken: set[str], ground: shapely.Geometry, inner: shapely.Geometry) -> list[Outline]:
    """Today's buildings but sheds, garages and the landmarks'. None of them stands on the `ground` of a landmark."""
    near, closed = prep(inner), prep(ground)
    return [o for o in today.outlines(features, taken) if o.tags["building"] not in SMALL and o.tags["building"] not in LEFT
            and o.shape.area >= SMALLEST[0 if near.contains(o.middle) else 1] and not closed.contains(o.shape.representative_point())]


def _by_size(height: float, area: float, use: str, rng: np.random.Generator) -> int:
    """A year that is usual for a building of this size, outside the zones."""
    if use not in HOUSES and area > 700:
        # Halls, shops and schools.
        return int(rng.triangular(1948, 1972, 2020))
    throw = rng.random()
    if use in HOUSES or height < 7:
        return int(rng.integers(1720, 1900)) if throw < 0.14 else int(rng.integers(1920, 1940)) if throw < 0.3 else int(rng.integers(1950, 1990)) if throw < 0.82 else int(rng.integers(1990, 2023))
    return int(rng.triangular(1950, 1968, 2018))


def buildings(rows: list[Outline], data_dir: Path, parts_of_city: list[Zone], reached: Reached, known: dict[str, int | list[int]]) -> list[Building]:
    """Today's buildings with their years, heights and roofs."""
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
    roofs = lidar.roofs([r.shape for r in rows], data_dir)
    out = []
    for row, drawn, (ridge, eaves, _) in zip(rows, seen.tolist(), roofs.tolist(), strict=True):
        own = dice(row.name)
        measured = np.isfinite(ridge)
        walls, rise = _walls(row, ridge, eaves) if measured else (_guessed(row, own), None)
        year = _known(known.get(row.name.split(".")[0]), own) or started(row.tags, own)
        if year is None:
            year = _year(row, next((z for z in parts_of_city if z.area.contains(row.middle)), None), drawn, walls, reached, own)
        kind, flat = looks(row, year, walls, own)
        paved = _town(row) < TOWN or own.random() < PAVED.get(kind, 1.0)
        building = Building(row.shape, kind, walls, year, place.NOW, seed=int(own.integers(1, 32000)), paved=paved)
        if rise is not None:
            flat = rise < (WIDE if row.shape.area > 900 else FLAT)
        if flat and rise:
            building.height = walls + rise
        elif not flat and row.shape.area < 4000:
            building = roofed(building, 0.85)
            if rise is not None and building.rise:
                building.rise = float(np.clip(rise, 1.0, 8.0))
        out.append(building)
    return out


def _town(row: Outline) -> float:
    return float(np.hypot(row.middle.x - MIDDLE[0], row.middle.y - MIDDLE[1]))


def _known(year: int | list[int] | None, rng: np.random.Generator) -> int | None:
    return int(rng.integers(year[0], year[1] + 1)) if isinstance(year, list) else year


def _walls(row: Outline, ridge: float, eaves: float) -> tuple[float, float]:
    """The height of the walls and how far the roof rises over them. The survey's cells of a metre blur the edge of a small house,
    so that the lowest heights in its outline are partly the ground's."""
    low = max(eaves, ridge * (0.55 if row.shape.area < 400 else 0.45))
    return float(np.clip(low, 2.2, 60)), float(max(ridge - low, 0.0))


def _guessed(row: Outline, rng: np.random.Generator) -> float:
    levels = number(row.tags.get("building:levels"))
    if levels and levels < 40:
        return levels * 3.0 + 0.8
    return float(rng.uniform(4.6, 6) if row.shape.area < 400 else rng.uniform(6, 10))


def _year(row: Outline, zone: Zone | None, drawn: int, walls: float, reached: Reached, own: np.random.Generator) -> int:
    """The year of a house without one: by its zone, by the satellites or by its size, and no older than the city there."""
    if zone is not None:
        year = zone.year(own)
        if year < HALL and (_is_hall(row, walls) or (row.shape.area > LARGE and not zone.owned)):
            # A block of shops or offices, or a workshop, took the place of what stood there.
            year = int(own.integers(1955, 1995))
    elif drawn > SEEN:
        year = drawn
    else:
        year = _by_size(walls, row.shape.area, row.tags["building"], own)
    since = reached.year(row.middle)
    return since + int(own.integers(0, 20)) if since is not None and since > year else year


def _is_hall(row: Outline, walls: float) -> bool:
    use = row.tags["building"]
    return (use in HALLS or (use in FLOORED and row.shape.area > 2500)) and not (use in FLOORED and walls >= STOREYS)


def looks(row: Outline, year: int, walls: float, rng: np.random.Generator) -> tuple[str, bool]:
    """A kind, and whether its roof is flat where nobody measured it."""
    use, area = row.tags["building"], row.shape.area
    if use in CHURCHES:
        return "church", False
    if year >= HALL and _is_hall(row, walls):
        return "hall", True
    town = _town(row) < TOWN
    if year < STONE[0 if town else 1]:
        return "cotswold" if rng.random() < 0.72 else "plastered", False
    if year < 1840:
        return "georgian" if rng.random() < 0.7 else "cotswold", False
    if year < 1915:
        # Yellow and red brick in rows, and the large houses of North Oxford in gardens.
        return ("villa" if area > 190 and use in HOUSES else "victorian" if rng.random() < 0.62 else "redbrick"), False
    if use in HOUSES or (area < 170 and walls < 7.5):
        return "semi", False
    if year < 1950:
        return ("cotswold" if town and rng.random() < 0.5 else "redbrick"), False
    return ("slab" if walls > 24 else "flats"), year > 1960 and rng.random() < 0.6
