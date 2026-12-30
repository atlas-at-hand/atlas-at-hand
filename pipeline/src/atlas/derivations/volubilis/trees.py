"""Trees around Volubilis: the olive groves of the plain and the slopes, the oak woods of the Zerhoun, and the trees along the streams.

Today's groves are OpenStreetMap's orchards. Where each grove lay in other ages is not known, so the same ground holds more or
fewer of them with the size of the town (`olives` in content/volubilis/geography.yaml), and in Roman times fields near the town
too. The trees stand further apart than in a real grove, the more so the further out, so that there are fewer to draw.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, Woods
from atlas.derivations.palmyra.trees import _spans
from atlas.derivations.troy.trees import orchards
from atlas.importers.osm import Feature

# The middle between the ruins and Moulay Idriss, and for each distance from it the share of the plots that hold trees, the metres between
# the trees, and how much larger than an average tree they are drawn.
MIDDLE = (300.0, -300.0)
RINGS = ((2_600, 0.9, 10.5, 1.05), (4_200, 0.62, 14.5, 1.2), (7_000, 0.36, 19.0, 1.4), (place.HALF * 1.5, 0.2, 25.0, 1.6))
PLOT = (76.0, 58.0)
# Fields this near the town were groves too when it pressed the most oil.
FIELDS = 2_400
# Holm oaks, with a few pines of our time among them.
OAKS = {"round": 0.9, "pine 1950": 0.1}


def plant(features: list[Feature], woods: list, fields: list, avenues: list, geography: dict, water: BaseGeometry, buildings: list[Building], town: BaseGeometry) -> tuple[np.ndarray, np.ndarray]:
    trees, stands = Planting(water, buildings, seed=1064), Woods(70.0)
    trees.avenues(avenues)
    olives(trees, shapely.union_all(orchards(features)), shapely.union_all([f for f in fields if f.centroid.distance(shapely.Point(*MIDDLE)) < FIELDS]), geography, town)
    for part in woods:
        stands.close(trees, part, OAKS, place.here().first - 100, place.NOW + 200, height=(5, 11))
    streams(trees, water)
    brook(trees, place.line(geography["river"]["brook"]))
    return trees.all(), stands.stands()


def olives(trees: Planting, groves: BaseGeometry, fields: BaseGeometry, geography: dict, town: BaseGeometry) -> None:
    rng = trees.rng
    years, shares = zip(*((place.year(y), s) for y, s in geography["olives"]), strict=True)
    every = np.arange(years[0], place.NOW + 1)
    on = np.interp(every, years, shares)
    # Olives on fields that are bare today stood there only while the town was large.
    roman = np.interp(every, (0, 150, 285, 480), (0, 0.7, 0.6, 0))
    shapely.prepare([groves, fields, town])
    turn = np.radians(20)
    c, s = np.cos(turn), np.sin(turn)
    span = place.HALF * 1.45
    for i in np.arange(-span, span, PLOT[0]):
        for j in np.arange(-span, span, PLOT[1]):
            x, y = MIDDLE[0] + c * i - s * j + rng.normal(0, 8), MIDDLE[1] + s * i + c * j + rng.normal(0, 8)
            if max(abs(x), abs(y)) > place.HALF * 0.97:
                continue
            grove = shapely.contains_xy(groves, x, y)
            if not grove and not shapely.contains_xy(fields, x, y):
                continue
            _, share, gap, grow = next(ring for ring in RINGS if np.hypot(x - MIDDLE[0], y - MIDDLE[1]) < ring[0])
            if rng.random() > share:
                continue
            spans = _spans(every, (on if grove else roman) > rng.random() * 0.97, rng)
            if not spans:
                continue
            own = turn + np.radians(rng.normal(0, 14))
            pc, ps = np.cos(own), np.sin(own)
            wide, deep = PLOT[0] * rng.uniform(0.8, 1.0), PLOT[1] * rng.uniform(0.8, 1.0)
            u, v = np.meshgrid(np.arange(-wide / 2, wide / 2, gap), np.arange(-deep / 2, deep / 2, gap))
            u, v = u.ravel() + rng.normal(0, gap * 0.13, u.size), v.ravel() + rng.normal(0, gap * 0.13, v.size)
            keep = rng.random(u.size) < rng.uniform(0.72, 0.96)
            for a, b in zip(u[keep], v[keep], strict=True):
                px, py = x + pc * a - ps * b, y + ps * a + pc * b
                if shapely.contains_xy(town, px, py) or not shapely.contains_xy(groves if grove else fields, px, py):
                    continue
                for start, end in spans:
                    trees.add(px, py, rng.uniform(3.6, 6.2) * grow, "olive", start, end)


def streams(trees: Planting, water: BaseGeometry) -> None:
    """Willows, poplars and oleander along the running water."""
    rng = trees.rng
    for line in shapely.get_parts(water.boundary):
        near = np.hypot(*line.centroid.coords[0]) < 5000
        for at in np.arange(0, line.length, 26 if near else 60):
            if rng.random() < 0.55:
                p = line.interpolate(at)
                trees.add(p.x + rng.normal(0, 7), p.y + rng.normal(0, 7), rng.uniform(4, 11), "round", place.here().first, place.NOW)


def brook(trees: Planting, bed: BaseGeometry) -> None:
    """Oleander, tamarisk and a few poplars close along a stream bed that is nearly dry most of the year."""
    rng = trees.rng
    for at in np.arange(0, bed.length, 6.5):
        p = bed.interpolate(at)
        tall = rng.uniform(1.8, 4.5) if rng.random() < 0.88 else rng.uniform(6, 11)
        trees.add(p.x + rng.normal(0, 3.2), p.y + rng.normal(0, 3.2), tall, "round", place.here().first, place.NOW)
