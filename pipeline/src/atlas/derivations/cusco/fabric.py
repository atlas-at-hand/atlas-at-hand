"""The houses of Cusco before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The Inca city was a grid of walled compounds (kancha): rooms of fitted stone under steep thatch around a yard. The
Spanish took them over, burned in the siege of 1536, and built their houses with patios on the Inca walls, so lots lie
between today's streets in every age. Before the Inca, the Killke lived in small houses of field stone and thatch.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import box_around, courtyard
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.mexico_city.fabric import town
from atlas.importers.osm import Feature

# Pachacuti's city, the Spanish city, the earthquake of 1650 and the 20th century: houses changed with each.
INCA, SIEGE, QUAKE = 1440, 1536, 1650
TURNS = (INCA, 1534, QUAKE, 1880)
LOT = 900
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "secondary", "primary", "footway", "steps", "service"}
# Steep thatch: metres of rise for each metre in from the eaves.
THATCH, TILES = 1.25, 0.5


def lanes(features: list[Feature], towns: BaseGeometry) -> BaseGeometry:
    """Today's streets inside the towns, as ground without houses."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in LANES]
    return shapely.union_all([line.buffer(3.5 if line.length > 300 else 2.2, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])


def kancha(lot: shapely.Polygon, start: int, end: int, seed: int, rng: np.random.Generator, *, fine: bool) -> list[Building]:
    """A walled compound: an enclosing wall, and long rooms under thatch along its sides, facing the yard."""
    box = box_around(lot)
    sides = [(box[i], box[(i + 1) % 4]) for i in range(4)]
    middle = box.mean(axis=0)
    out = []
    # The wall around it, as high as a man and a half, of fitted stone in the middle of the city.
    if (wall := clean(courtyard(lot, 1.2), 0.3)) is not None and len(wall.interiors) == 1:
        out.append(Building(wall, "inca" if fine else "hut", rng.uniform(2.6, 3.4), start, end, seed=seed))
    deep = rng.uniform(5.5, 7.0)
    for a, b in sides:
        length = float(np.hypot(*(b - a)))
        if length < 14 or rng.random() < (0.05 if fine else 0.3):
            continue
        along = (b - a) / length
        inward = middle - (a + b) / 2
        inward -= along * (inward @ along)
        inward /= max(float(np.hypot(*inward)), 1e-9)
        gap = rng.uniform(2.5, 5.0)
        p, q = a + along * gap + inward * 1.0, b - along * gap + inward * 1.0
        room = shapely.Polygon([p, q, q + inward * deep, p + inward * deep]).intersection(lot.buffer(-0.9))
        room = clean(room, 0.4) if room.geom_type == "Polygon" else None
        if room is not None and room.area > 30:
            out.append(roofed(Building(room, "inca" if fine else "hut", rng.uniform(3.2, 4.2) if fine else rng.uniform(2.6, 3.2), start, end, seed=seed + len(out)), THATCH))
    return out


def burned(lot: shapely.Polygon, start: int, end: int, seed: int, rng: np.random.Generator) -> list[Building]:
    """What the fire of 1536 left of a compound: its walls of stone without roofs."""
    out = []
    for width in (0.9, 6.0):
        ring = clean(courtyard(lot, width), 0.3)
        if ring is not None and len(ring.interiors) == 1:
            out.append(Building(ring.difference(ring.buffer(-0.8)) if width > 1 else ring, "inca", rng.uniform(1.8, 3.0), start, end, seed=seed, paved=False))
    return [b for b in out if b.shape.geom_type == "Polygon"]


def homestead(lot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """A family's houses before the Inca: two to four small houses, round or oblong, around a yard, some behind a low wall
    of field stone. Some lots are only fields, and some hold a larger kin group, so the farms do not stand evenly."""
    x, y = lot.representative_point().coords[0]
    throw = rng.random()
    if throw < 0.2:
        return []
    count = int(rng.integers(2, 5)) if throw < 0.75 else int(rng.integers(5, 9))
    yard = rng.uniform(2.5, 4.5) * (1.0 if count < 5 else 1.8)
    turn = rng.uniform(0, 2 * np.pi)
    out = []
    for i in range(count):
        a = turn + i * (2 * np.pi / count) * rng.uniform(0.75, 1.0)
        away = yard + 2.5 + (rng.uniform(0, 4) if count >= 5 else 0)
        px, py = x + np.cos(a) * away, y + np.sin(a) * away
        if rng.random() < 0.55:
            shape = shapely.Point(px, py).buffer(rng.uniform(1.8, 2.6), quad_segs=3)
        else:
            shape = place.rectangle(px, py, rng.uniform(3.5, 5.5), rng.uniform(3, 4), np.degrees(a) + 90)
        shape = shapely.geometry.polygon.orient(shape)
        if lot.contains(shape):
            # Houses of the first years shown are there from the start.
            first = start if start <= place.here().first + 20 else start + int(rng.integers(0, 15))
            out.append(roofed(Building(shape, "hut", rng.uniform(1.8, 2.4), first, end, seed=int(rng.integers(1, 32000))), THATCH))
    inner = lot.buffer(-1.0)
    if out and rng.random() < 0.4 and inner.geom_type == "Polygon" and (wall := clean(courtyard(inner, 0.6), 0.3)) is not None and len(wall.interiors) == 1:
        out.append(Building(wall, "hut", 1.1, start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 1438) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]))])
    made: list[Building] = []
    compounds: dict[int, list[tuple[int, int]]] = {}
    shapes: dict[int, shapely.Polygon] = {}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        style, seed_ = styles[quarter.name], int(rng.integers(1, 32000))
        if start < INCA:
            made.extend(homestead(shape, start, min(end, SIEGE), rng))
        elif start < 1534:
            # The compounds burned in the siege of 1536, and their walls stood until the Spaniards built on them.
            end = min(end, SIEGE)
            fine = style == "core" or (style == "barrio" and rng.random() < 0.25)
            made.extend(kancha(shape, start, end, seed_, rng, fine=fine))
            compounds.setdefault(id(shape), []).append((start, end))
            shapes[id(shape)] = shape
        else:
            made.append(house(style, shape, start, end, rng, seed_))
        return Building(shape, "hall", 0, start, start, seed=seed_)

    rng = np.random.default_rng(seed)
    laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=rng, lot=LOT, block=4200)
    # The burned walls stand until the next house on the lot, or for a few decades.
    starts_on = _starts_on(made, shapes)
    for key, spans in compounds.items():
        if any(end == SIEGE for _, end in spans):
            after = min((s for s in starts_on.get(key, []) if s >= SIEGE), default=SIEGE + int(rng.integers(15, 45)))
            made.extend(burned(shapes[key], SIEGE, max(after, SIEGE + 4), int(rng.integers(1, 32000)), rng))
    return [b for b in made if b.end - b.start >= 4]


