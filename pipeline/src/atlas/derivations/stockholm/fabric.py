"""The houses of Stockholm before today's, and of the farms and villages around it.

Most lanes of the town between the bridges are medieval, and the grids that were laid over the malmar in the 1630s
and 1640s are today's streets there, so the houses before today's stand along today's streets, from the year the town
reached a place (`growth` in content/stockholm/geography.yaml) until today's building takes their ground. That is an
assumption, and so are the houses' sizes and years. Where and from when houses were of brick and stone is drawn by
hand (`stone`); elsewhere they are of timber, painted red or ochre. Fires end some of them. A house waits until its
ground has risen out of the water or has been filled. The farms and villages are laid out by rule (city/quarters.py).
"""

from __future__ import annotations

import functools

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from scipy.special import ndtr
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import even
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.paris.fabric import _patch
from atlas.derivations.st_petersburg.fabric import blocks, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the town between the bridges, on the near malmar, and further out.
CROWDED, NEAR, FAR = (9.0, 13.0), (14.0, 10.0), (16.0, 8.0)
# Within these distances of Storkyrkan.
TOWN, MALMAR = 450, 2600
CHURCH = [59.3257, 18.0706]
# The share of the street front that was fences, gates and empty lots on the malmar, before 1700 and after it, and in the
# crowded town between the bridges.
OPEN, OPEN_TOWN = (0.4, 0.2), 0.08
# Behind the houses on the street, a yard this deep, then sheds, stables and wings along its edge, and a garden in the rest.
YARD, BACK = 6.0, (10.0, 7.0)
# In the town between the bridges half the yards held wings and sheds; on the malmar most were gardens.
BACK_FILL = ((TOWN, 0.55), (MALMAR, 0.12), (np.inf, 0.1))
# Red and ochre paint on timber spread from the 17th century; before it the logs were bare.
PAINTED = (1620, 1760)
WOOD_LASTS = (45, 110)
# The farms of a village gather in groups about this many metres across.
FARMSTEAD = 70
# The edge of the town that `growth` draws in straight lines wanders by about this many metres, over about a kilometre.
EDGE, EDGE_WAVE = 70.0, 900.0
MEDIEVAL = 1500
# Streets of the malmar were built up more or less fully in patches of about this size.
STREET_PATCH = 260.0
STONE_LASTS = (120, 260)
# Most houses that stood in these years were changed in them: the rebuilding after the fire of 1625 and the great power
# years, and the stone city of the 1870s to 1900s.
TURNS = (1640, 1880)


class Smooth:
    """A smooth random field over the city's plane (kyoto/noise.py), worked out once on a grid of 25 m and then read
    at any point, which is much faster than working it out for each point."""

    STEP = 25.0

    def __init__(self, wavelength: float, seed: int):
        n = int(2 * place.HALF / self.STEP) + 1
        centres = -place.HALF + np.arange(n) * self.STEP
        x, y = np.meshgrid(centres, centres)
        self.values = noise.field(x, y, wavelength, seed)

    def __call__(self, x, y) -> np.ndarray:
        n = self.values.shape[0]
        column = np.clip(np.rint((np.asarray(x) + place.HALF) / self.STEP).astype(int), 0, n - 1)
        row = np.clip(np.rint((np.asarray(y) + place.HALF) / self.STEP).astype(int), 0, n - 1)
        return self.values[row, column]


class Edge:
    """Points moved smoothly by about EDGE metres, so that the hand-drawn outlines of the growing town come out ragged
    where they are also tested at the moved points."""

    def __init__(self, seed: int = 1661):
        self.dx, self.dy = Smooth(EDGE_WAVE, seed), Smooth(EDGE_WAVE, seed + 1)

    def moved(self, x, y) -> tuple[np.ndarray, np.ndarray]:
        return np.asarray(x) + EDGE * self.dx(x, y), np.asarray(y) + EDGE * self.dy(x, y)

    def point(self, at: shapely.Point) -> shapely.Point:
        x, y = self.moved(at.x, at.y)
        return shapely.Point(float(x), float(y))

    def reached(self, growth: Growth, at: shapely.Point) -> int | None:
        """When the town reached the point moved from a place. The medieval town on its islands keeps its own outline."""
        own = growth.year(at)
        return own if own is not None and own <= MEDIEVAL else growth.year(self.point(at))


