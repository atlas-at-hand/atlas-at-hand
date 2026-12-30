"""The houses of Caral and of the settlements around it, of which nobody knows each, so they are estimates (city/quarters.py).

The first houses were of poles of willow and cane with clay on them, in groups around small yards. From about 2600 BCE on more
and more were rebuilt with walls of stone and clay plaster. In the great residential quarter of the upper half each had several
rooms on 50 to 300 square metres, and in the lower half they were smaller. The abandoned city sank under sand. Where the
excavators cleared a quarter, the feet of its walls lie open from then on (`excavated` in content/caral/geography.yaml).

Later people lived in huts at the edge of the valley, then on the farms and in the villages of today.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import box_around
from atlas.derivations.city.quarters import Quarter, laid_out, quarters

# The years around which many houses gave way to others: the great rebuilding, the enlargement, and the smaller stones of the late city.
TURNS = (-2599, -2299, -2099)
# From when on houses had walls of stone, and what share of them by style. The rest stayed of cane.
STONE, SHARE = -2620, {"great": 0.95, "small": 0.75, "village": 0.4, "hut": 0.0}
LOTS = {"great": 260, "small": 95, "village": 170, "hut": 120}
# The houses whose walls lie open are those that stood in this year, and this is what is left of their height in metres.
SHOWN, FEET = -2200, 0.8
# Over so many metres the houses of a village thin out towards its edge, which nobody has mapped.
FRINGE = 70


def house(style: str, lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """Rooms wall to wall around a yard."""
    a, b, _, d = box_around(lot)
    long, wide = float(np.hypot(*(b - a))), float(np.hypot(*(d - a)))
    if min(long, wide) < 5:
        return []
    u, v = (b - a) / long, (d - a) / wide
    stone = start >= STONE and rng.random() < SHARE[style]
    size = 6.2 if style == "great" else 4.6
    across, along = max(1, round(long / size)), max(1, round(wide / size))
    yard = (int(rng.integers(0, across)), int(rng.integers(0, along)))
    seed, high = int(rng.integers(1, 32000)), rng.uniform(2.3, 3.0) if style == "great" else rng.uniform(1.9, 2.5)
    out = []
    for i in range(across):
        for j in range(along):
            if (across * along > 2 and (i, j) == yard) or (not stone and rng.random() < 0.25):
                continue
            w, h = long / across, wide / along
            corner = a + u * (i * w + 0.2) + v * (j * h + 0.2)
            w, h = w * rng.uniform(0.86, 0.97), h * rng.uniform(0.86, 0.97)
            room = clean(shapely.Polygon([corner, corner + u * w, corner + u * w + v * h, corner + v * h]).intersection(lot), 0.2)
            if room is None or room.area < 6:
                continue
            kind = "adobe" if stone else "hut" if rng.random() < 0.35 else "quincha"
            out.append(Building(room, kind, high * rng.uniform(0.92, 1.06), start, end, seed=seed + len(out), paved=style != "hut"))
    return out


def settlements(geography: dict, closed: BaseGeometry, seed: int = 2627) -> list[Building]:
    """Every quarter and every village of every age."""
    entries = geography["quarters_of_houses"]
    styles = {entry["name"]: entry["style"] for entry in entries}
    found = [Quarter(q.name, q.area, q.years, q.shares, entry.get("lot", LOTS[entry["style"]]), entry.get("slack", 20))
             for q, entry in zip(quarters(entries), entries, strict=True)]
    made: list[Building] = []

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if styles[quarter.name] != "village" or quarter.area.boundary.distance(shape.centroid) > rng.uniform(0, FRINGE):
            made.extend(house(styles[quarter.name], shape, start, end, rng))
        return Building(shape, "hall", 0, start, start)

    laid_out(found, closed, [], build, turns=TURNS, rng=np.random.default_rng(seed), lot=170, block=1100, gap=3.2)
    return [b for b in made if b.end - b.start >= 5]


def walls(room: shapely.Polygon) -> shapely.Polygon:
    """The walls of a room without what is between them."""
    inner = shapely.set_precision(room.buffer(-0.5, join_style="mitre"), 0.01)
    if inner.geom_type != "Polygon" or inner.area < 3:
        return room
    return shapely.geometry.polygon.orient(shapely.Polygon(room.exterior, [inner.exterior.coords]))


def laid_open(houses: list[Building], entries: list[dict]) -> list[Building]:
    """The feet of the walls in the quarters that were dug out."""
    out = []
    for entry in entries:
        area, year = place.area(entry["area"]), place.year(entry["from"])
        shapely.prepare(area)
        out += [Building(walls(b.shape), "roofless", FEET, year, place.NOW, seed=b.seed, paved=False)
                for b in houses if b.start <= SHOWN < b.end and b.kind == "adobe" and area.contains(b.shape.centroid)]
    return out