def _starts_on(made: list[Building], shapes: dict[int, shapely.Polygon]) -> dict[int, list[int]]:
    """The years in which a house of the Spanish city began on each lot of a compound."""
    tree = shapely.STRtree([b.shape for b in made])
    out: dict[int, list[int]] = {}
    for key, lot in shapes.items():
        inside = lot.buffer(-1.5)
        for i in tree.query(inside, predicate="intersects"):
            b = made[int(i)]
            if b.start > SIEGE - 3 and b.kind != "inca":
                out.setdefault(key, []).append(b.start)
    return out


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, seed: int) -> Building:
    """A house of the Spanish city: rooms of adobe on Inca walls around a patio, whitewashed, under red tiles."""
    throw = rng.random()
    if style in ("core", "bank"):
        # Two floors around one or two patios.
        tall = rng.uniform(6.5, 9) if start < 1880 else rng.uniform(7, 11)
        kind = "courtyard" if start < 1880 or throw < 0.6 else "plastered"
        return roofed(Building(courtyard(shape, rng.uniform(6, 8)) if throw < 0.75 else shape, kind, tall, start, end, seed=seed), TILES)
    if start < 1800 and throw < 0.35:
        # Many in the parishes of the Indians kept thatch.
        return roofed(Building(_smaller(shape, rng), "hut", rng.uniform(2.8, 3.6), start, end, seed=seed, paved=False), THATCH)
    return roofed(Building(courtyard(shape, 5) if throw < 0.6 else _smaller(shape, rng), "courtyard", rng.uniform(3.6, 5.5), start, end, seed=seed), TILES)


def _smaller(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """A house that leaves a yard on its lot."""
    part = rng.uniform(0.55, 0.8)
    smaller = shapely.affinity.scale(shape, part, part)
    return clean(smaller, 0.4) or shape


def villages(geography: dict, closed: BaseGeometry, seed: int = 1200) -> list[Building]:
    """The villages of the valley: farmers before the Inca, the towns of the Inca's people and the parishes of later times."""
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        ring = town(place.spot(entry["at"]), entry["size"], entry.get("turn", 0), rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), entry.get("lot", 420)))
    made: list[Building] = []

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if start < 1534:
            made.extend(homestead(shape, start, min(end, 1560), rng))
        else:
            made.append(house("village", shape, start, end, rng, int(rng.integers(1, 32000))))
        return Building(shape, "hall", 0, start, start)

    laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=LOT, block=1500)
    return [b for b in made if b.end - b.start >= 4]
