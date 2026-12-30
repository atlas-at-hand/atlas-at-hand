"""The houses of Dubrovnik of which nothing is left, laid out by rule (city/quarters.py), so each is an estimate.

The town on the rock and the suburb across the shallow water burned on 16 August 1296. Since then the streets have been those of today, and the houses
inside the walls stand on today's lots (modern.py). Here are the quarters until that fire, those lost since, the suburbs outside the walls and the villages.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.alexandria.waters import Wet, on_land
from atlas.derivations.cairo.river import rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters

# The fire of the suburb and most of the town, and the earthquake with its fire.
FIRE, QUAKE = 1296, 1667
TURNS = (614, 1080, FIRE, QUAKE)
# The years for which the ruins of the houses lay about.
FALLS = {614: (20, 160), FIRE: (1, 5), QUAKE: (2, 22)}
LOT = 120


def towns(geography: dict, wet: Wet, closed: BaseGeometry, seed: int = 1296) -> list[Building]:
    """The quarters of `towns`. `closed` is ground without houses in every age."""
    rng = np.random.default_rng(seed)
    entries = geography["towns"]
    styles = {e["name"]: e["style"] for e in entries}
    out = []
    # Quarters of one layer share the ground between them, and those of another age lie over them.
    for layer in dict.fromkeys(e["layer"] for e in entries):
        found = quarters([{"slack": 2, **e} for e in entries if e["layer"] == layer], lot=LOT)
        for quarter in found:
            build = lambda _, shape, start, end, rng, style=styles[quarter.name]: house(style, shape, start, end, rng)  # noqa: E731
            out += laid_out([quarter], closed, [], build, turns=TURNS, rng=rng, lot=quarter.lot, block=quarter.lot * 5, gap=2.4 if quarter.lot < 200 else 5)
    return on_land(out, wet)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "roman":
        return roofed(Building(courtyard(shape, 5) if throw < 0.4 else shape, "domus", rng.uniform(4, 7.5), start, end, seed=seed), 0.32)
    if style == "slope":
        # Across the water most houses were of wood until the fire, under boards, straw or some tiles.
        kind = "wooden" if throw < 0.72 else "medieval"
        return roofed(Building(shape, kind, rng.uniform(3.2, 7), start, end, seed=seed), 0.55)
    if style == "rock":
        # On the rock the houses were of stone and lime, small at first and higher as room ran out.
        tall = rng.uniform(3.2, 6) if start < 1000 else rng.uniform(5, 10)
        return roofed(Building(shape, "ragusan" if throw < (0.55 if start < 1000 else 0.8) else "wooden", tall, start, end, seed=seed), 0.42)
    if style == "villas":
        # Country houses of the patricians, long and low, and those of their farmers and shipwrights.
        big = shape.area > 200
        return roofed(Building(shape, "ragusan", rng.uniform(6, 8.5) if big else rng.uniform(3.4, 6.4), start, end, seed=seed), 0.42)
    return roofed(Building(shape, "ragusan", rng.uniform(3.4, 7.2) if style == "suburb" else rng.uniform(8, 13), start, end, seed=seed), 0.42)


def villages(geography: dict, wet: Wet, closed: BaseGeometry, seed: int = 1427) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        stretch, turn = entry.get("stretch", 0.6), np.radians(90 - entry.get("bearing", 120))
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], rough(ring.buffer(20).buffer(-20), 12, 90), years, np.array([share for _, share in entry["levels"]], float), 230))
    build = lambda _, shape, start, end, rng: farm(shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(QUAKE,), rng=rng, lot=230, block=700, gap=9), wet)


def farm(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a village: a small stone house in a yard."""
    middle = shape.representative_point()
    box = place.rectangle(middle.x, middle.y, rng.uniform(5.5, 8), rng.uniform(8, 13), float(rng.normal(20, 25)))
    return roofed(Building(shapely.geometry.polygon.orient(box), "ragusan" if start > 1300 or rng.random() < 0.5 else "wooden", rng.uniform(3.2, 6.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.45)
