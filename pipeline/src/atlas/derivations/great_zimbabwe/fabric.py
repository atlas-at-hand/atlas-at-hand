"""The houses of Great Zimbabwe and of the homesteads around it before ours, which are nearly all estimates.

They are round, of clay (daga) on a frame of poles under a cone of thatch, some 3 to 6 metres across, and stand in groups of three
to five with yards between them. The ground that people lived on in each period is drawn by hand in content/great_zimbabwe/geography.yaml
after a published survey of floors and heaps (`towns`), with the share of its lots built on in each year (city/quarters.py). The
homesteads of the countryside (`homesteads`) lie where chance puts them, but for those of the 1800s that a book of 1905
names (`villages`). Each has a few houses in a ring and a pen of poles for the cattle.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.quarters import laid_out, quarters

# Clay and poles last a lifetime at most.
LASTS = (35, 90)
LOT = 170
# How steep a cone of thatch is, rise over run.
PITCH = 1.05
# Houses built anew when the place changed hands or the ground was cleared.
TURNS = (900, 1100, 1450, 1700, 1835, 1902)
# Homesteads keep off ground steeper than this, rise over run.
STEEP = 0.22
# No house stands on a cliff. Inside the city, terraces made steeper slopes level.
CLIFF = 0.75
# How far apart the middles of groups of houses are, in metres.
GROUP = 32


def hut(x: float, y: float, radius: float, start: int, end: int, rng: np.random.Generator) -> Building:
    """A round house. Twelve sides are round enough from where one looks at it."""
    turn = rng.uniform(0, np.pi / 6)
    angles = turn + np.arange(12) * np.pi / 6
    shape = shapely.Polygon(np.column_stack([x + radius * np.cos(angles), y + radius * np.sin(angles)]))
    return roofed(Building(shape, "hut", rng.uniform(1.7, 2.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), PITCH)


def towns(geography: dict, closed: BaseGeometry, heights: ground.Ground, seed: int = 1450) -> list[Building]:
    """The settled ground of each period, inside the stone walls and outside them."""
    def build(_quarter, lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        middle = lot.representative_point()
        room = min(np.sqrt(lot.area) / 2 - 0.4, 3.1)
        return hut(middle.x, middle.y, max(1.5, rng.uniform(0.62, 1.0) * room), start, end, rng)

    made = laid_out(quarters(geography["towns"], lot=LOT), closed, [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=900, lasts=LASTS, ranks=clusters, gap=6)
    return [b for b in made if slope(heights, *b.shape.centroid.coords[0], by=15) < CLIFF]


def clusters(_quarter, lots: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
    """Ranks that fill a quarter group by group, so that a few houses stand close together with open ground between the groups."""
    if not lots:
        return np.empty(0)
    at = np.array([lot.centroid.coords[0] for lot in lots])
    cells = {tuple(c): rng.random() for c in np.unique(np.round(at / GROUP).astype(int), axis=0)}
    mixed = np.array([cells[tuple(c)] for c in np.round(at / GROUP).astype(int)]) + rng.uniform(0, 0.55, len(lots))
    return (np.argsort(np.argsort(mixed)) + rng.random(len(lots))) / len(lots)


def homesteads(geography: dict, water: BaseGeometry, near: BaseGeometry, heights: ground.Ground, seed: int = 1200) -> tuple[list[Building], list[dict], list[dict]]:
    """The farmers' homes around the city in every age, with their cattle pens as lines, and the place and years of each."""
    rng = np.random.default_rng(seed)
    sites = [(*place.spot(v["at"]), place.year(v["from"]), place.year(v["to"]), v["huts"]) for v in geography["villages"]]
    wet, town = prep(water.buffer(40)), prep(near.buffer(120))
    for age in geography["homesteads"]:
        made = 0
        while made < age["count"]:
            x, y = rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, 2)
            at = shapely.Point(x, y)
            # Most farmers lived south and west of the hill, on the light soils between the granite hills.
            if rng.random() > (0.45 if y > 2500 else 1.0) or town.contains(at) or wet.contains(at) or slope(heights, x, y) > STEEP:
                continue
            made += 1
            start, end = int(rng.integers(*age["from"])), int(rng.integers(*age["to"]))
            sites.append((x, y, start, end, int(rng.integers(3, 8))))
    houses, pens, places = [], [], []
    for x, y, start, end, count in sites:
        radius = 7 + count * 1.5
        first = rng.uniform(0, 2 * np.pi)
        for i in range(count):
            angle = first + i * 2 * np.pi / count + rng.normal(0, 0.12)
            r = radius * rng.uniform(0.85, 1.15)
            begun = start
            while end - begun >= 12:
                until = end if end - begun < LASTS[1] else begun + int(rng.integers(*LASTS))
                houses.append(hut(x + np.cos(angle) * r, y + np.sin(angle) * r, rng.uniform(1.6, 2.9), begun, until, rng))
                begun = until
        away = first + np.pi / count
        pens.append(pen(x + np.cos(away) * (radius + 13), y + np.sin(away) * (radius + 13), rng.uniform(5, 9), start, end, heights, rng))
        places.append({"at": (x, y), "from": start, "to": end})
    return houses, pens, places


def slope(heights: ground.Ground, x: float, y: float, by: float = 40.0) -> float:
    z = heights.at(np.array([x - by, x + by, x, x]), np.array([y, y, y - by, y + by]))
    return float(np.hypot(z[1] - z[0], z[3] - z[2]) / (2 * by))


def pen(x: float, y: float, radius: float, start: int, end: int, heights: ground.Ground, rng: np.random.Generator) -> dict:
    """A cattle pen of poles and thorn, with a gap to go in by."""
    angles = rng.uniform(0, 2 * np.pi) + np.linspace(0.25, 2 * np.pi, 11)
    points = np.column_stack([x + radius * np.cos(angles), y + radius * np.sin(angles)])
    base = heights.at(points[:, 0], points[:, 1])
    return {"kind": "wall", "name": "Cattle pen", "from": start, "to": end, "width": 0.5, "height": 1.5, "surface": "wood",
            "points": np.round(np.column_stack([points, base - 0.4, base + 1.4]), 1).tolist()}


def before(standing: list[Building], site: BaseGeometry, seed: int = 1890) -> list[Building]:
    """The huts that stood before many of today's houses, from the time the reserves filled up."""
    rng = np.random.default_rng(seed)
    shapely.prepare(site)
    out = []
    for b in standing:
        at = b.shape.centroid
        if b.shape.area > 90 or site.contains(at) or b.start < 1935 or rng.random() > (0.12 if at.y > 2500 else 0.4):
            continue
        start = int(rng.triangular(1890, 1945, 1965))
        if b.start - start >= 15:
            out.append(hut(at.x, at.y, rng.uniform(1.8, 2.8), start, b.start, rng))
    return out
