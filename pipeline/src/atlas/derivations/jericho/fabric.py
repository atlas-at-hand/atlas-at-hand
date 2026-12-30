"""The houses of Jericho before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The quarters are drawn by hand in content/jericho/geography.yaml, with the share of their lots built on in each age: round huts of the first camps, round
houses of clay bricks, rooms with floors of red lime around yards, the crowded towns of the Bronze and Iron Ages on the mound, the garden city of the
Hasmoneans, the villages of the Middle Ages and of the Ottomans, and the tents and clay huts of the refugee camps. A house on the mound stands on the
ground of its own age, and ends when the ground rises over it.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import HIP, Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.jericho.relief import Ages

# Around these years many houses gave way to others: fires, conquests and new towns.
TURNS = (-7800, -2700, -2350, -1550, -586, -31, 70, 614, 749, 1187, 1840, 1950)
# Square metres of a lot and the width of the lanes, by style.
LOTS = {"camp": (120, 7.0), "round": (62, 2.5), "rooms": (110, 2.6), "tell": (105, 2.2), "villa": (900, 14.0), "village": (170, 5.0), "town": (260, 5.0), "tents": (95, 4.0)}


def towns(geography: dict, closed: shapely.Geometry, seed: int = 8300) -> list[Building]:
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["towns"]:
        # Quarters may lie on one another, since they are of different ages.
        [quarter] = quarters([entry])
        out += _filled(quarter, entry["style"], closed, geography["gardens"], rng)
    return out


def villages(geography: dict, closed: shapely.Geometry, seed: int = 1596) -> list[Building]:
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.6, 1.1, len(turns))
        ring = shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach]))
        years, shares = zip(*((place.year(y), s) for y, s in entry["levels"]), strict=True)
        out += _filled(Quarter(entry["name"], ring, np.array(years), np.array(shares, float), 0, 6), entry.get("style", "village"), closed, [], rng)
    return out


def _filled(quarter: Quarter, style: str, closed: shapely.Geometry, gardens: list, rng: np.random.Generator) -> list[Building]:
    lot, gap = LOTS[style]
    quarter.lot = lot
    build = lambda _, shape, start, end, own: house(style, shape, start, end, own)  # noqa: E731
    return laid_out([quarter], closed, gardens, build, turns=TURNS, rng=rng, lot=lot, block=lot * (4 if style in ("round", "camp") else 9), gap=gap, lasts=(70, 160) if style in ("round", "camp", "tents") else (110, 260))


def _oval(shape: shapely.Polygon, wide: float) -> shapely.Polygon:
    x, y = shape.centroid.coords[0]
    return shapely.geometry.polygon.orient(shapely.Point(x, y).buffer(wide / 2, quad_segs=3))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "camp":
        # Huts of poles, reeds and skins, which nobody built to last.
        return Building(_oval(shape, rng.uniform(3, 4.6)), "hut", rng.uniform(1.9, 2.6), start, end, seed=seed, paved=False)
    if style == "round":
        # One room of clay bricks sunk a little into the ground, under a roof of branches and clay.
        return Building(_oval(shape, rng.uniform(4.6, 6.2)), "mudbrick", rng.uniform(2.1, 2.8), start, end, seed=seed)
    if style == "rooms":
        return Building(courtyard(shape, 3) if throw < 0.35 else shape, "adobe" if rng.random() < 0.4 else "mudbrick", rng.uniform(2.4, 3.2), start, end, seed=seed)
    if style == "tell":
        return Building(courtyard(shape, 3) if throw < 0.35 else shape, "mudbrick" if rng.random() < 0.75 else "adobe", rng.uniform(2.6, 3.6) if rng.random() < 0.7 else rng.uniform(5, 6), start, end, seed=seed)
    if style == "villa":
        # Houses of the rich among their palms: clay bricks on field stones, with white plaster, around a court.
        return Building(courtyard(shapely.affinity.scale(shape, 0.72, 0.72), 5.5), "whitewashed" if throw < 0.6 else "mudbrick", rng.uniform(3.6, 6.4), start, end, seed=seed, paved=False)
    if style == "tents":
        # The first winter in tents, then huts of clay bricks that the refugees made themselves.
        if start < 1953:
            return Building(shapely.affinity.scale(shape, 0.5, 0.5), "canvas", 1.1, start, min(end, 1951 + int(rng.integers(0, 4))), HIP, 1.5, seed=seed, paved=False)
        return Building(courtyard(shape, 3.2) if throw < 0.4 else shapely.affinity.scale(shape, 0.8, 0.8), "mudbrick", rng.uniform(2.3, 2.9), start, end, seed=seed)
    if style == "town" and start < 1187:
        return Building(courtyard(shape, 4.5) if throw < 0.6 else shape, "mudbrick" if rng.random() < 0.6 else "adobe", rng.uniform(3, 5.6), start, end, seed=seed)
    # Low huts of field stones and clay with yards behind hedges of thorns, under flat roofs.
    return Building(shapely.affinity.scale(shape, 0.8, 0.8), "mudbrick" if throw < 0.8 else "adobe", rng.uniform(2.2, 3.4), start, end, seed=seed)


def on_ages(houses: list[Building], ages: Ages) -> list[Building]:
    """Those on a mound, each on the ground of its age. When the ground rises, the house under it is gone."""
    spans, out = ages.spans(), []
    shapely.prepare(ages.land)
    for b in houses:
        if not ages.land.contains(b.shape.centroid):
            out.append(b)
            continue
        first, until, own = next(span for span in spans if span[0] <= b.start < span[1])
        if until - b.start < 12:
            first, until, own = next(span for span in spans if span[0] == until)
            b.start = first
        b.end, b.ground = min(b.end, until), own
        if b.end - b.start >= 12:
            out.append(b)
    return out
