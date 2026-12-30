"""Trees of Olympia: the holy grove, the pines on the hill of Kronos, the planes along the Kladeos, and the olives of the valley.

Pausanias names plane trees in the grove (5.27.11) and the wild olive of the crowns (5.15.3). Nobody mapped trees of the past, so where each stands is
chance. Today's woods and groves are the map's, and those that burned in August 2007 stand low again, by estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods
from atlas.derivations.delhi.trees import dry
from atlas.derivations.delphi.trees import outlines
from atlas.importers.osm import Feature

GROUPS = 9_000
# Square metres for each tree in a wood and in a grove.
WOOD, GROVE = 85.0, 95.0
STEEP = 0.8


def outside(rows: np.ndarray, land: list[tuple[shapely.Geometry, int, int]]) -> np.ndarray:
    """The trees that stand on none of these pieces of land in its years."""
    keep = np.ones(len(rows), bool)
    for shape, start, end in land:
        shapely.prepare(shape)
        keep &= ~((rows[:, 4] < end) & (rows[:, 5] > start) & shapely.contains_xy(shape, rows[:, 0], rows[:, 1]))
    return rows[keep]


def plant(features: list[Feature], green: list, waters, buildings: list[Building], standing: list[Building], geography: dict, heights, old) -> tuple[np.ndarray, np.ndarray]:
    """The single trees, and the stands of the woods and groves. Trees stand on today's ground, so none is planted where mud lies on that of its time."""
    trees, woods, groves = Planting(waters.today, buildings, seed=2007), Woods(WOOD), Woods(GROVE)
    rng = trees.rng
    now, first = place.NOW, place.here().first
    altis, kronion = place.area(geography["altis"]), place.area(geography["kronion"])
    dug, silted = place.area(geography["floor"]["dug"]), place.area(geography["floor"]["silted"])
    fire, burned = geography["burned"]["year"], place.area(geography["burned"]["area"])
    mapped = shapely.union_all(outlines(features, "natural", "wood")).difference(kronion.union(dug))
    for wood, part_burned in ((mapped.difference(burned), False), (mapped.intersection(burned), True)):
        for part in place.polygons(wood):
            if part.area < 1500:
                continue
            kinds = {"pine": 0.75, "round": 0.25}
            before = len(woods.rows)
            woods.close(trees, part.simplify(4), kinds, first, now + 60, (8, 15))
            if part_burned:
                # The fire took them all in one day.
                woods.rows[before:] = [(*row[:6], row[6], fire) for row in woods.rows[before:] if row[6] < fire]
                woods.close(trees, part.simplify(4), kinds, fire + 4, now + 60, (2.5, 5))
    for part in place.polygons(shapely.union_all(outlines(features, "landuse", "orchard")).difference(mapped.union(silted))):
        groves.close(trees, part, {"olive": 1.0}, int(rng.integers(1650, 1900)), now + 60, (4, 6.5))
    trees.parks([(s, d * 2) for s, d in green if s.area < 60_000 and not mapped.contains(s.centroid) and not dug.intersects(s)], {"pine": 0.4, "round": 0.4, "olive": 0.2})

    def scattered(area: shapely.Geometry, each: float, kinds: dict[str, float], start: int, end: int, tall: tuple[float, float], spread: int = 40) -> None:
        x0, y0, x1, y1 = area.bounds
        spots = rng.uniform((x0, y0), (x1, y1), (int((x1 - x0) * (y1 - y0) / each), 2))
        for x, y in spots[shapely.contains_xy(area, spots[:, 0], spots[:, 1])]:
            trees.add(x, y, rng.uniform(*tall), rng.choice(list(kinds), p=list(kinds.values())), start + int(rng.integers(0, spread)), end - int(rng.integers(0, spread)))

    # The grove: wild olives and planes, thinner once temples and gifts filled it.
    scattered(altis, 150, {"olive": 0.55, "round": 0.45}, first, -560, (5, 12))
    scattered(altis, 230, {"olive": 0.5, "round": 0.5}, -600, 440, (5, 13))
    # Among the ruins the diggers' heirs let Judas trees, olives and pines grow.
    scattered(dug.buffer(-6), 520, {"round": 0.6, "olive": 0.25, "pine": 0.15}, 1895, now + 90, (4, 9))
    # The hill of Kronos: wooded in antiquity as in 1900, burned in 2007 and planted again.
    scattered(kronion, 60, {"pine": 0.8, "round": 0.2}, first, fire + 20, (7, 14), 20)
    scattered(kronion, 45, {"pine": 0.6, "olive": 0.2, "round": 0.2}, fire + 3, now + 90, (1.8, 4), 4)

    # Planes and willows along both rivers of today.
    for entry in geography["kladeos"]:
        line = place.line(entry["points"])
        level = lambda x, y, last=place.year(entry["to"]) > 1000: abs(float(heights.at(np.array([x]), np.array([y]))[0] - old.at(np.array([x]), np.array([y]))[0])) < 0.8 or last  # noqa: E731
        for along in np.arange(20, line.length, 13):
            at = line.interpolate(along)
            for side in (-1, 1):
                x, y = at.x + side * rng.uniform(9, 20), at.y + rng.uniform(-7, 7)
                if rng.random() < 0.6 and level(x, y):
                    trees.add(x, y, rng.uniform(6, 14), "round", max(place.year(entry["from"]), first), min(place.year(entry["to"]), now + 60) if place.year(entry["to"]) < now else now + 60)

    # Olives, oaks and pines over the hills and the edges of the valley.
    for shape in (silted, dug, mapped, burned):
        shapely.prepare(shape)
    spots = rng.uniform(-place.HALF, place.HALF, (GROUPS, 2))
    x, y = spots.T
    level = heights.at(x, y)
    steep = np.hypot(heights.at(x + 25, y) - heights.at(x - 25, y), heights.at(x, y + 25) - heights.at(x, y - 25)) / 50
    keep = (steep < STEEP) & ~shapely.contains_xy(mapped, x, y) & ~shapely.contains_xy(silted, x, y) & ~shapely.contains_xy(dug, x, y) & ~shapely.contains_xy(kronion, x, y)
    on_plain = steep < 0.03
    for (px, py), flat, in_fire in zip(spots[keep], on_plain[keep].tolist(), shapely.contains_xy(burned, x, y)[keep].tolist(), strict=True):
        if flat and rng.random() < 0.6:
            continue
        wild = "pine" if rng.random() < 0.55 else "round"
        spans = [(first, int(rng.integers(-1200, -500)), wild), (int(rng.integers(-800, -300)), int(rng.integers(1750, 1950)), "olive" if rng.random() < 0.4 else wild)]
        if rng.random() < 0.65:
            spans.append((int(rng.integers(1880, 1960)), fire if in_fire else now, "olive" if rng.random() < 0.65 else wild))
        for dx, dy in rng.normal(0, 34, (int(rng.integers(4, 9)), 2)):
            if silted.contains(shapely.Point(px + dx, py + dy)):
                continue
            for start, end, name in spans:
                if end - start > 40:
                    trees.add(px + dx, py + dy, rng.uniform(4, 6.5) if name == "olive" else rng.uniform(5, 11), name, start, end)
    # Trees by the houses of today.
    for b in standing:
        if b.kind in ("plastered", "villa", "neoclassical") and rng.random() < 0.4:
            cx, cy = b.shape.centroid.coords[0]
            a, r = rng.uniform(0, 2 * np.pi), rng.uniform(8, 16)
            trees.add(cx + np.cos(a) * r, cy + np.sin(a) * r, rng.uniform(3, 8), rng.choice(["round", "olive", "cypress"], p=[0.6, 0.3, 0.1]), max(b.start, 1900), now)
    return dry(trees.all(), waters), np.concatenate([woods.stands(), groves.stands()])