@functools.cache
def _patches() -> Smooth:
    return Smooth(STREET_PATCH, 1642)


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1252) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from the 13th century on, until something later needs their ground, and the gardens
    inside the blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s.get("share", 1.0), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    church = place.spot(CHURCH)
    edge = Edge()
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int) -> int:
        start = max(edge.reached(growth, at) or last, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick or stone, and the share of them before the rules required it."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1880, 0.0))

    for block in blocks(features, geography, closed):
        middle = block.representative_point()
        first = edge.reached(growth, middle) or last
        away = float(np.hypot(middle.x - church[0], middle.y - church[1]))
        size = CROWDED if away < TOWN else NEAR if away < MALMAR else FAR
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first), fires, stony(at), away, rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if parks.contains(at):
                    continue
                if rng.random() < fill:
                    out += _lot(shape, at, begins(at, first) + int(rng.integers(5, 40)), fires, stony(at), away, rng, back=True)
                    sheds.append(shape)
                elif away < MALMAR:
                    # An empty piece of the yard has a fruit tree or a lime, as long as no later house takes it.
                    yards.append((shape, begins(at, first)))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                yards.append((garden, begins(garden.representative_point(), first)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, stone: tuple[int, float], away: float,
         rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is lower."""
    out = []
    throw, early = rng.random(), rng.random()
    if away >= TOWN:
        # Some streets of the malmar were built up all along, others had more fences and empty lots than houses.
        throw = 0.35 * throw + 0.65 * float(ndtr(_patches()(at.x, at.y)))
    required, share = stone
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            stony = first >= required or (early < share and first >= required - 200)
            lasts = STONE_LASTS if stony else WOOD_LASTS
            until = last if last - first < lasts[1] or first > 1880 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < (0.6 if not stony else 0.3):
                    until = turn + int(rng.integers(-5, 30))
            if throw > (OPEN_TOWN if away < TOWN else OPEN[first > 1700]):
                house = _house(shape, first, min(until, last), away, stony, rng, back)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, stone: bool, rng: np.random.Generator, back: bool = False) -> Building:
    seed = int(rng.integers(1, 32000))
    if not stone and away >= TOWN and not back:
        # On the malmar a timber house takes the street front of its lot, a metre or two from its neighbours.
        height = rng.uniform(4.5, 8) if away < MALMAR else rng.uniform(3.6, 6)
        painted = rng.random() < np.interp(start, PAINTED, (0.0, 1.0))
        front = shape.buffer(-rng.uniform(0.6, 1.2), join_style="mitre")
        front = shapely.geometry.polygon.orient(front) if front.geom_type == "Polygon" and front.area > 30 else part(shape, rng)
        return roofed(Building(front, "falu" if painted else "log", height, start, end, seed=seed), 0.9)
    if not stone:
        # Timber houses of one storey, or two in the town, of bare logs and later painted red or ochre, under steep roofs.
        height = rng.uniform(4.5, 8) if away < MALMAR else rng.uniform(3.6, 6)
        painted = rng.random() < np.interp(start, PAINTED, (0.0, 1.0))
        return roofed(Building(part(shape, rng), "falu" if painted else "log", height, start, end, seed=seed), 0.9)
    if start < 1640:
        # Narrow houses of brick of three or four storeys, with their gables or eaves to the lane.
        return roofed(Building(shape, "medieval", rng.uniform(10, 15), start, end, seed=seed), 1.0)
    if start < 1860:
        # Plastered houses of brick in ochre, yellow and pink.
        height = rng.uniform(11, 17) if away < TOWN else rng.uniform(8, 13)
        return roofed(Building(shape, "biedermeier", height, start, end, seed=seed), 0.55)
    # The stone city of the 1870s to 1900s: blocks of flats of five or six storeys.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(17, 23), start, end, seed=seed), 0.3)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 500, farm=None) -> list[Building]:
    """The farms and villages, the inns and the suburbs that the city swallowed, each a patch with the share of its lots built on in each year.
    `farm` makes the house on a lot, Stockholm's `_farm` unless a town gives its own."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * share, rng) for share in (0.55, 1.05))
        for share, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, entry.get("lot", 900)))
    return on_land(laid_out(found, closed, [], farm or _farm, turns=(1640, 1860), rng=rng, lot=900, lasts=WOOD_LASTS, ranks=_farmsteads), dry)


def _farmsteads(_: Quarter, lots: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
    """Ranks that fill a village in groups of a few lots, the houses of one farm around its yard, with fields between the farms."""
    x, y = shapely.get_coordinates(shapely.centroid(lots)).T
    return even(0.85 * noise.share(x, y, FARMSTEAD, 5011) + 0.15 * rng.random(len(x)))


def _farm(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Long houses under thatch or turf before the town, then of bare logs, and red from the 18th century.
    kind = "hut" if start <= 1300 else "log" if start < 1700 else "falu"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.4, 5.5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)
