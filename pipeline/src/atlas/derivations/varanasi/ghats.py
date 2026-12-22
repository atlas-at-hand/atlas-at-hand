"""The ghats: the shape of the high bank under them, and the place and size of each flight of steps.

content/varanasi/geography.yaml lists every ghat from south to north with a point on it. Each reaches to halfway between
it and its neighbours, along the bank that OpenStreetMap draws. How high the bank stands comes from the model of heights
behind it. Before a ghat was built in stone, the same bank is a slope of earth.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
import shapely.ops
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import ground, place

# Metres from the water to the top of the steps, how far behind them the bank goes over into the ground, and where the
# height of the city behind them is read.
RUN, BLEND, BEHIND = 34.0, 45.0, 75.0
# The bank's height over the winter's river is kept between these.
LOWEST, HIGHEST = 9.5, 15.0
# The front walls of the palaces stand on the steps, this many metres from the top.
FRONT = 9.0
# The ground lies this far under the steps, so that it never shows through them.
UNDER = 1.1


@dataclass
class Bank:
    """The west bank along the ghats, from south to north, and its height over the river at each of its points."""

    line: shapely.LineString
    level: float
    along: np.ndarray
    heights: np.ndarray

    def height(self, at) -> np.ndarray:
        return np.interp(at, self.along, self.heights)

    @property
    def land(self) -> BaseGeometry:
        """The strip of the steps, on which no house stands in any age."""
        return self.line.buffer(RUN, single_sided=True)


def bank_of(geography: dict, river: BaseGeometry, heights: ground.Ground) -> Bank:
    entry = geography["ghats"]
    south, north = (shapely.Point(place.spot(entry[key])) for key in ("from", "to"))
    shape = max(place.polygons(river), key=lambda p: p.area)
    ring = shapely.LineString(shape.exterior.coords)
    a, b = sorted((ring.project(south), ring.project(north)))
    inner = shapely.ops.substring(ring, a, b)
    outer = shapely.LineString([*shapely.ops.substring(ring, b, ring.length).coords, *shapely.ops.substring(ring, 0, a).coords[1:]])
    line = min((inner, outer), key=lambda w: w.length)
    if shapely.Point(line.coords[0]).distance(south) > shapely.Point(line.coords[0]).distance(north):
        line = line.reverse()
    line = _smooth(line)
    along = np.arange(0, line.length, 20.0)
    points = np.array([line.interpolate(d).coords[0] for d in along])
    ahead = np.array([line.interpolate(min(d + 5, line.length)).coords[0] for d in along]) - np.array([line.interpolate(max(d - 5, 0)).coords[0] for d in along])
    # Land lies on the left of a line that runs north with the river on its right.
    left = np.column_stack([-ahead[:, 1], ahead[:, 0]]) / np.hypot(*ahead.T)[:, None]
    behind = points + left * BEHIND
    level = float(np.median(heights.at(*(points - left * 40).T)))
    raw = np.clip(heights.at(*behind.T) - level, LOWEST, HIGHEST)
    padded = np.pad(raw, 8, mode="edge")
    return Bank(line, level, along, np.convolve(padded, np.ones(17) / 17, mode="valid"))


def _smooth(line: shapely.LineString, step: float = 10.0, over: int = 6) -> shapely.LineString:
    points = np.array([line.interpolate(d).coords[0] for d in np.arange(0, line.length + step, step)])
    padded = np.pad(points, ((over, over), (0, 0)), mode="edge")
    kernel = np.ones(2 * over + 1) / (2 * over + 1)
    return shapely.LineString(np.column_stack([np.convolve(padded[:, k], kernel, mode="valid") for k in (0, 1)]))


def shaped(heights: ground.Ground, bank: Bank) -> ground.Ground:
    """The ground with an even slope up from the river along the ghats, instead of what is left of the houses on it."""
    grids = []
    reach = bank.line.buffer(RUN + BLEND, cap_style="flat")
    shapely.prepare(reach)
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        near = shapely.contains_xy(reach, x, y)
        out = grid.copy()
        spots = shapely.points(x[near], y[near])
        at = shapely.line_locate_point(bank.line, spots)
        away = shapely.distance(bank.line, spots)
        foot = shapely.get_coordinates(shapely.line_interpolate_point(bank.line, at))
        next_ = shapely.get_coordinates(shapely.line_interpolate_point(bank.line, np.minimum(at + 2, bank.line.length)))
        before = shapely.get_coordinates(shapely.line_interpolate_point(bank.line, np.maximum(at - 2, 0)))
        ahead = next_ - before
        side = ahead[:, 0] * (y[near] - foot[:, 1]) - ahead[:, 1] * (x[near] - foot[:, 0])
        high = bank.height(at)
        slope = bank.level + high * np.clip(away / RUN, 0, 1) - UNDER * (away < RUN + 4)
        t = np.clip((away - RUN) / BLEND, 0, 1)
        t = t * t * (3 - 2 * t)
        out[near] = np.where(side > 0, slope * (1 - t) + grid[near] * t, np.minimum(grid[near], bank.level))
        grids.append(out)
    return ground.Ground(*grids)


def spans(geography: dict, bank: Bank) -> dict[str, tuple[float, float]]:
    """From where to where along the bank each ghat reaches, in metres."""
    names = [g["name"] for g in geography["ghats"]["list"]]
    at = [bank.line.project(shapely.Point(place.spot(g["at"]))) for g in geography["ghats"]["list"]]
    for (name, a), (other, b) in zip(zip(names, at, strict=True), zip(names[1:], at[1:], strict=True), strict=False):
        if b - a < 12:
            raise ValueError(f"{other} does not lie north of {name}: {a:.0f} and {b:.0f} m along the bank")
    edges = [0.0, *((a + b) / 2 for a, b in zip(at, at[1:], strict=False)), bank.line.length]
    return {name: (a, b) for name, a, b in zip(names, edges, edges[1:], strict=False)}


def flight(bank: Bank, start: float, end: float, extra: dict) -> tuple[tuple[float, float], float, dict]:
    """The middle, the bearing of its front and the recipe of the steps between two places along the bank."""
    p, q = (np.array(bank.line.interpolate(d).coords[0]) for d in (start, end))
    width = float(np.hypot(*(q - p)))
    # A little over the edge, because the bank bends.
    ahead = (q - p) / width
    left = np.array([-ahead[1], ahead[0]])
    # The lowest steps stand in the water.
    depth = RUN + 4
    middle = (p + q) / 2 + left * (depth / 2 - 4)
    turn = float(np.degrees(np.arctan2(-left[0], -left[1])) % 360)
    high = float(bank.height((start + end) / 2))
    shape = {"kind": "ghat", "width": round(width + 1.8, 1), "depth": round(depth, 1), "height": round(high, 1), **extra}
    return (float(middle[0]), float(middle[1])), round(turn, 1), shape


def over(bank: Bank, along: float, depth: float) -> tuple[tuple[float, float], float]:
    """The middle and the bearing of a building so deep that stands over the steps, with its front wall on the upper ones."""
    p, q = (np.array(bank.line.interpolate(d).coords[0]) for d in (along - 8, along + 8))
    ahead = (q - p) / np.hypot(*(q - p))
    left = np.array([-ahead[1], ahead[0]])
    middle = (p + q) / 2 + left * (RUN - FRONT + depth / 2)
    return (float(middle[0]), float(middle[1])), round(float(np.degrees(np.arctan2(-left[0], -left[1])) % 360), 1)


def placed(entries: list[dict], geography: dict, bank: Bank) -> tuple[list[dict], list[dict], list[tuple]]:
    """The landmarks with the ghats among them put in their places, and the other ghats for the map's list of lesser
    buildings, with their land and its years."""
    reach = spans(geography, bank)
    listed = {g["name"]: g for g in geography["ghats"]["list"]}
    own = {e["ghat"] for e in entries if "ghat" in e}
    if missing := (own | {e["above"] for e in entries if "above" in e}) - reach.keys():
        raise ValueError(f"no ghat of the list is called {', '.join(sorted(missing))}")
    out = []
    for entry in entries:
        if "above" in entry:
            start, end = reach[entry["above"]]
            (x, y), turn = over(bank, (start + end) / 2 + entry.get("along", 0), entry["shape"]["depth"])
            lon, lat = place.to_globe(x, y)
            out.append({**{k: v for k, v in entry.items() if k not in ("above", "along")}, "at": [float(lat), float(lon)], "turn": turn, "base": "low"})
            continue
        if "ghat" not in entry:
            out.append(entry)
            continue
        (x, y), turn, shape = flight(bank, *reach[entry["ghat"]], entry.get("shape", {}))
        lon, lat = place.to_globe(x, y)
        out.append({**{k: v for k, v in entry.items() if k != "ghat"}, "at": [float(lat), float(lon)], "turn": turn, "shape": shape, "base": "low"})
    lesser, land = [], []
    for i, (name, (a, b)) in enumerate(reach.items()):
        if name in own:
            continue
        start, wide = place.year(listed[name]["from"]), b - a
        extra = {"platforms": int(wide // 26), "umbrellas": int(wide // 14), "shrines": int(wide // 55) + i % 2, **({"stripes": True} if listed[name].get("stripes") else {})}
        (x, y), turn, shape = flight(bank, a, b, {k: v for k, v in extra.items() if v})
        lesser.append({"at": [round(x, 1), round(y, 1), round(bank.level, 1)], "turn": turn, "shape": shape, "phases": [{"from": start, "to": place.NOW, "look": "whole"}]})
        land.append((place.rectangle(x, y, shape["width"], shape["depth"], turn), start, place.NOW))
    return out, lesser, land


def palaces(entries: list[dict], geography: dict, bank: Bank, seed: int = 1735) -> tuple[list[dict], list[tuple]]:
    """A plain palace over each ghat that had one, for the map's list of lesser buildings, with their land and its years.

    Nearly every ghat has a house of a prince, a rest house or a convent over its steps. Those among the landmarks stand
    where they are, `open` in the geography names the ghats without one, and the rest are placed by rule.
    """
    rng = np.random.default_rng(seed)
    bare = {*geography["ghats"].get("open", []), *(e["above"] for e in entries if "above" in e)}
    listed = {g["name"]: g for g in geography["ghats"]["list"]}
    out, land = [], []
    for name, (a, b) in spans(geography, bank).items():
        throw = rng.random(4)
        start = place.year(listed[name]["from"])
        if name in bare or b - a < 30 or start >= 1950:
            continue
        width, depth = min(b - a - 8, 22 + 16 * throw[0]), 18 + 6 * throw[1]
        (x, y), turn = over(bank, (a + b) / 2, depth)
        base = 7 + 3 * throw[2]
        shape = {
            "kind": "mahal", "width": round(float(width), 1), "depth": round(float(depth), 1), "height": round(float(base + 7 + 5 * throw[3]), 1), "base": round(float(base), 1),
            "towers": 6 if throw[2] > 0.55 else 0, "colour": ("chunar", "cream", "chunar", "red", "white")[int(throw[1] * 5)], **({"chhatris": True} if throw[3] > 0.6 else {}),
        }
        # The foot of its front wall, on the steps.
        foot = bank.level + float(bank.height((a + b) / 2)) * (RUN - FRONT) / RUN - UNDER
        years = max(start, 1700) + int(throw[0] * 30), place.NOW
        out.append({"at": [round(x, 1), round(y, 1), round(foot, 1)], "turn": turn, "shape": shape, "phases": [{"from": years[0], "to": years[1], "look": "whole"}]})
        land.append((place.rectangle(x, y, shape["width"], shape["depth"], turn), *years))
    return out, land
