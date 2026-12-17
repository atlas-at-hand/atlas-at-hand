"""Trees of Mexico City: willows along the chinampas, the woods of Chapultepec, the country around the lake, and today's parks."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting, scatter
from atlas.derivations.mexico_city.lake import DITCH, Dry, Lake, ditches

# Cypresses (ahuehuetes) and oaks around the lake. Willows (ahuejotes) are narrow, and are drawn as cypresses.
COUNTRY = {"round": 0.7, "cypress": 0.2, "pine": 0.1}


def plant(green: list, avenues: list, geography: dict, found: Lake, waters, buildings: list[Building]) -> np.ndarray:
    trees = Planting(waters.today, buildings, seed=1521)
    rng = trees.rng
    trees.parks(green, {"round": 0.75, "pine": 0.1, "palm": 0.08, "cypress": 0.07})
    trees.avenues(avenues)
    for garden in geography["gardens"]:
        shape, first, last = place.area(garden["area"]), place.year(garden["from"]), place.year(garden["to"])
        for x, y in scatter(shape, int(shape.area / garden.get("spread", 200)), rng):
            kind = rng.choice(["round", "cypress"], p=[0.6, 0.4])
            trees.add(x, y, rng.uniform(10, 22), kind, first + int(rng.integers(0, 30)), min(last + int(rng.integers(0, 40)), place.NOW))
    dry = Dry(found)
    for entry in geography["lake"].get("chinampas", []):
        shape = place.area(entry["area"])
        banks = ditches(*shape.bounds[::2])
        willows(trees, dry, shape, place.year(entry["from"]), place.year(entry.get("to", 1900)), columns=np.concatenate([banks - 2.5, banks + DITCH + 2.5]))
    # The barrios of the island city had their own chinampas between the houses, until the conquest.
    open_ = shapely.union_all([place.area(s["area"]) for s in geography["squares"]] + [place.area(t["area"]) for t in geography["towns"] if t["style"] != "barrio"])
    for town in geography["towns"]:
        if town["style"] == "barrio":
            willows(trees, dry, place.area(town["area"]).difference(open_), place.year(town["levels"][0][0]) + 20, 1540, row=36.0)
    country(trees, dry)
    return trees.all()


def willows(trees: Planting, dry: Dry, shape, start: int, end: int, row: float = 28.0, columns: np.ndarray | None = None) -> None:
    """Rows of willows along the edges of the beds, which their roots hold together, `row` apart or in the given columns. None grows in the lake."""
    rng = trees.rng
    x0, y0, x1, y1 = shape.bounds
    x, y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1, row) if columns is None else columns, np.arange(y0, y1, 9.0)))
    keep = (rng.random(len(x)) < 0.55) & shapely.contains_xy(shape, x, y)
    x, y = x[keep], y[keep]
    land = np.array([start if since is None else since + 10 for since in dry.many(x, y)])
    firsts = np.maximum(start, land) + rng.integers(0, 60, len(x))
    for px, py, first, height, last, dx, dy in zip(x, y, firsts, rng.uniform(8, 14, len(x)), end + rng.integers(-40, 40, len(x)), *rng.normal(0, 1.5, (2, len(x))), strict=True):
        trees.add(px + dx, py + dy, height, "cypress", int(first), int(last))


def country(trees: Planting, dry: Dry, count: int = 2400) -> None:
    """Groups of trees on the land around the lake, thicker before there were fields. What was lake grows none until it is land."""
    rng = trees.rng
    rows = []
    for i, (x, y) in enumerate(rng.uniform(-place.HALF, place.HALF, (count, 2))):
        early = i % 3 == 0
        for dx, dy in rng.normal(0, 45, (int(rng.integers(5, 16)), 2)):
            start, end = (-1200, int(rng.integers(-300, 1300))) if early else (int(rng.integers(-1150, 1500)), int(rng.integers(1880, 1960)))
            kind = rng.choice(list(COUNTRY), p=list(COUNTRY.values()))
            rows.append((x + dx, y + dy, start, end, kind, rng.uniform(8, 16) if kind != "pine" else rng.uniform(12, 20), int(rng.integers(10, 80))))
    at = np.array([row[:2] for row in rows])
    for (x, y, start, end, kind, height, wait), since in zip(rows, dry.many(at[:, 0], at[:, 1]), strict=True):
        if since is not None:
            start = max(start, since + wait)
        if end - start > 30:
            trees.add(x, y, height, kind, start, end)
