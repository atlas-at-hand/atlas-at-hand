"""The houses of Washington, Georgetown and Alexandria before today's, of which nobody knows each, so they are estimates.

Most streets of L'Enfant's plan and of the two older towns still run where they did, so the houses before today's stand
in rows along today's streets, from the year the town reached a place (`growth` in content/washington/geography.yaml),
as London's do (london/fabric.py). Each stands until a building of today takes its ground. Where a whole quarter was
cleared, as Southwest in the 1950s, streets by rule take the place of the lost ones (`lost`). Houses in the corridors
burned in 1968 end then. The villages and the towns of the Nacotchtank are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.london import fabric as london
from atlas.derivations.paris.fabric import until
from atlas.importers.osm import Feature

# Metres along the street and behind it: of a house in the old towns and the middle, and of one farther out.
NEAR, FAR = (7.0, 11.0), (14.0, 10.0)
# An old house that a building of today replaced within so many years was hardly there: the street was first built up
# with today's houses, and it is left out.
SHORT = 25
# Houses of wood came first in the new city, and brick ones took their place.
TIMBER = (35, 80)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, standing: list[Building], seed: int = 1800) -> list[Building]:
    """The houses along today's streets of the towns before today's, until a building of today takes their ground."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    lost = shapely.union_all([place.area(a) for a in geography["lost"]["areas"]])
    parks = prep(green.difference(lost))
    cleared = [(place.year(c["year"]), prep(place.area(c["area"]))) for c in geography["cleared"]]
    out: list[Building] = []
    for block in london.blocks(features, geography, closed):
        middle = block.representative_point()
        first = growth.year(middle)
        if first is None:
            continue
        away = float(np.hypot(middle.x, middle.y))
        size = NEAR if first < 1830 or away < 3500 else FAR
        own = int(rng.integers(0, 20))
        for shape in london.rows(block, *size, rng):
            at = shape.centroid
            if parks.contains(at):
                continue
            reached = growth.year(at) or last
            start = min(max(reached, first + own), last)
            end = next((year for year, area in cleared if area.contains(at)), place.NOW)
            out += _lot(shape, start, end, away, rng)
    old = until(out, standing, [])
    return [b for b in old if b.end - b.start >= SHORT or b.end < place.NOW and b.end - b.start >= 8 and b.kind == "wooden"]


def _lot(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator) -> list[Building]:
    """A house of wood first where the town is young, then one of brick that stands until it is replaced."""
    out = []
    if start < 1840 and rng.random() < 0.55:
        lasts = int(rng.integers(*TIMBER))
        out.append(_house(shape, start, min(start + lasts, end), away, rng, "wooden"))
        start += lasts
    if end - start >= 4:
        out.append(_house(shape, start, end, away, rng, "georgian" if start < 1850 else "victorian"))
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, kind: str) -> Building:
    if kind == "wooden":
        height, pitch = rng.uniform(5.5, 8), 0.7
    elif kind == "georgian":
        height, pitch = rng.uniform(7.5, 11) if away < 4000 else rng.uniform(6, 9), 0.6
    else:
        height, pitch = rng.uniform(9, 13) if away < 4000 else rng.uniform(7.5, 10), 0.0
    building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    return roofed(building, pitch) if pitch else building


def burned(old: list[Building], geography: dict, seed: int = 1968) -> list[Building]:
    """Houses in the corridors burned in April 1968 end then, where they stood until later."""
    rng = np.random.default_rng(seed)
    for entry in geography["burned"]:
        area, year = prep(place.area(entry["area"])), place.year(entry["year"])
        for b in old:
            if b.start < year < b.end and area.contains(b.shape.centroid) and rng.random() < entry.get("share", 0.6):
                b.end = year
    return [b for b in old if b.end - b.start >= 4]


def towns(geography: dict, closed: BaseGeometry, seed: int = 1608) -> list[Building]:
    """The villages of the Nacotchtank and the hamlets and villages around the city, laid out by rule."""
    found = []
    for entry in geography["villages"]:
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        shape = place.area(entry["area"]) if "area" in entry else shapely.Point(place.spot(entry["at"])).buffer(entry["radius"], 16)
        found.append(Quarter(entry["name"], shape, years, shares, entry.get("lot", 600)))
    kinds = {entry["name"]: entry.get("kind", "village") for entry in geography["villages"]}
    return laid_out(found, closed, [], lambda q, shape, start, end, rng: _village(kinds[q.name], shape, start, end, rng),
                    turns=(), rng=np.random.default_rng(seed), lot=600, lasts=(25, 60))


def _village(kind: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if kind == "native":
        # A house of bent saplings under bark or mats, longer than wide.
        x, y = shape.centroid.coords[0]
        house = place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(7, 14), rng.uniform(0, 180))
        return roofed(Building(shapely.geometry.polygon.orient(house), "hut", rng.uniform(2.6, 3.4), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.2)
    part = london.part(shape, rng)
    kind = "wooden" if start < 1850 or rng.random() < 0.6 else "semi"
    return roofed(Building(part, kind, rng.uniform(5, 8), start, end, seed=int(rng.integers(1, 32000))), 0.7)
