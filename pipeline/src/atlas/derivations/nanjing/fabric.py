"""The houses of Nanjing before today's, of which nobody knows each, so they are estimates (city/quarters.py).

They are built as Xi'an's are (xian/fabric.py). Beiyinyangying is a village of huts on its mound, as Banpo is. The
towns before the Ming have courts of rammed earth and timber, and the palaces of Jiankang and of the Ming their halls
around courts. Since the Ming the houses of the lanes are of grey brick, and the villas of the Republic stand along
Yihe Road, as those of Beijing's legations do (beijing/fabric.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.xian import fabric as xian
from atlas.importers.osm import Feature

# The fall of Jiankang to the Sui, the Ming walls, the end of the Taiping war, and the 1950s: houses changed with each.
TURNS = (589, 1368, 1864, 1955)
LASTS = xian.LASTS


def ancient(geography: dict, closed: BaseGeometry, seed: int = 589) -> list[Building]:
    """Beiyinyangying, the forts of Yue and Chu, Jiankang with its palace, and Jinling of the Southern Tang and the Song."""
    entries = [e for e in geography["ancient"] if e.get("style") != "hut"]
    styles = {e["name"]: e.get("style", "town") for e in entries}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(xian.built(quarters(entries)), closed, geography["gardens"], build, turns=TURNS[:2], rng=np.random.default_rng(seed), lot=520,
                    block=4000, lasts=LASTS)
    huts = [hut for e in geography["ancient"] if e.get("style") == "hut" for hut in xian.banpo(e, seed=4000)]
    return [*made, *huts]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, seed: int = 1368) -> list[Building]:
    """The quarters since the Ming. `closed` is ground without houses in every age, and `open_now` is today's parks and wide streets."""
    styles = {entry["name"]: entry.get("style", "town") for entry in geography["towns"]}
    stays = {entry["name"] for entry in geography["towns"] if entry.get("stays")}
    found = xian.built(quarters(geography["towns"], lot=420))
    lanes = beijing.lanes(features, shapely.union_all([q.area for q in found]))
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old city. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed), lot=420,
                    block=3000, lasts=LASTS)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if style == "legation":
        return beijing.house(style, shape, start, end, rng)
    return xian.house(style, shape, start, end, rng)


country = xian.country
