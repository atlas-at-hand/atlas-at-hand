"""The houses of Uppsala before today's.

The streets of the town on both banks of the Fyris were laid out again in a grid in the 1640s, and the suburbs of the
19th century grew along roads that are today's streets. So the houses before today's stand along today's streets,
from the year the town reached a place (`growth` in content/uppsala/geography.yaml) until today's building takes their
ground. That is an assumption, and so are the houses' sizes and years. Outside the town of the Middle Ages the
outlines are tested at places moved by up to a few hundred metres, and fewer lots are built on near the town's edge
(Vilnius's `Ragged` and `Rim`), so the town thins out along its roads rather than ending in a line. Where and from
when houses were of brick and stone is drawn by hand (`stone`); elsewhere they are of timber, bare until the 17th
century and then painted red or ochre. Fires end some of them, and a house waits until its ground is dry. The farms
and villages around the town are Stockholm's (`villages`).
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.special import ndtr
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.st_petersburg.fabric import on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import _patches
from atlas.derivations.vilnius.fabric import REACH, Ragged, Rim, blocks
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the town of the 1640s, in the suburbs near it, and further out.
CROWDED, NEAR, FAR = (11.0, 13.0), (14.0, 10.0), (16.0, 8.0)
# Within these distances of Stora torget, the town's market square on the east bank.
TOWN, SUBURBS = 650, 2600
MIDDLE = [59.8590, 17.6385]
# The share of the street front that was fences, gates and empty lots in the suburbs, before 1800 and after it, and in the town.
OPEN, OPEN_TOWN = (0.42, 0.25), 0.15
# Behind the houses on the street, a yard this deep, then sheds, stables and wings along its edge, and a garden in the rest.
YARD, BACK = 6.0, (10.0, 7.0)
BACK_FILL = ((TOWN, 0.4), (SUBURBS, 0.12), (np.inf, 0.08))
# Red and ochre paint on timber spread from the 17th century; before it the logs were bare.
PAINTED = (1620, 1760)
WOOD_LASTS = (45, 110)
STONE_LASTS = (120, 260)
# Most houses that stood in these years were changed in them: the grid of the 1640s and the town of the 1880s and 1890s.
TURNS = (1645, 1885)
# Within RIM metres of the town's edge at its largest, fewer houses after 1840 were built (Vilnius's `Rim`). From TOWN
# out to SUBURBS up to this extra share of their lots stayed gardens and fields.
LATE, FARTHER = 1840, 0.3


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1273) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from Östra Aros on, until something later needs their ground, and the gardens inside the
    blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s.get("share", 1.0), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    middle_ = place.spot(MIDDLE)
    grown = shapely.union_all([place.area(a) for entry in geography["growth"] for a in entry["areas"]])
    edge = Ragged(middle_)
    rim = Rim(shapely.union_all([grown, closed.buffer(40)]))
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int | None:
        reached = edge.reached(growth, at)
        if reached is None:
            return None
        start = max(reached, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick or stone, and the share of them in the two centuries before."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1890, 0.0))

    def thin(at: shapely.Point, away: float) -> float:
        return 0.0 if away < TOWN else rim(edge.point(at))

    for block in blocks(features, geography, closed, grown.buffer(REACH[1])):
        middle = block.representative_point()
        first = edge.reached(growth, middle) or last
        away = float(np.hypot(middle.x - middle_[0], middle.y - middle_[1]))
        size = CROWDED if away < TOWN else NEAR if away < SUBURBS else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            start = begins(at, first)
            if start is not None and not parks.contains(at):
                out += _lot(shape, at, start, fires, stony(at), away, thin(at, away), rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                start = begins(at, first)
                if start is None or parks.contains(at):
                    continue
                if rng.random() < fill:
                    out += _lot(shape, at, start + int(rng.integers(5, 40)), fires, stony(at), away, thin(at, away), rng, back=True)
                    sheds.append(shape)
                elif away < SUBURBS:
                    # An empty piece of the yard has a fruit tree, as long as no later house takes it.
                    yards.append((shape, start))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            start = begins(garden.representative_point(), first)
            if start is not None and garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, start))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stone: tuple[int, float], away: float,
         thin: float, rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is lower. Near the town's edge, by `thin`, more of the houses after LATE stay unbuilt."""
    out = []
    throw, early = rng.random(), rng.random()
    if away >= TOWN:
        # Some streets of the suburbs were built up all along, others had more fences and gardens than houses.
        throw = 0.35 * throw + 0.65 * float(ndtr(_patches()(at.x, at.y)))
    required, share = stone
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            stony = first >= required or (early < share and first >= required - 200)
            lasts = STONE_LASTS if stony else WOOD_LASTS
            until = last if last - first < lasts[1] or first > 1890 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < (0.6 if not stony else 0.3):
                    until = turn + int(rng.integers(-5, 30))
            late = first > LATE
            open_ = OPEN_TOWN if away < TOWN else OPEN[first > 1800] + late * FARTHER * min((away - TOWN) / (SUBURBS - TOWN), 1.0)
            if throw > open_ + (1 - open_) * thin * late:
                house = _house(shape, first, min(until, last), away, stony, rng, back)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, stone: bool, rng: np.random.Generator, back: bool = False) -> Building:
    seed = int(rng.integers(1, 32000))
    if not stone:
        # Timber houses of one storey, or two in the town, under steep roofs: bare logs at first, then painted red or ochre.
        height = rng.uniform(4.5, 8) if away < TOWN else rng.uniform(3.6, 6.5)
        painted = rng.random() < np.interp(start, PAINTED, (0.0, 1.0))
        front = part(shape, rng) if back or away >= TOWN else shape.buffer(-rng.uniform(0.5, 1.0), join_style="mitre")
        if front.geom_type != "Polygon" or front.area < 30:
            front = part(shape, rng)
        return roofed(Building(shapely.geometry.polygon.orient(front), "falu" if painted else "log", height, start, end, seed=seed), 0.9)
    if start < 1700:
        # Houses of brick and stone of two or three storeys: the canons' and the professors' houses by the cathedral.
        return roofed(Building(shape, "medieval", rng.uniform(8, 12), start, end, seed=seed), 0.9)
    if start < 1870:
        # Plastered houses of brick in yellow, ochre and pink.
        height = rng.uniform(8, 13) if away < TOWN else rng.uniform(7, 10)
        return roofed(Building(shape, "biedermeier", height, start, end, seed=seed), 0.55)
    # Blocks of flats of the 1880s to 1910s, of four or five storeys.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(14, 19), start, end, seed=seed), 0.35)
