"""The houses of Monte Albán and Oaxaca before today's, of which nobody knows each, so they are estimates.

On the hills each terrace carried a home or two: rooms of adobe under thatch around a small court, and the richer ones
closed on all sides, as in the houses that were dug. No survey map is open to copy, so `hills` lays them out by rule:
along the slope, thickest near the main plaza, as many in each year as content/monte_alban/geography.yaml says. Down in
the valley, hamlets stand in the years of the city that no source names one by one; books count hundreds of them.
Antequera is a grid of low houses of adobe and tiles around patios (city/quarters.py lays out their lots).
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.cusco.fabric import lanes
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

# The Spanish town, the earthquakes of 1604, 1696, 1787, 1870 and 1931: houses changed with each.
SPANISH = 1521
TURNS = (SPANISH, 1604, 1696, 1787, 1870, 1931)
THATCH, TILES = 0.95, 0.42
LOT = 560
# Metres between two homes on the hills, and the steepest slope that carried them.
SPACING, STEEPEST = 34.0, 0.62
# Metres of height between two walls of the terraces, as `terraces` in the geography has them.
TERRACE = 8.0
# How long a home lasted before another one stood on its terrace.
LASTS = (170, 380)
# Houses with a patio of their own came up with the city. Before, a family had one or two houses beside each other.
PATIOS = -500
# The hamlets of the valley: how many, how far apart, and between which years most of them were lived in.
HAMLETS, APART = 95, 900.0


def _room(x: float, y: float, long: float, deep: float, turn: float, start: int, end: int, rng: np.random.Generator) -> Building:
    shape = shapely.geometry.polygon.orient(place.rectangle(x, y, long, deep, turn))
    return roofed(Building(shape, "hut", rng.uniform(2.1, 2.7), start, end, seed=int(rng.integers(1, 32000)), paved=False), THATCH)


def home(x: float, y: float, turn: float, start: int, end: int, rng: np.random.Generator, *, rich: bool = False, size: float = 1.0) -> list[Building]:
    """A family's home: rooms on two to four sides of a small court, or one closed house around it."""
    if start <= place.here().first + 20:
        # Houses of the first years shown stand already, since the map raises a house over its first years.
        start -= 40
    if rich:
        side = rng.uniform(17, 24) * size
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, side, side * rng.uniform(0.85, 1.0), turn))
        return [Building(courtyard(shape, rng.uniform(4, 5.2)), "adobe", rng.uniform(3.0, 3.8), start, end, seed=int(rng.integers(1, 32000)))]
    if start < PATIOS:
        sides = [0] if rng.random() < 0.55 else [0, 1]
    else:
        sides = sorted(rng.permutation(4)[:int(rng.choice([2, 3, 4], p=[0.4, 0.4, 0.2]))].tolist())
    away, out = rng.uniform(5.2, 6.6) * size, []
    for side in sides:
        angle = np.radians(turn + 90 * side)
        out.append(_room(x + np.sin(angle) * away, y + np.cos(angle) * away, rng.uniform(5.2, 7.6) * size, rng.uniform(3.2, 4.0), turn + 90 * side, start, end, rng))
    return out


def lived(levels: list, rank: float) -> list[tuple[int, int]]:
    """The years in which more than `rank` of the homes were lived in."""
    quarter = Quarter("", shapely.Point(0, 0), np.array([place.year(year) for year, _ in levels]), np.array([share for _, share in levels], float), 0, slack=1)
    return quarter.spans(rank, np.random.default_rng(0))


def slopes(heights, x: np.ndarray, y: np.ndarray, reach: float = 14.0) -> tuple[np.ndarray, np.ndarray]:
    """How steep the ground is at places, and the compass bearing that it falls towards."""
    east = (heights.at(x + reach, y) - heights.at(x - reach, y)) / (2 * reach)
    north = (heights.at(x, y + reach) - heights.at(x, y - reach)) / (2 * reach)
    return np.hypot(east, north), np.degrees(np.arctan2(-east, -north)) % 360


