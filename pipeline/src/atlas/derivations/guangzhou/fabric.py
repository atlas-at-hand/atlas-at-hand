"""The houses of Guangzhou before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Clay models from the tombs of the Han show houses on posts over the pens of the animals. The people of the Tang town
lived in houses of bamboo and thatch until the governor Song Jing had them taught to fire tiles, about 716. From the Song
on the houses are of timber and brick under grey tiles. The merchants' suburbs have the narrow deep houses that the
Cantonese call bamboo houses, cut along today's lanes (hanoi/fabric.py). After the walls came down, the city cut wide
streets from 1918 on, and rows of shops with arcades over the pavement, called qilou, rose along them.

The people of the boats lived on the river in rows of sampans, moored to the bank of each age.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.bangkok.fabric import _bank, _box, stilt
from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import FLAT, Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.hanoi import fabric as hanoi
from atlas.derivations.kyoto.fabric import burned
from atlas.importers.osm import Feature

# The fall of the Song, the walls of 1380, the sack of 1650 and the bombs of 1938: houses changed with each.
TURNS = (1278, 1380, 1650, 1938)
LOT = 280
LASTS = (110, 260)
# Until this year the houses are of posts and thatch, and until the next most are of earth under tiles.
TILES, BRICK = 716, 971
# Farms among the fields: from and until when, how many, and the length of their sides.
FARMS = (((-200, 700, 1278, 1400), 90, (9, 14)), ((1000, 1600, 1930, 1990), 340, (10, 16)))
# Half the width of the streets that got arcades, in metres, by their kind today, and how deep the shops are.
HALF_WIDTH, SHOPS_DEEP = {"primary": 11.0, "secondary": 9.0, "tertiary": 7.0}, (14.0, 19.0)
# Three to five shops under one roof line, each about four metres and a half wide.
ROW = (13.0, 23.0)
# Sampans lie this far apart along the bank, in metres, in rows this far apart.
MOORED, ROWS_APART = (6.0, 12.0), 11.0


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "villa":
        # The villas of returned emigrants, of red brick with balconies.
        return roofed(Building(hanoi.inner(shape, 0.32, long=1.25), "villa", rng.choice([7.5, 10.5]), start, end, seed=seed, paved=False), 0.5)
    if start < TILES:
        return stilt(hanoi.inner(shape, 0.36, long=1.6), start, end, rng, 0.12)
    if start < BRICK:
        return beijing.house("rammed", shape, start, end, rng) if throw < 0.6 else stilt(hanoi.inner(shape, 0.36, long=1.6), start, end, rng, 0.3)
    if start >= 1915 and style in ("tube", "town"):
        # Brick and concrete, two to four floors.
        return roofed(Building(shape, "plastered", rng.choice([7.0, 10.2, 13.0], p=[0.45, 0.4, 0.15]), start, end, seed=seed), 0.3)
    if style == "tube":
        # Narrow houses of grey brick, more of them with an upper floor in the rich years after 1700.
        high = rng.uniform(6.4, 8.2) if throw < (0.5 if start > 1700 else 0.2) else rng.uniform(4.2, 5.2)
        return roofed(Building(shape, "siheyuan", high, start, end, seed=seed), 0.55)
    around = shape.area > 170 and rng.random() < 0.5
    high = rng.uniform(6.2, 7.6) if throw < 0.18 else rng.uniform(4.0, 5.2)
    return roofed(Building(courtyard(shape, 5) if around else shape, "siheyuan", high, start, end, seed=seed), 0.55)


def _tube(entry: dict) -> bool:
    return entry["styles"][-1][1] == "tube"


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 214) -> list[Building]:
    """The quarters of the city. Merchants' streets are cut into deep narrow lots along today's lanes, the others laid out between them."""
    rng = np.random.default_rng(seed)
    entries = geography["towns"]
    styles = {e["name"]: "tube" if _tube(e) else "villa" if e["styles"][-1][1] == "villa" else "town" for e in entries}
    found = quarters(entries, lot=LOT)
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), half=2.0)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            # What stands at the end of the levels stays until a building of today takes its place.
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    def court(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house("town", shape, start, place.NOW if end >= quarter.years[-1] else end, rng)

    out = laid_out([q for q in found if styles[q.name] != "tube"], shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS, rng=rng, lot=LOT,
                   block=2400, lasts=LASTS)
    for i, quarter in enumerate(found):
        if styles[quarter.name] == "tube":
            rows = hanoi._tubes(quarter, hanoi.lanes(features, quarter.area), closed, rng, seed + i, TURNS, made=house)
            # Where today's map has no lanes, in the middle of large blocks, courts fill the ground.
            taken = shapely.union_all([closed, lanes_, shapely.union_all([b.shape for b in rows]).buffer(1.5, quad_segs=1)])
            out += rows + laid_out([quarter], taken, geography["gardens"], court, turns=TURNS, rng=rng, lot=LOT, block=2400, lasts=LASTS)
    return fires(out, geography["fires"], np.random.default_rng(seed + 1))


def fires(houses: list[Building], entries: list[dict], rng: np.random.Generator) -> list[Building]:
    """Kyoto's fires, each of which took only a share of the houses in its area."""
    for entry in entries:
        met = rng.random(len(houses)) < entry["share"]
        houses = [*(b for b, m in zip(houses, met, strict=True) if not m), *burned([b for b, m in zip(houses, met, strict=True) if m], [entry], rng)]
    return houses


