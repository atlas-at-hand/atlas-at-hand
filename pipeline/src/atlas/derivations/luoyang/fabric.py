"""The houses of Luoyang before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The towns of the Zhou and the Han and Wei city are courts of rammed earth and timber, laid out by xian/fabric.py. The
Northern Wei wards and the Sui and Tang city are walled wards (grid.py), each with its cross of lanes and its houses
around courts, fuller by the river and the markets than in the far south and east, where the wards held gardens and
fields. After 1127 the town shrank to its walled corner north of the Luo, whose lanes are mostly today's.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.luoyang import grid
from atlas.derivations.xian.fabric import LASTS, WARD_LOTS, along, built, house
from atlas.importers.osm import Feature

# The end of the Northern Wei city, of the Song city, and the 1950s: houses changed with each.
TURNS = (534, 1127, 1955)


def kind_of(ward: grid.Ward) -> str:
    """Which `levels` of the Tang plan a ward follows: by the river and the markets, in the middle, or in the south and far east."""
    if ward.kind == "market":
        return "market"
    if ward.row > 0 or ward.row <= -6:
        return "near"
    if ward.row >= -2 or ward.column >= 9:
        return "south"
    return "middle"


def ancient(geography: dict, closed: BaseGeometry, seed: int = 1036) -> list[Building]:
    """The Zhou towns and the Han and Wei city, as in xian/fabric.py. A suburb outside the walls with `roads` fills along
    them: its lots nearest the roads out of the gates come first, within about `reach` metres of a road, and fewer the
    farther they lie from the gates, until none stand `thins` metres out."""
    entries = geography["ancient"]
    styles = {e["name"]: e["style"] for e in entries}
    roads = {}
    for e in entries:
        if "roads" in e:
            lines = shapely.union_all([place.line(r) for r in e["roads"]])
            gates = shapely.MultiPoint([place.spot(r[0]) for r in e["roads"]])
            roads[e["name"]] = (lines, gates, float(e.get("reach", 500)), float(e.get("thins", 2500)))

    def rank(quarter: Quarter, shape: shapely.Polygon, first: float) -> float:
        if quarter.name not in roads:
            return first
        lines, gates, reach, thins = roads[quarter.name]
        at = shape.centroid
        return 0.3 * first + 0.7 * min(1.0, at.distance(lines) / reach + at.distance(gates) / thins)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(built(quarters(entries)), closed, geography["gardens"], build, turns=TURNS[:2], rng=np.random.default_rng(seed), lot=520, block=4000,
                    lasts=LASTS, rank=rank)


def _levels(rows: list) -> tuple[np.ndarray, np.ndarray]:
    return np.array([place.year(y) for y, _ in rows]), np.array([s for _, s in rows], float)


def tang(plan: grid.Plan, geography: dict, closed: BaseGeometry, seed: int = 606) -> list[Building]:
    """The houses of the wards and the markets from 606 to 1127, the offices of the Imperial City and the halls of the palaces."""
    levels = {name: _levels(rows) for name, rows in geography["tang"]["levels"].items()}
    found = []
    for ward in plan.wards:
        kind = kind_of(ward)
        years, shares = levels[kind]
        area = ward.shape.buffer(-grid.WARD_WALL[0] - 1.5, join_style="mitre").difference(ward.lanes)
        found.append(Quarter(ward.name, area, years, shares, WARD_LOTS["middle" if kind == "near" else kind]))
    markets = {w.name for w in plan.wards if w.kind == "market"}
    # The offices of the Imperial City and the Eastern City, and the halls and courts of the Palace City around its axis.
    # The Song kept the palace as a seat for the emperor's visits, which few made.
    offices = np.array([[605, 0], [606, 0.4], [610, 0.5], [690, 0.72], [755, 0.7], [757, 0.4], [763, 0.5], [880, 0.45], [886, 0.15],
                        [904, 0.35], [923, 0.45], [936, 0.35], [960, 0.3], [1050, 0.25], [1126, 0.2], [1127, 0]], float)
    halls = np.array([[605, 0], [606, 0.6], [610, 0.66], [690, 0.7], [755, 0.62], [757, 0.3], [763, 0.45], [880, 0.4], [886, 0.1],
                      [904, 0.4], [923, 0.45], [936, 0.35], [960, 0.3], [1050, 0.22], [1126, 0.18], [1127, 0]], float)
    years = offices[:, 0].astype(int)
    found.append(Quarter("Imperial City", plan.imperial.buffer(-12), years, offices[:, 1], 1500))
    found.append(Quarter("Eastern City", plan.eastern.buffer(-12), years, offices[:, 1] * 0.8, 1200))
    found.append(Quarter("Palace City", plan.palace.buffer(-14).difference(plan.axis), halls[:, 0].astype(int), halls[:, 1], 2600))
    found.append(Quarter("Yaoyi and Yuanbi", plan.courts.buffer(-12).difference(plan.axis), halls[:, 0].astype(int), halls[:, 1] * 0.7, 1800))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if quarter.name in ("Imperial City", "Eastern City", "Palace City", "Yaoyi and Yuanbi"):
            return house("palace", shape, start, end, rng)
        if quarter.name in markets:
            return house("shop", shape, start, end, rng)
        return house("tang", shape, start, end, rng)

    return laid_out(built(found), closed, geography["gardens"], build, turns=TURNS[1:2], rng=np.random.default_rng(seed), lot=620, block=5000, lasts=LASTS, rank=along(plan))


def fullness(wards: list[grid.Ward], geography: dict) -> dict[str, float]:
    """How full each ward of the Northern Wei could be, against one by the walls of the city: less the farther out it lay,
    down to a few houses `thins` metres out (`wei` in geography.yaml)."""
    city = shapely.union_all([place.area(e["area"]) for e in geography["ancient"] if e["name"].startswith("Walled city")])
    thins = float(geography["wei"]["thins"])
    return {w.name: 1.0 if w.kind == "market" else float(np.clip(1 - w.shape.centroid.distance(city) / thins, 0.12, 1.0)) for w in wards}


def walled(wards: list[grid.Ward], geography: dict) -> list[grid.Ward]:
    """The wards of the Northern Wei full enough to have had walls of their own."""
    full = fullness(wards, geography)
    return [w for w in wards if full[w.name] >= 0.45]


def wei(wards: list[grid.Ward], geography: dict, closed: BaseGeometry, seed: int = 495) -> list[Building]:
    """The houses of the Northern Wei wards and the Great Market, from 493 until the court left for Ye in 534. The wards
    far from the walls were thinly built, with fields between the houses along their lanes."""
    levels = {name: _levels(rows) for name, rows in geography["wei"]["levels"].items()}
    full = fullness(wards, geography)
    found = []
    for ward in wards:
        years, shares = levels["market" if ward.kind == "market" else "ward"]
        shares = shares * full[ward.name]
        area = ward.shape.buffer(-grid.WARD_WALL[0] - 1.5, join_style="mitre").difference(ward.lanes)
        found.append(Quarter(ward.name, area, years, shares, WARD_LOTS["market" if ward.kind == "market" else "middle"]))

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house("shop" if quarter.name == "Great Market" else "han", shape, start, end, rng)

    class Wards:
        def __init__(self, wards: list[grid.Ward]) -> None:
            self.wards = wards

    return laid_out(built(found), closed, geography["gardens"], build, turns=TURNS[:1], rng=np.random.default_rng(seed), lot=620, block=5000, lasts=LASTS, rank=along(Wards(wards)))


def ward_walls(wards: list[grid.Ward], first: int, last: int, seed: int) -> list[Building]:
    """The earthen walls around the wards and the markets, as low pieces between their gates, from about `first` to about `last`."""
    width, height = grid.WARD_WALL
    rng = np.random.default_rng(seed)
    out = []
    for ward in wards:
        ring = ward.shape.exterior.difference(ward.lanes.buffer(1))
        for line in shapely.get_parts(ring):
            # Pieces of about 60 metres follow the slope of the ground.
            count = max(1, round(line.length / 60))
            for i in range(count):
                piece = substring(line, line.length * i / count, line.length * (i + 1) / count)
                strip = piece.buffer(width / 2, cap_style="flat", join_style="mitre")
                if strip.area < 10:
                    continue
                start, end = first + int(rng.integers(0, 6)), last + int(rng.integers(2, 30))
                tall = height + (1.0 if ward.kind == "market" else 0.0)
                out.append(Building(shapely.geometry.polygon.orient(strip), "rammed", tall, start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, seed: int = 1373) -> list[Building]:
    """The quarters since 1127, as in xian/fabric.py, but a quarter can change its look in a year (`until`, then `after`):
    the ground of the Prince of Fu's palace, burned in 1641, filled with houses of the lanes."""
    styles = {entry["name"]: (entry["style"], place.year(entry.get("until", "now")), entry.get("after", entry["style"])) for entry in geography["towns"]}
    stays = {entry["name"] for entry in geography["towns"] if entry.get("stays")}
    found = built(quarters(geography["towns"], lot=420))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]))
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old town. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and not open_now.intersects(shape):
            end = place.NOW
        style, until, after = styles[quarter.name]
        return house(style if start < until else after, shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed), lot=420, block=3000, lasts=LASTS)
