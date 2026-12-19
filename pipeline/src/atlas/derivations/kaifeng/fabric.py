"""The houses of Kaifeng before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Each city that the Yellow River buried has its quarters in `ancient`, and their houses end with the flood or the sack
that ended the city: 225 BCE, 1127, 1233 and 1642. The Qing city built on the silt from 1662 has its quarters in
`towns`, as Xi'an's walled city has, and its lanes are mostly today's. The houses look as Xi'an's of the same ages do.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.xian import fabric as xian
from atlas.importers.osm import Feature

# The Qin flood, the Jurchen sack, the Mongol siege and the flood of 1642: houses ended or changed with each.
TURNS = (-225, 1127, 1233, 1642)
# Farms among the fields: from and until when, how many, and the length of their sides. Few stood on the silt in the
# years after 1642.
FARMS = (((-600, -100, 1100, 1642), 260, (10, 16)), ((1660, 1750, 1930, 1990), 360, (12, 20)))


def ancient(geography: dict, closed: BaseGeometry, seed: int = 960) -> list[Building]:
    """The quarters of Daliang, the county town, Bianzhou, the Song capital, and the Jin, Yuan and Ming cities."""
    styles = {e["name"]: e["style"] for e in geography["ancient"]}

    def build(quarter: Quarter, shape, start: int, end: int, rng: np.random.Generator) -> Building:
        return xian.house(styles[quarter.name], shape, start, end, rng)

    # Cities of different ages on the same ground are `layer`s of their own, since a place belongs to the first quarter
    # of a layer that holds it.
    layers: dict[str, list[dict]] = {}
    for entry in geography["ancient"]:
        layers.setdefault(entry.get("layer", "song"), []).append(entry)
    rng = np.random.default_rng(seed)
    return [house for entries in layers.values()
            for house in laid_out(xian.built(quarters(entries)), closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=520, block=4000, lasts=xian.LASTS)]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry) -> list[Building]:
    """The quarters since the Qing rebuilt the city in 1662, laid out between today's lanes as in Xi'an."""
    return xian.towns(geography, features, closed, open_now, seed=1662)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farms around the city, of rammed earth, and of grey brick in the last centuries."""
    out = []
    for farm in farms(water, near, FARMS, seed=1642):
        farm.kind = "rammed" if farm.start < 1600 else "siheyuan"
        out.append(farm)
    return out
