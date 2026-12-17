"""The houses of Delhi's cities and villages before today's, of which nobody knows each, so they are estimates (city/quarters.py).

In Shahjahanabad the lanes of today are much older than its houses, so lots lie between them. The cities of the
sultans were left one after another, and their houses end with them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.importers.osm import Feature

# Qutb al-Din Aibak takes Delhi, Tughlaqabad is begun, Babur comes, Shahjahanabad is begun, and the uprising and its end.
TURNS = (1192, 1320, 1526, 1639, 1857)
LOT = 240
# The walls keep these to their own ground.
WALLED = {"The Red Fort", "The women's palaces", "Tughlaqabad"}
# Towns outside walls, whose edges frayed into the fields and gardens around them.
OPEN = {"Paharganj", "Sadar Bazaar and Kishanganj", "Sabzi Mandi", "Nizamuddin", "Mehrauli"}


def towns(geography: dict, features: list[Feature], dry: Dry, closed: BaseGeometry, seed: int = 1639) -> list[Building]:
    """Every town and quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        if quarter.name in OPEN:
            quarter.area = rough(rough(quarter.area, 55, 520), 22, 180)
        elif quarter.name not in WALLED and styles[quarter.name] != "colonial":
            quarter.area = rough(quarter.area, 22, 180)
    old = [q for q in found if styles[q.name] == "mughal"]
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in old]))])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    houses = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=430, block=2600)
    return on_land(houses, dry)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "colonial":
        # Bungalows in their compounds, low and white, with a few offices of two floors.
        return Building(shape, "villa" if throw < 0.8 else "khedival", rng.uniform(5.5, 8) if throw < 0.8 else rng.uniform(9, 12), start, end, seed=seed, paved=False)
    if style == "village" or start < 1192:
        return Building(courtyard(shape, 4) if throw < 0.3 else shape, "mudbrick", rng.uniform(3, 5.5), start, end, seed=seed)
    if style == "sultanate":
        # Rubble and mud, mostly of one floor, and some houses of stone with two.
        return Building(courtyard(shape, 4.5) if throw < 0.35 else shape, "mudbrick" if rng.random() < 0.65 else "bayed", rng.uniform(3.5, 7.5), start, end, seed=seed)
    if style == "palace":
        # The courts of the women's palaces in the Red Fort, of white plaster and marble, of one or two floors.
        return Building(courtyard(shape, 7) if throw < 0.7 else shape, "khedival", rng.uniform(5, 9), start, end, seed=seed)
    # The houses of the Mughal city: of brick and plaster around a court, with balconies over the lanes, of two to four floors.
    tall = 1.25 if start > 1850 else 1.0
    return Building(courtyard(shape, 5) if throw < 0.45 else shape, "bayed" if rng.random() < 0.8 else "mudbrick", rng.uniform(6, 12) * tall, start, end, seed=seed)


def villages(geography: dict, dry: Dry, closed: BaseGeometry, seed: int = 1303) -> list[Building]:
    """The villages of the plain. Each has a core and often a hamlet or two, larger by water and smaller on the dry rock."""
    rng = np.random.default_rng(seed)
    ridge = shapely.union_all([place.area(points) for points in geography["ridge"]])
    wet = dry.waters.ages[0][1]
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        size = entry["radius"] * float(np.clip(rng.lognormal(0, 0.3), 0.55, 1.6))
        if ridge.distance(shapely.Point(x, y)) < 500:
            size *= 0.7
        elif wet.distance(shapely.Point(x, y)) < 900:
            size *= 1.15
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float) * rng.uniform(0.75, 1.1)
        cores = [(x, y, size)]
        for _ in range(int(rng.choice([0, 1, 1, 2]))):
            turn, away = rng.uniform(0, 2 * np.pi), size * rng.uniform(1.4, 2.2)
            cores.append((x + np.cos(turn) * away, y + np.sin(turn) * away, size * rng.uniform(0.3, 0.5)))
        for part, (cx, cy, reach) in enumerate(cores):
            entries.append(Quarter(f"{entry['name']} {part}" if part else entry["name"], _blob(cx, cy, reach, rng), years, shares, 170))
    build = lambda _, shape, start, end, rng: house("village", shape, start, end, rng)  # noqa: E731
    return on_land(laid_out(entries, closed, [], build, turns=(1192, 1857), rng=rng, lot=430, block=1500), dry)


def _blob(x: float, y: float, reach: float, rng: np.random.Generator) -> BaseGeometry:
    """An uneven patch, longer one way than the other, as a village grows along a lane or a bank."""
    turns = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    long, heading = rng.uniform(1.0, 1.9), rng.uniform(0, np.pi)
    out = reach * rng.uniform(0.6, 1.15, len(turns))
    u, v = np.cos(turns) * out * long ** 0.5, np.sin(turns) * out / long ** 0.5
    ring = shapely.Polygon(np.column_stack([x + u * np.cos(heading) - v * np.sin(heading), y + u * np.sin(heading) + v * np.cos(heading)]))
    return rough(ring.buffer(25).buffer(-25), 28, 150)
