"""The houses of Isfahan's towns, quarters and villages before today's, of which nobody knows each, so they are estimates
(city/quarters.py), and the towers for pigeons among the fields.

Houses of mud brick around a court, with flat roofs of mud and straw, stand between today's lanes in the old city, which
are much older than its houses. Outside it they stand on lots laid out by rule.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.delhi.fabric import _blob
from atlas.importers.osm import Feature

# The Arabs come, the Seljuks make it their capital, the Mongols take it, Timur's massacre, Shah Abbas moves his court
# here, the Afghan siege, and the new streets of Reza Shah: houses changed with each.
TURNS = (642, 1051, 1240, 1387, 1598, 1722, 1930)
LOT = 260
# The walls keep these to their own ground.
WALLED = {"Jay", "The royal precinct"}


def towns(geography: dict, features: list[Feature], river: BaseGeometry, closed: BaseGeometry, seed: int = 1598) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        if quarter.name not in WALLED:
            quarter.area = rough(quarter.area, 26, 200)
        quarter.area = quarter.area.difference(river.buffer(15))
    old = [q for q in found if styles[q.name] in ("old", "safavid", "julfa")]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "julfa":
        # The Armenian merchants' houses of brick around courts, of two floors.
        return Building(courtyard(shape, 6) if throw < 0.6 else shape, "baghdadi" if rng.random() < 0.6 else "mudbrick", rng.uniform(6, 9), start, end, seed=seed)
    if style == "palace":
        # Rooms of the court and the household between the gardens, whitewashed.
        return Building(courtyard(shape, 7) if throw < 0.6 else shape, "khedival", rng.uniform(5, 8), start, end, seed=seed, paved=False)
    if style == "village" or start < 642:
        return Building(courtyard(shape, 4) if throw < 0.35 else shape, "mudbrick", rng.uniform(3, 5), start, end, seed=seed)
    # The houses of the city: mud brick around a court, the larger ones with rooms of fired brick, of one or two floors.
    rich = 1.2 if style == "safavid" else 1.0
    kind = "mudbrick" if rng.random() < (0.8 if start < 1500 else 0.65) else "baghdadi"
    return Building(courtyard(shape, 5) if throw < 0.5 else shape, kind, rng.uniform(4, 7.5) * rich, start, end, seed=seed)


def villages(geography: dict, river: BaseGeometry, closed: BaseGeometry, seed: int = 1303) -> list[Building]:
    """The villages of the plain, each a walled core of mud brick, often with a hamlet or two beside it."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        size = entry["radius"] * float(np.clip(rng.lognormal(0, 0.3), 0.55, 1.6))
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float) * rng.uniform(0.75, 1.1)
        cores = [(x, y, size)]
        for _ in range(int(rng.choice([0, 1, 1, 2]))):
            turn, away = rng.uniform(0, 2 * np.pi), size * rng.uniform(1.4, 2.2)
            cores.append((x + np.cos(turn) * away, y + np.sin(turn) * away, size * rng.uniform(0.3, 0.5)))
        for part, (cx, cy, reach) in enumerate(cores):
            area = _blob(cx, cy, reach, rng).difference(river.buffer(25))
            entries.append(Quarter(f"{entry['name']} {part}" if part else entry["name"], area, years, shares, 190))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return laid_out(entries, closed, [], build, turns=(642, 1240, 1722), rng=rng, lot=430, block=1500)


def dovecotes(geography: dict, river: BaseGeometry, near: BaseGeometry, known: list[tuple[float, float]], heights, seed: int = 1650) -> list[dict]:
    """Towers for pigeons among the fields near the villages, for the index's lesser buildings.

    The few that OpenStreetMap maps stand where it puts them, from the 17th century on. The others are placed by chance
    within a walk of a village, and fell into ruin from the 1950s, when artificial manure replaced the droppings.
    """
    rng = np.random.default_rng(seed)
    out = [_tower(x, y, rng, heights, 1600 + int(rng.integers(0, 200)), place.NOW) for x, y in known]
    shapely.prepare(near)
    for entry in geography["villages"]:
        x0, y0 = place.spot(entry["at"])
        for _ in range(int(rng.poisson(entry.get("dovecotes", 3)))):
            turn, away = rng.uniform(0, 2 * np.pi), rng.uniform(350, 1300)
            x, y = x0 + np.cos(turn) * away, y0 + np.sin(turn) * away
            if max(abs(x), abs(y)) > place.HALF * 0.95 or near.contains(shapely.Point(x, y)) or river.distance(shapely.Point(x, y)) < 80:
                continue
            out.append(_tower(x, y, rng, heights, int(rng.integers(1580, 1800)), int(rng.integers(1940, 2000))))
    return out


def _tower(x: float, y: float, rng: np.random.Generator, heights, start: int, end: int) -> dict:
    diameter = float(rng.uniform(9, 16))
    shape = {"kind": "dovecote", "diameter": round(diameter, 1), "height": round(diameter * rng.uniform(0.9, 1.3), 1), "turrets": int(rng.choice([4, 6, 8]))}
    return {"at": [round(x, 1), round(y, 1), round(float(heights.at(x, y)[0]), 1)], "turn": 0.0, "shape": shape, "phases": [{"from": start, "to": end, "look": "whole"}]}