def hills(geography: dict, heights, closed: BaseGeometry, seed: int = 500) -> list[Building]:
    """The homes on the terraces, the nearest to the middle of each hill first."""
    rng = np.random.default_rng(seed)
    shapely.prepare(closed)
    out: list[Building] = []
    before: list[tuple[float, float, float]] = []
    for hill in geography["hills"]:
        (mx, my), reach = place.spot(hill["at"]), hill["reach"]
        n = int(reach // SPACING)
        i, j = (v.ravel() for v in np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1)))
        x = mx + (i + (j % 2) * 0.5) * SPACING + rng.uniform(-7, 7, len(i))
        y = my + j * SPACING * 0.9 + rng.uniform(-6, 6, len(i))
        away = np.hypot(x - mx, y - my)
        steep, turn = slopes(heights, x, y)
        # Up or down the slope to the middle between two walls of the terraces.
        shift = np.clip((TERRACE / 2 - heights.at(x, y) % TERRACE) / np.maximum(steep, 0.12), -13, 13)
        x, y = x - np.sin(np.radians(turn)) * shift, y - np.cos(np.radians(turn)) * shift
        keep = (away < reach) & (heights.at(x, y) > hill["above"]) & (steep < STEEPEST)
        keep &= ~shapely.dwithin(closed, shapely.points(x, y), 13)
        for bx, by, other in before:
            # Where two hills meet, the homes belong to the first.
            keep &= np.hypot(x - bx, y - by) > other
        before.append((mx, my, reach))
        x, y, away, turn = x[keep], y[keep], away[keep], turn[keep]
        order = np.argsort(away / reach + rng.uniform(0, 0.6, len(x)))
        crowd, dropped = cKDTree(np.column_stack([x, y])), set()
        for at in order.tolist():
            if at not in dropped:
                dropped.update(j for j in crowd.query_ball_point((x[at], y[at]), 23) if j != at)
        order = np.array([at for at in order.tolist() if at not in dropped][:hill["homes"]])
        for rank, at in enumerate(order.tolist()):
            rich = rng.random() < 0.28 * (1 - away[at] / reach) + 0.03
            for start, end in lived(hill["levels"], (rank + 0.5) / len(order)):
                while end - start >= 12:
                    until = end if end - start < LASTS[1] else start + int(rng.integers(*LASTS))
                    out.extend(home(float(x[at]), float(y[at]), float(turn[at]) + rng.uniform(-8, 8), start, until, rng, rich=rich and start > -300))
                    start = until
    return out


def hamlets(geography: dict, heights, streams: BaseGeometry, closed: BaseGeometry, seed: int = 643) -> list[Building]:
    """Hamlets on the low ground, more of them near the rivers. Their places are chance."""
    rng = np.random.default_rng(seed)
    named = [place.spot(v["at"]) for v in geography["villages"]] + [place.spot(h["at"]) for h in geography["hills"]]
    shapely.prepare(closed)
    out: list[Building] = []
    chosen: list[tuple[float, float]] = []
    for x, y in rng.uniform(-place.HALF * 0.95, place.HALF * 0.95, (4000, 2)):
        if len(chosen) == HAMLETS:
            break
        steep, _ = slopes(heights, np.array([x]), np.array([y]), 60)
        far = streams.distance(shapely.Point(x, y))
        if heights.at(x, y)[0] > 1690 or steep[0] > 0.07 or far < 90 or rng.random() > np.exp(-far / 1500):
            continue
        if any(np.hypot(x - a, y - b) < APART for a, b in [*chosen, *named]):
            continue
        chosen.append((x, y))
        start, end = int(rng.integers(-420, 550)), int(rng.integers(800, 1525))
        for _ in range(int(rng.integers(6, 20))):
            hx, hy = np.array([x, y]) + rng.normal(0, 55, 2)
            first = start + int(rng.integers(0, 150))
            while end - first >= 12:
                until = end if end - first < LASTS[1] else first + int(rng.integers(*LASTS))
                if not closed.dwithin(shapely.Point(hx, hy), 11):
                    out.extend(home(hx, hy, rng.uniform(0, 90), first, until, rng))
                first = until
    return out


def _spanish(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """Rooms of adobe around a patio, whitewashed, under red tiles. Most had one floor, because of the earthquakes."""
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if style in ("village", "barrio") and start < 1850 and throw < (0.6 if style == "village" else 0.25):
        turn = _bearing(shape)
        x, y = shape.representative_point().coords[0]
        return _room(x, y, rng.uniform(6, 9), rng.uniform(3.6, 4.6), turn, start, end, rng)
    tall = rng.uniform(4.0, 5.4)
    if style == "core" and rng.random() < (0.12 if start < 1830 else 0.35):
        tall = rng.uniform(7.0, 8.8)
    kind = "courtyard" if start < 1870 or throw < 0.4 else "painted"
    if throw < 0.8 and shape.area > 220:
        shape = courtyard(shape, rng.uniform(5, 6.5))
    return roofed(Building(shape, kind, tall, start, end, seed=seed), TILES)


def _bearing(shape: shapely.Polygon) -> float:
    ring = np.array(shape.minimum_rotated_rectangle.exterior.coords)
    sides = np.diff(ring[:3], axis=0)
    dx, dy = sides[int(np.argmax(np.hypot(*sides.T)))]
    return float(np.degrees(np.arctan2(-dy, dx)))


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1529) -> list[Building]:
    """The quarters of Antequera, between today's streets, which still follow the grid of 1529."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return _spanish(styles[quarter.name], shape, start, end, rng)

    made = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=5200)
    return [b for b in made if b.end - b.start >= 4]


def villages(geography: dict, closed: BaseGeometry, seed: int = 1486) -> list[Building]:
    """The villages of the valley and the garrison of the Aztecs: homes around courts before 1521, and houses with tiles after."""
    rng = np.random.default_rng(seed)
    entries, aztec = [], set()
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 460), slack=2 if entry.get("style") else 8))
        if entry.get("style") == "aztec":
            aztec.add(entry["name"])
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if start < SPANISH - 25 or (start < SPANISH and quarter.name in aztec):
            x, y = shape.representative_point().coords[0]
            made.extend(home(x, y, _bearing(shape), start, end, rng, rich=start > PATIOS and rng.random() < 0.12, size=0.85))
        else:
            made.append(_spanish("village", shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(entries, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=LOT, block=2600)
    return [b for b in made if b.end - b.start >= 4]
