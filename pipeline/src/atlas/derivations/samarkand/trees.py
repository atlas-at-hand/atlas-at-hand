"""Trees of Samarkand: the orchards and vineyards of the oasis, the poplars and mulberries along its canals, Timur's
gardens, the trees in the yards of the old houses, the avenues of the Russian town, and today's parks.

Nobody mapped each orchard, so they are laid out by chance on plots inside the watered land, thickest near the city,
where the eye comes closest. An orchard lasts until the first houses reach it, and a tree in a yard as long as its house.
No tree stands in the water of any age, nor on Afrasiab after its houses are gone.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.damascus.trees import _tracts
from atlas.derivations.delhi.trees import dry

# Apricots, apples, mulberries, walnuts and planes are round. Poplars, grown for timber, are drawn as cypresses.
GARDEN = {"round": 0.75, "cypress": 0.25}
# The middle of the old city, from which the orchards thin out: plots of about 90 by 65 metres, the share of them that are
# orchards, metres between the trees, and how much larger than an average fruit tree they are drawn, within each distance.
# The trees stand further apart than in a real orchard and are drawn larger, so that the plots look as full with fewer
# trees to draw.
MIDDLE = (-300.0, -1300.0)
PLOT = (90.0, 65.0)
RINGS = ((4_500, 0.42, 18.0, 1.65), (7_500, 0.18, 19.0, 1.45), (place.HALF * 1.5, 0.06, 20.0, 1.2))
# Metres between the poplars of a row, and between the trees along a canal.
POPLARS, CANAL = 12.0, 16.0
# Houses closer than this, in metres, end the orchard trees around them.
REACH = 30.0
# The year the Mongols left Afrasiab bare.
LEFT = 1220
# Square metres of rough ground for each bush.
BUSH = 320.0


def plant(green: list, geography: dict, valley: BaseGeometry, waters, buildings: list[Building],
          canals: list[BaseGeometry], avenues: list, lost: list[Building], plateau: BaseGeometry, wild: list[tuple],
          yards: list[tuple], spots: list[tuple]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1404)
    rng = trees.rng
    trees.parks(green, {"round": 0.7, "pine": 0.15, "cypress": 0.15})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(list(GARDEN), p=list(GARDEN.values()))
            trees.add(x, y, rng.uniform(12, 20) if kind == "cypress" else rng.uniform(9, 17), kind, first + int(rng.integers(0, 20)), min(last + int(rng.integers(0, 40)), place.NOW))
    boulevards(trees, geography)
    # Orchards and the trees along canals end where the first house of any time comes, in the town as in the villages.
    along(trees, canals, valley, buildings)
    orchards(trees, valley, buildings, place.spot(geography["middle"]) if "middle" in geography else MIDDLE)
    for lot in lost:
        # Fruit trees, mulberries and poplars on the lots of the town that were gardens.
        for x, y in scatter(lot.shape.buffer(4), int(rng.integers(1, 3)), rng):
            trees.add(x, y, rng.uniform(9, 14), "cypress" if rng.random() < 0.2 else "round", lot.start, lot.end)
    for shape, first, last in yards:
        # Apricots, apples, mulberries and vines in the walled gardens behind the village houses.
        for x, y in scatter(shape, int(np.clip(shape.area / 110, 2, 6)), rng):
            trees.add(x, y, rng.uniform(5, 9) * 1.3, "cypress" if rng.random() < 0.15 else "round", first + int(rng.integers(0, 10)), last)
    for x, y, tall, kind, first, last in spots:
        trees.add(x, y, tall, kind, first, last)
    rows = np.concatenate([dry(trees.all(), waters), courts(buildings, np.random.default_rng(1220))])
    # Bushes on rough ground come after Afrasiab is cleared of trees, since some of them grow there after 1220.
    trees.rows = []
    for area, start, end in wild:
        scrub(trees, area, start, end)
    return np.concatenate([bare(rows, plateau), trees.all()])


def boulevards(trees: Planting, geography: dict) -> None:
    """Rows of planes, elms and poplars along the hand-drawn avenues, in metres left (less than 0) and right of the middle."""
    rng = trees.rng
    for street in geography["streets"]:
        line, first = place.line(street["points"]), place.year(street["from"])
        for offset in street.get("trees", []):
            at = float(rng.uniform(0, 6))
            while at < line.length:
                p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
                dx, dy = q.x - p.x, q.y - p.y
                trees.add(p.x - dy * offset, p.y + dx * offset, rng.uniform(12, 20), "round" if rng.random() < 0.7 else "cypress", first + int(rng.integers(3, 15)), place.NOW)
                at += float(rng.uniform(8, 12))


def along(trees: Planting, canals: list[BaseGeometry], valley: BaseGeometry, houses: list[Building]) -> None:
    """Poplars and mulberries on both banks of the canals, until a house comes, so that a canal reads as a line of trees."""
    rng = trees.rng
    near = cKDTree(np.array([b.shape.centroid.coords[0] for b in houses]))
    starts = np.array([b.start for b in houses])
    shapely.prepare(valley)
    for line in canals:
        at = float(rng.uniform(0, 8))
        while at < line.length:
            p, q = line.interpolate(at), line.interpolate(min(at + 1, line.length))
            dx, dy = q.x - p.x, q.y - p.y
            for side in (-1, 1):
                x, y = p.x - dy * 6 * side, p.y + dx * 6 * side
                if rng.random() > 0.45 or not shapely.contains_xy(valley, x, y):
                    continue
                found = near.query_ball_point((x, y), 12)
                end = int(min(starts[found])) if found else place.NOW
                poplar = rng.random() < 0.55
                first = int(rng.integers(-500, 1500))
                if end - first > 30:
                    trees.add(x, y, rng.uniform(14, 22) if poplar else rng.uniform(7, 12), "cypress" if poplar else "round", first, end)
            at += float(rng.uniform(CANAL * 0.8, CANAL * 1.3))


def orchards(trees: Planting, valley: BaseGeometry, houses: list[Building], middle: tuple[float, float] = MIDDLE) -> None:
    """Plots of fruit trees in rows, some with a line of poplars along one side, each until houses reach it. They thin out from `middle`."""
    rng = trees.rng
    middles = np.array([b.shape.centroid.coords[0] for b in houses])
    starts = np.array([b.start for b in houses])
    near = cKDTree(middles)
    shapely.prepare(valley)
    turn = np.radians(-15.0)
    c, s = np.cos(turn), np.sin(turn)
    across, deep_ = PLOT
    span = place.HALF * 1.45
    for i in np.arange(-span, span, across):
        for j in np.arange(-span, span, deep_):
            # The plots follow the canals that run west down the oasis, a little turned, each a little out of line.
            x, y = middle[0] + c * i - s * j + rng.normal(0, 12), middle[1] + s * i + c * j + rng.normal(0, 12)
            if max(abs(x), abs(y)) > place.HALF * 0.97 or not shapely.contains_xy(valley, x, y):
                continue
            away = float(np.hypot(x - middle[0], y - middle[1]))
            _, share, gap, grow = next(ring for ring in RINGS if away < ring[0])
            # Orchards and vineyards lie together in tracts, with fields of wheat, barley and later cotton between them.
            if rng.random() > share * 2 * _tracts(x, y):
                continue
            own = turn + np.radians(rng.normal(0, 6))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = across * rng.uniform(0.75, 0.95), deep_ * rng.uniform(0.7, 0.95)
            # Most were there before the first year shown, and the rest came in the following centuries.
            old = rng.random()
            first = -699 if old < 0.4 else -699 + int(rng.integers(0, 900)) if old < 0.65 else int(rng.integers(300, 1900))
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.12, u.size), v.ravel() + rng.normal(0, gap * 0.12, v.size)
            # Some plots have gaps, where trees died or were cut.
            keep = rng.random(u.size) < rng.uniform(0.7, 0.97)
            spots = [(x + pc * a - ps * b, y + ps * a + pc * b, "fruit") for a, b in zip(u[keep], v[keep], strict=True)]
            if rng.random() < 0.5:
                # A row of poplars along one side of the plot.
                side = rng.choice([-1, 1]) * deep / 2
                spots += [(x + pc * a - ps * side, y + ps * a + pc * side, "poplar") for a in np.arange(-wide / 2, wide / 2, POPLARS)]
            for px, py, what in spots:
                end = place.NOW
                found = near.query_ball_point((px, py), REACH)
                if found:
                    end = int(min(starts[found]))
                if end - first < 30:
                    continue
                if what == "poplar":
                    trees.add(px, py, rng.uniform(15, 24), "cypress", first, end)
                else:
                    tall = rng.uniform(5, 9) if rng.random() < 0.85 else rng.uniform(10, 15)
                    trees.add(px, py, tall * grow, "round", first, end)


def bare(rows: np.ndarray, plateau: BaseGeometry) -> np.ndarray:
    """Trees on Afrasiab only until the Mongols left it in 1220."""
    on = shapely.contains_xy(plateau.buffer(-15), rows[:, 0], rows[:, 1])
    rows = rows[~on | (rows[:, 4] < LEFT - 10)]
    on = shapely.contains_xy(plateau.buffer(-15), rows[:, 0], rows[:, 1])
    rows[on, 5] = np.minimum(rows[on, 5], LEFT)
    return rows


def scrub(trees: Planting, area: BaseGeometry, start: int, end: int) -> None:
    """Bushes of tamarisk and wild almond, and a few low trees, on rough ground in the years given."""
    rng = trees.rng
    for x, y in scatter(area, int(area.area / BUSH), rng) if not area.is_empty else []:
        tall = rng.uniform(2.2, 4.5) if rng.random() < 0.85 else rng.uniform(5, 8)
        trees.add(x, y, tall, "round", start + int(rng.integers(0, 25)), end)


def courts(buildings: list[Building], rng: np.random.Generator) -> np.ndarray:
    """A mulberry, an apricot or a vine on a trellis in many a yard of the old houses, while the house stands."""
    rows = []
    for b in buildings:
        if not b.shape.interiors or b.start > 1930 or rng.random() > 0.3:
            continue
        court = shapely.Polygon(b.shape.interiors[0])
        if court.area < 30:
            continue
        at = court.representative_point()
        rows.append((round(at.x, 1), round(at.y, 1), round(float(rng.uniform(6.5, 10)), 1), TREES["round"], b.start + 5, b.end))
    return np.array(rows, float) if rows else np.empty((0, 6))
