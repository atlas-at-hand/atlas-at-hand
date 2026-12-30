"""The houses of Aksum and of the country around it before ours, which are nearly all estimates.

Archaeologists dug up palaces and few common houses. Those of the ancient city were of field stones in clay, with straight walls, one or
two rooms and a yard, under flat roofs of earth or under thatch, and some were round. Travellers of the 19th century found nearly all houses
round, under thatch. The ground that people lived on in each period is drawn by hand in content/aksum/geography.yaml (`towns`),
with the share of its lots built on in each year (city/quarters.py). The homesteads of the countryside (`homesteads`) lie
where chance puts them, on ground that is level enough, but for the villages that today's map names (`villages`).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import ground, place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.quarters import laid_out, quarters
from atlas.derivations.great_zimbabwe.fabric import clusters, hut, slope

# Stone walls in clay last a few generations.
LASTS = (45, 140)
LOT = 300
# Houses built anew when the place changed hands or was burned.
TURNS = (-100, 640, 960, 1535, 1611, 1678)
# The army of Imam Ahmad burned the town in BURNED, and people built again from BACK on. This share of the houses lasted or was built anew at once.
BURNED, BACK, SPARED = 1535, 1575, 0.1
# The share of houses that were round, by year.
ROUND = ((-800, 0.35), (300, 0.12), (650, 0.2), (1000, 0.45), (1500, 0.55), (1620, 0.8), (1850, 0.9), (1920, 0.75))
# Rise over run: homesteads keep off steeper ground, and no house stands on a slope above the second.
STEEP, CLIFF = 0.16, 0.42


def stone_house(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building | None:
    """A house of field stones along the back of its yard, flat-roofed or thatched."""
    corners = box_around(lot)
    a, b = corners[1] - corners[0], corners[2] - corners[1]
    long, wide = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a)
    length, width = np.hypot(*long), np.hypot(*wide)
    deep = min(rng.uniform(4.2, 6.5), width * 0.62)
    across = min(rng.uniform(6.5, 13), length * 0.86)
    if min(deep, across) < 2.8:
        return None
    u, v = long / length, wide / width
    middle = corners.mean(axis=0) + u * rng.uniform(-0.5, 0.5) * (length * 0.86 - across) + v * rng.choice([-1, 1]) * (width * 0.92 - deep) / 2
    shape = shapely.Polygon([middle + sx * u * across / 2 + sy * v * deep / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    if not lot.buffer(1).contains(shape):
        middle = np.array(lot.centroid.coords[0])
        shape = shapely.affinity.scale(shapely.Polygon([middle + sx * u * across / 2 + sy * v * deep / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), 0.8, 0.8)
    shape = shapely.geometry.polygon.orient(shape)
    seed = int(rng.integers(1, 32000))
    if rng.random() < 0.62:
        return Building(shape, "mudbrick", rng.uniform(2.6, 3.4) * (2 if rng.random() < 0.12 else 1), start, end, seed=seed, paved=False)
    return roofed(Building(shape, "inca", rng.uniform(2.2, 2.9), start, end, seed=seed, paved=False), 0.75)


def towns(geography: dict, closed: BaseGeometry, heights: ground.Ground, seed: int = 340) -> list[Building]:
    """The settled ground of each period."""
    def build(_quarter, lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        house = None if rng.random() < np.interp(start, *zip(*ROUND, strict=True)) else stone_house(lot, start, end, rng)
        if house is None:
            at = lot.representative_point()
            house = hut(at.x, at.y, float(np.clip(np.sqrt(lot.area) / 2 - 1, 1.7, rng.uniform(2.2, 3.4))), start, end, rng)
        return house

    made = laid_out(quarters(geography["towns"], lot=LOT), closed, [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=1500, lasts=LASTS, ranks=clusters, gap=4)
    spared = np.random.default_rng(seed + 1).random(len(made)) < SPARED
    made = [replace(b, end=BURNED) if b.start < BURNED < b.end and not kept else b for b, kept in zip(made, spared, strict=True) if kept or not BURNED <= b.start < BACK]
    return [b for b in made if slope(heights, *b.shape.centroid.coords[0], by=15) < CLIFF]


def homesteads(geography: dict, water: BaseGeometry, near: BaseGeometry, heights: ground.Ground, seed: int = 1270) -> tuple[list[Building], list[dict]]:
    """The farmers' homes around the city in every age, and the place and years of each."""
    rng = np.random.default_rng(seed)
    sites = [(*place.spot(v["at"]), place.year(v["from"]), place.year(v["to"]), v["houses"]) for v in geography["villages"]]
    wet, town = prep(water.buffer(40)), prep(near.buffer(120))
    for age in geography["homesteads"]:
        made = 0
        while made < age["count"]:
            x, y = rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, 2)
            at = shapely.Point(x, y)
            if town.contains(at) or wet.contains(at) or slope(heights, x, y) > STEEP:
                continue
            made += 1
            sites.append((x, y, int(rng.integers(*age["from"])), int(rng.integers(*age["to"])), int(rng.integers(3, 8))))
    houses, places = [], []
    for x, y, start, end, count in sites:
        reach = 9 + count * 1.9
        for i in range(count):
            angle = i * 2.4 + rng.normal(0, 0.2)
            r = reach * np.sqrt((i + 0.6) / count) * 1.2
            hx, hy, begun = x + np.cos(angle) * r, y + np.sin(angle) * r, start
            while end - begun >= 12:
                until = end if end - begun < LASTS[1] else begun + int(rng.integers(*LASTS))
                lot = place.rectangle(hx, hy, 13, 9, rng.uniform(0, 180))
                house = None if rng.random() < np.interp(begun, *zip(*ROUND, strict=True)) else stone_house(lot, begun, until, rng)
                houses.append(house or hut(hx, hy, rng.uniform(2.0, 3.0), begun, until, rng))
                begun = until
        places.append({"at": (x, y), "from": start, "to": end})
    return houses, places


def walls(geography: dict, heights: ground.Ground) -> list[dict]:
    """Walls as lines: the terrace of the stelae and the walls around the church."""
    out = []
    for w in geography["walls"]:
        points = np.array(place.line(w["points"]).segmentize(15).coords)
        base = heights.at(points[:, 0], points[:, 1])
        out.append({"kind": "wall", "name": w["name"], "from": place.year(w["from"]), "to": place.year(w["to"]), "width": w["width"], "height": w["height"], "surface": w["surface"],
                    "joined": True, "points": np.round(np.column_stack([points, base - 1.5, base + w["height"]]), 1).tolist()})
    return out