def _arcaded(geography: dict, features: list[Feature]) -> list[tuple[shapely.LineString, float, int, float]]:
    """The streets with arcades: each line, half its width, the year most of it was rebuilt, and the share that stands today."""
    area = place.area(geography["arcades"]["area"])
    named = {name: (e["year"], e["stays"]) for e in geography["arcades"]["streets"] for name in e["names"]}
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("name") not in named or "highway" not in f.tags or f.tags.get("bridge") or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape)
        if line.length > 12 and area.contains(line.centroid):
            out.append((line, HALF_WIDTH.get(f.tags["highway"], 5.5), *named[f.tags["name"]]))
    return out


def arcades(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1918) -> list[Building]:
    """Rows of shops of three to five floors, their upper floors over the pavement, along the streets rebuilt in the 1920s and 1930s."""
    rng = np.random.default_rng(seed)
    streets = _arcaded(geography, features)
    # Every street keeps its own ground free of the rows of the next.
    ways = shapely.union_all([line.buffer(half - 1, cap_style="flat") for line, half, _, _ in streets])
    side_streets = hanoi.lanes(features, ways.buffer(30))
    ways = shapely.union_all([ways, *(lane.buffer(2.2, cap_style="flat") for lane in side_streets), closed])
    shapely.prepare(ways)
    out: list[Building] = []
    grid: dict[tuple[int, int], list[shapely.Polygon]] = {}
    for line, half, year, _ in streets:
        for side in (1, -1):
            at = rng.uniform(0, 4)
            while at < line.length - 8:
                wide, deep = min(rng.uniform(*ROW), line.length - at), rng.uniform(*SHOPS_DEEP)
                part = substring(line, at, at + wide)
                at += wide + (0.0 if rng.random() < 0.8 else rng.uniform(2, 4))
                p, q = np.array(part.coords[0]), np.array(part.coords[-1])
                along = float(np.arctan2(*(q - p)[::-1]))
                if np.hypot(*(q - p)) < 8:
                    continue
                shape = _box(*((p + q) / 2), along, float(np.hypot(*(q - p))), deep, side * (half + deep / 2))
                cell = tuple((np.array(shape.centroid.coords[0]) // 60).astype(int))
                beside = [s for dx in (-1, 0, 1) for dy in (-1, 0, 1) for s in grid.get((cell[0] + dx, cell[1] + dy), [])]
                if ways.intersects(shape.buffer(-0.5)) or any(s.intersection(shape).area > 6 for s in beside):
                    continue
                grid.setdefault(cell, []).append(shape)
                height = float(rng.choice([9.6, 12.8, 16.0], p=[0.35, 0.5, 0.15]))
                out.append(Building(shape, "plastered", height, year + int(rng.integers(-4, 6)), place.NOW, seed=int(rng.integers(1, 32000))))
    return out


def kept(today: list[Building], geography: dict, features: list[Feature], seed: int = 1926) -> list[Building]:
    """Today's houses on the arcaded streets that still are the arcades: as many of the lower ones as each street kept."""
    rng = np.random.default_rng(seed)
    streets = _arcaded(geography, features)
    tree = shapely.STRtree([line.buffer(half + 10, cap_style="flat") for line, half, _, _ in streets])
    which, street = tree.query([b.shape.centroid for b in today], predicate="within")
    first = dict(zip(which[::-1].tolist(), street[::-1].tolist(), strict=True))
    for i, s in sorted(first.items()):
        house = today[i]
        _, _, year, stays = streets[s]
        if house.height < 20 and house.shape.area < 900 and house.start > 1911 and rng.random() < stays:
            house.kind, house.height, house.start = "plastered", float(rng.choice([9.6, 12.8, 16.0], p=[0.35, 0.5, 0.15])), year + int(rng.integers(-4, 6))
            house.roof, house.rise, house.inset = FLAT, 0.0, 0.0
    return today


def boats(geography: dict, water: shores.Waters, seed: int = 1650) -> list[Building]:
    """Sampans under roofs of mats, moored in rows along the banks of each age."""
    rng = np.random.default_rng(seed)
    entry = geography["boats"]
    zone = place.area(entry["area"])
    years, shares = np.array([place.year(y) for y, _ in entry["levels"]]), np.array([s for _, s in entry["levels"]], float)
    out = []
    since = int(years[0])
    for until, wet in [*water.ages, (place.NOW, water.today)]:
        last = min(until, int(years[-1]))
        if last <= since:
            continue
        # Only the river, not the moats and lakes: a moored row needs room on the water.
        river = wet.buffer(-40).buffer(41).intersection(wet)
        inside = (years > since) & (years < last)
        at = np.concatenate([[since], years[inside], [last]])
        quarter = Quarter("boats", zone, at, np.interp(at, years, shares), LOT, 2)
        rows = [n for y, n in entry["deep"] if place.year(y) <= since][-1]
        for row in range(rows):
            out_from = 6.0 + row * ROWS_APART
            for x, y, along in _bank(river, zone, MOORED, -out_from, rng):
                shape = _box(x + rng.normal(0, 1.5), y + rng.normal(0, 1.5), along + np.pi / 2 + rng.normal(0, 0.12), rng.uniform(6.5, 10), rng.uniform(2.2, 3.2))
                for start, end in quarter.spans(rng.random() * (1 + 0.35 * row), rng):
                    end = min(end, last)
                    if end - start >= 3:
                        out.append(roofed(Building(shape, "kayabuki", rng.uniform(1.6, 2.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.6))
        since = until + 1
    return out


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1273) -> list[Building]:
    """Villages at the places that keep their names, by Beijing's rules, with the houses of the delta."""
    made = beijing.villages(geography, closed, features, seed)
    rng = np.random.default_rng(seed)
    return [house("village", b.shape, b.start, b.end, rng) for b in made]


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms among the rice fields, the mulberry dikes and the fruit groves around the city."""
    rng = np.random.default_rng(1085)
    return [house("village", farm.shape, farm.start, farm.end, rng) for farm in farms(water, near, FARMS, seed=1085)]
