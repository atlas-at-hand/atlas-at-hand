"""The houses of Chichen Itza's people, of which nobody knows each here, so they are estimates (city/quarters.py).

The people of the city lived as those of Tikal did, in groups of houses of wood and palm leaves around small courts, and
tikal/fabric.py lays them out by the rings of `settled` in content/chichen_itza/geography.yaml. After the Spanish conquest
the Maya of the plain lived in villages with a church, of which Pisté is the nearest. `villages` says how many houses each
had by year, and `hamlets` sets them in yards along lanes. From 1975 on satellites and outlines know better.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.tikal.fabric import LASTS, LONG, WIDE, house

# The yards of a village, in metres, and how far its houses lie off the middle of their yard.
YARD, OFF = 42.0, 9.0


def hamlets(villages: list[dict], closed: BaseGeometry, seed: int = 1588) -> list[Building]:
    """The houses of the villages: from the middle outwards, as many in each year as `levels` says."""
    rng = np.random.default_rng(seed)
    shut, out = prep(closed), []
    for village in villages:
        lon, lat = village["at"][1], village["at"][0]
        middle = np.array(place.to_plane(lon, lat), float).ravel()
        turn = village.get("turn", 0)
        ahead = np.array([np.sin(np.radians(turn)), np.cos(np.radians(turn))])
        beside = np.array([ahead[1], -ahead[0]])
        years = np.array([place.year(y) for y, _ in village["levels"]], float)
        counts = np.array([n for _, n in village["levels"]], float)
        side = int(np.ceil(np.sqrt(counts.max()) * 0.75)) + 2
        yards = [(i, j) for i in range(-side, side + 1) for j in range(-side, side + 1) if i or j]
        yards.sort(key=lambda c: np.hypot(*c) + rng.uniform(0, 1.6))
        every = np.arange(years[0], years[-1] + 1)
        many = np.interp(every, years, counts)
        rank = 0
        for i, j in yards:
            if rank >= counts.max():
                break
            at = middle + beside * i * YARD + ahead * j * YARD + rng.uniform(-OFF, OFF, 2)
            if shut.intersects(shapely.Point(at).buffer(9)):
                continue
            on = np.flatnonzero(many > rank)
            rank += 1
            if not len(on):
                continue
            shape = shapely.geometry.polygon.orient(place.rectangle(*at, rng.uniform(*LONG), rng.uniform(*WIDE), turn + 90 * rng.integers(0, 4) + rng.normal(0, 4)))
            start, last = int(every[on[0]]), int(every[on[-1]]) + 1
            start += int(rng.integers(0, 6)) if last - start > 20 else 0
            while start < last:
                until = last if last - start < LASTS[1] else start + int(rng.integers(*LASTS))
                out.append(house(shape, start, until, False, rng))
                start = until
    return out
