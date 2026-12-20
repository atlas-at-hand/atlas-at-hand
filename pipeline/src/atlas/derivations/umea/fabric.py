"""The houses of Umeå before today's, and of the farms and villages around it.

The plan of 1888 widened the streets of the burned town and added esplanades, but kept most of its grid, and the
suburbs grew along roads that are today's streets. So the houses before today's stand along today's streets, from the
year the town reached a place (`growth` in content/umea/geography.yaml) until today's building takes their ground.
That is an assumption, and so are the houses' sizes and years. They are of timber: bare logs at first, then painted red
or ochre, and after the fire of 1888 the light colours of the rebuilt town. Fires end some of them. A house waits until
its ground has risen out of the sea.

The farms of the villages stand in groups of a few houses around a yard along today's country roads, which mostly
follow the village roads, more of them near the village's middle and fewer further out, so that a village thins out
along its roads. Which farms stand in a year follows the share of the village built on then (`villages`).
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.affinity
from scipy.special import ndtr
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import Growth
from atlas.derivations.constantinople import modern as constantinople
from atlas.derivations.kyoto import noise
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.st_petersburg.fabric import blocks, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Smooth
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the town of the 1640s, in the rest of the town, and further out. The
# houses are longer along the street than deep, so that the ridges of their gable roofs run along it.
CROWDED, NEAR, FAR = (14.0, 8.0), (15.0, 8.0), (16.0, 7.5)
# Within these distances of the town hall square.
TOWN, OUTER = 450, 1500
MIDDLE = [63.8256, 20.2626]
# The share of the street front that was fences, gates and empty lots outside the old town, before 1888 and after it,
# and in the old town.
OPEN, OPEN_TOWN = (0.45, 0.25), 0.15
# Behind the houses on the street, a yard this deep, then sheds, stables and storehouses along its edge, and a garden in the rest.
YARD, BACK = 7.0, (9.0, 6.0)
BACK_FILL = ((TOWN, 0.5), (OUTER, 0.3), (np.inf, 0.15))
# The share of houses painted, by the year they were built: the town decided in 1780 that its timber houses should be red,
# and in 1828 only about 40 had boarding, most of it painted red (byggnadskulturumea.se, "1800-1888").
PAINTED = ((1775, 1830, 1870), (0.0, 0.6, 0.9))
# Most houses had one storey until about 1830; after it, merchants' houses of two storeys rose along Storgatan and the square.
LOW_UNTIL = 1830
# The timber villas and houses of the national romantic years, from 1900 to 1930, were painted dark brown or falu red.
ROMANTIC = (1900, 1930, 0.4)
WOOD_LASTS = (40, 100)
# After the fire of 1888 the town was rebuilt in timber painted in light colours, with a few houses of brick.
REBUILT = 1888
STONE_SHARE = 0.12
# Most houses that stood in these years were changed in them: the burning by the Russians in 1720, and the rebuilding
# after 1888 outside the burned area too.
TURNS = (1721, 1890)
# The edge of the town that `growth` draws in straight lines wanders by about this many metres, over about this many,
# and less in the old town, whose first outline is only some 150 metres across.
EDGE, EDGE_WAVE, EDGE_TOWN = 120.0, 700.0, 30.0
# Streets were built up more or less fully in patches of about this size.
STREET_PATCH = 180.0
# A street that the town reached was built on over the next decades, some lots at once and others much later, whole
# stretches of street sooner or later than others, so that the town thinned out towards its edge. A lot waited this
# many years on average, and in the old town fewer.
FILL, FILL_TOWN = 30.0, 6.0
# The share of its lot's front that a house takes along the street.
FRONT = (0.62, 0.88)
# The old town filled slowly while it was young: 40 people in 1638, 365 in 1650 and 610 in 1690.
FILL_YOUNG, YOUNG_UNTIL = 25.0, 1700


class Fires(constantinople.Fires):
    """Constantinople's fires, where `burned` is the share of the houses in an area that a fire takes, 0.85 if not given:
    the fire of 1888 left one house standing in its area."""

    def __init__(self, entries: list[dict]):
        super().__init__(entries)
        self.burned = [e.get("burned", 0.85) for e in entries]

    def spans(self, at: shapely.Point, start: int, end: int, rng: np.random.Generator):
        for (year, until, rebuilt, area), burned in zip(self.fires, self.burned, strict=True):
            if start < year < end and area.contains(at) and rng.random() < burned:
                yield start, year
                if rng.random() > rebuilt:
                    return
                start = year + int(rng.integers(1, until - year))
        yield start, end

    def regrown(self, at: shapely.Point, start: int, rng: np.random.Generator) -> int:
        """The year the trees of a yard began: after the last fire that took nearly every house in its area, since the
        trees could not be ended at the fire and burned with the houses."""
        for (year, until, _, area), burned in zip(self.fires, self.burned, strict=True):
            if burned >= 0.9 and start < year < place.NOW and area.contains(at):
                start = until + int(rng.integers(0, 10))
        return start

    def ruins(self, at: shapely.Point, start: int, end: int) -> int | None:
        """The year of the fire of 1888 if it took the house that stood here, whose chimney stood in the ashes for a year
        or two."""
        for (year, *_, area), burned in zip(self.fires, self.burned, strict=True):
            if year == REBUILT and burned >= 0.9 and start < year and end == year and area.contains(at):
                return year
        return None


class Edge:
    """Points moved smoothly by about EDGE metres, so that the hand-drawn outlines of the growing town come out ragged."""

    def __init__(self, seed: int = 1622, size: float = EDGE):
        self.dx, self.dy = Smooth(EDGE_WAVE, seed), Smooth(EDGE_WAVE, seed + 1)
        self.size = size

    def point(self, at: shapely.Point) -> shapely.Point:
        return shapely.Point(at.x + self.size * float(self.dx(at.x, at.y)), at.y + self.size * float(self.dy(at.x, at.y)))

    def reached(self, growth: Growth, at: shapely.Point) -> int | None:
        return growth.year(self.point(at))


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1622) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from 1622 on, until something later needs their ground, and the gardens inside the
    blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=15)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    middle = place.spot(MIDDLE)
    edges = Edge(), Edge(size=EDGE_TOWN)
    patches = Smooth(STREET_PATCH, 1888)
    slow = Smooth(2 * STREET_PATCH, 1700)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point, first: int, wait: float, edge: Edge) -> int:
        start = max(edge.reached(growth, at) or last, first - 15)
        if wait < FILL and start < YOUNG_UNTIL:
            wait = FILL_YOUNG
        start = min(start + int(2 * wait * float(ndtr(slow(at.x, at.y))) * rng.exponential()), place.NOW)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    for block in blocks(features, geography, closed):
        centre = block.representative_point()
        away = float(np.hypot(centre.x - middle[0], centre.y - middle[1]))
        edge = edges[away < TOWN]
        first = edge.reached(growth, centre) or last
        size = CROWDED if away < TOWN else NEAR if away < OUTER else FAR
        wait = FILL_TOWN if away < TOWN else FILL
        for shape in rows(block, *size, rng):
            at = shape.centroid
            if not parks.contains(at):
                out += _lot(shape, at, begins(at, first, wait, edge), fires, away, patches, rng)
        fill = next(share for reach, share in BACK_FILL if away < reach)
        sheds = []
        for yard in place.polygons(block.buffer(-(size[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if parks.contains(at):
                    continue
                if rng.random() < fill:
                    out += _lot(shape, at, begins(at, first, wait, edge) + int(rng.integers(3, 30)), fires, away, patches, rng, back=True)
                    sheds.append(shape)
                else:
                    yards.append((shape, fires.regrown(at, begins(at, first, wait, edge), rng)))
        behind = block.buffer(-(size[1] + 2), join_style="mitre").difference(shapely.union_all(sheds).buffer(2, quad_segs=1))
        for garden in place.polygons(behind):
            if garden.area > 60 and not parks.contains(garden.representative_point()):
                at = garden.representative_point()
                yards.append((garden, fires.regrown(at, begins(at, first, wait, edge), rng)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, at: shapely.Point, start: int, fires: Fires, away: float, patches: Smooth,
         rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot, from when the town reached it until today's buildings replace them. One at
    the `back` of a yard is a lower shed or storehouse."""
    out = []
    # Some streets were built up all along, others had more fences and empty lots than houses.
    throw = 0.35 * rng.random() + 0.65 * float(ndtr(patches(at.x, at.y)))
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            until = last if last - first < WOOD_LASTS[1] or first > 1900 else first + int(rng.integers(*WOOD_LASTS))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < 0.5:
                    until = turn + int(rng.integers(-3, 20))
            open_ = OPEN_TOWN if away < TOWN else OPEN[first >= REBUILT]
            if throw > open_:
                house = _house(shape, first, min(until, last), away, rng, back)
                if back:
                    house.height *= 0.65
                out.append(house)
                if not back and (fire := fires.ruins(at, first, min(until, last))):
                    out.append(_chimney(house, fire, rng))
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, rng: np.random.Generator, back: bool = False) -> Building:
    seed = int(rng.integers(1, 32000))
    if start >= REBUILT and away < OUTER and not back:
        if rng.random() < STONE_SHARE and away < TOWN:
            # The few town houses of brick of the 1890s and 1900s along the main streets, plastered.
            return roofed(Building(shape, "swedish_plastered", rng.uniform(10, 15), start, end, seed=seed), 0.5)
        # Town houses of timber of one or two storeys with attics, panelled and painted yellow, white or pale green,
        # under roofs of sheet iron; from 1900 to 1930 some dark brown or falu red.
        if ROMANTIC[0] <= start < ROMANTIC[1] and rng.random() < ROMANTIC[2]:
            return roofed(Building(shape.buffer(-rng.uniform(0.5, 1.5), join_style="mitre"), "swedish_red", rng.uniform(6.5, 9), start, end, seed=seed), 0.8)
        return roofed(Building(shape.buffer(-rng.uniform(0.5, 1.5), join_style="mitre"), "swedish_plastered", rng.uniform(6.5, 10), start, end, seed=seed), 0.8)
    # Log houses of one storey, and after 1830 two in the town, bare at first and later painted red or ochre, under roofs of
    # boards, turf and later tiles or iron (the Swedish styles of buildings.py).
    height = rng.uniform(4.5, 8) if away < TOWN and start >= LOW_UNTIL else rng.uniform(3.8, 5.5)
    painted = rng.random() < np.interp(start, *PAINTED)
    # The house takes most of its lot's front, with a gate, an alley or a yard of a few metres beside it.
    front = _shortened(shape.buffer(-0.4, join_style="mitre"), rng.uniform(*FRONT)) if not back else part(shape, rng)
    return roofed(Building(front, "swedish_red" if painted else "swedish_log", height, start, end, seed=seed), 0.9)


def _shortened(shape: shapely.Polygon, share: float) -> shapely.Polygon:
    """The same lot shortened to `share` of its length along its longer side, about its middle."""
    box = np.array(shape.minimum_rotated_rectangle.exterior.coords)
    sides = box[1:3] - box[0:2]
    longer = sides[int(np.argmax(np.hypot(*sides.T)))]
    angle = float(np.degrees(np.arctan2(longer[1], longer[0])))
    middle = shape.centroid
    flat = shapely.affinity.rotate(shape, -angle, origin=middle)
    return shapely.affinity.rotate(shapely.affinity.scale(flat, share, 1.0, origin=middle), angle, origin=middle)


def _chimney(house: Building, fire: int, rng: np.random.Generator) -> Building:
    """The brick chimney of a burned house, standing in the ashes for a year or two after the fire."""
    at = house.shape.centroid
    return Building(place.rectangle(at.x, at.y, 1.2, 1.2, 0.0), "ruin", rng.uniform(6, 8), fire, fire + int(rng.integers(1, 3)), seed=int(rng.integers(1, 32000)))


# Ways along which the farms of a village stand: the country roads, which mostly follow the old village roads.
COUNTRY = {"primary", "secondary", "tertiary", "unclassified", "residential", "track"}
# Metres between farms along a road, and how far a farm's yard lies from it.
SPACING, BESIDE = (45.0, 80.0), (20.0, 34.0)
# A village reaches out along its roads this many times its radius.
REACH = 1.9
FARM_LASTS = (50, 120)
# The share of farm buildings painted red by the year they were built; the rest were bare or tarred grey-brown.
FARMS_PAINTED = ((1760, 1850, 1900), (0.0, 0.5, 0.85))


def villages(entries: list[dict], features: list[Feature], closed: BaseGeometry, dry: Dry, seed: int = 1314) -> list[Building]:
    """The farms of the villages, the church village at Backen and the sawmill villages, along today's roads."""
    rng = np.random.default_rng(seed)
    roads = [place.plane(f.shape) for f in features
             if f.shape.geom_type == "LineString" and f.tags.get("highway") in COUNTRY and not f.tags.get("tunnel") and not f.tags.get("bridge")]
    tree = shapely.STRtree(roads)
    wet = prep(closed)
    ragged = Smooth(260.0, 1314)
    out: list[Building] = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        r = float(entry["radius"])
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        disc = shapely.Point(x, y).buffer(r * REACH)
        lines = [roads[i].intersection(disc) for i in tree.query(disc, predicate="intersects")]
        sites = []
        for line in (p for g in lines for p in shapely.get_parts(g) if p.geom_type == "LineString" and p.length > 20):
            t = rng.uniform(0, SPACING[0])
            while t < line.length:
                a, b = line.interpolate(max(t - 3, 0)), line.interpolate(min(t + 3, line.length))
                ahead = np.array([b.x - a.x, b.y - a.y])
                ahead /= max(float(np.hypot(*ahead)), 1e-6)
                side = rng.choice((-1.0, 1.0))
                normal = np.array([-ahead[1], ahead[0]]) * side
                spot = np.array(line.interpolate(t).coords[0]) + normal * rng.uniform(*BESIDE)
                sites.append((spot, ahead))
                t += rng.uniform(*SPACING)
        if not sites:
            continue
        spots = np.array([s for s, _ in sites])
        # A rank between 0 and 1: farms near the middle first, and further out along some roads sooner than others.
        far = np.hypot(spots[:, 0] - x, spots[:, 1] - y) / r
        ranks = np.clip(1 - np.exp(-far**2 * 0.8) + 0.22 * ragged(spots[:, 0], spots[:, 1]) + 0.12 * rng.random(len(spots)), 0, 1)
        kept_spots: list[shapely.Polygon] = []
        for (spot, ahead), rank in zip(sites, ranks.tolist(), strict=True):
            yard = shapely.Point(*spot).buffer(16)
            if wet.intersects(yard) or any(k.intersects(yard) for k in kept_spots[-30:]):
                continue
            spans = _spans(years, shares, rank, rng)
            if not spans:
                continue
            kept_spots.append(yard)
            out += _farm(spot, ahead, spans, entry.get("kind", "farm"), rng)
    return on_land(out, dry)


def _spans(years: np.ndarray, shares: np.ndarray, rank: float, rng: np.random.Generator) -> list[tuple[int, int]]:
    """The years in which more than `rank` of the village was built on."""
    every = np.arange(years[0], years[-1] + 1)
    on = np.interp(every, years, shares) > rank
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    return [(int(every[a]) + int(rng.integers(0, 10)), int(every[min(b, len(every) - 1)]) + int(rng.integers(0, 10)))
            for a, b in zip(edges[::2], edges[1::2], strict=True)]


def _farm(spot: np.ndarray, ahead: np.ndarray, spans: list[tuple[int, int]], kind: str, rng: np.random.Generator) -> list[Building]:
    """A farm: a dwelling along the road, a barn across the yard from it and a few storehouses, rebuilt from time to time.

    A `mill` village has the workers' houses of a sawmill instead: long houses of two storeys in a row."""
    turn = float(np.degrees(np.arctan2(ahead[0], ahead[1])))
    across = np.array([-ahead[1], ahead[0]])
    if kind == "mill":
        pieces = [(spot + ahead * d, rng.uniform(16, 24), rng.uniform(7, 9), turn + 90, rng.uniform(6.5, 8.5)) for d in (-14, 14)]
    else:
        pieces = [(spot + across * rng.uniform(-9, -6), rng.uniform(11, 15), rng.uniform(6.5, 8), turn + 90, rng.uniform(4.5, 7)),
                  (spot + across * rng.uniform(7, 10), rng.uniform(14, 22), rng.uniform(8, 10), turn + 90, rng.uniform(5, 7.5))]
        for _ in range(int(rng.integers(1, 4))):
            pieces.append((spot + ahead * rng.uniform(-14, 14) + across * rng.uniform(-3, 3), rng.uniform(3.5, 6), rng.uniform(3.5, 5),
                           turn + rng.choice((0.0, 90.0)), rng.uniform(3, 4.2)))
    out = []
    for start, end in spans:
        while end - start >= 8:
            until = end if end - start < FARM_LASTS[1] else start + int(rng.integers(*FARM_LASTS))
            for (at, wide, deep, facing, height) in pieces:
                shape = place.rectangle(float(at[0]), float(at[1]), wide, deep, facing)
                look = "swedish_red" if kind == "mill" or rng.random() < np.interp(start, *FARMS_PAINTED) else "swedish_log"
                out.append(roofed(Building(shape, look, height, start + int(rng.integers(0, 6)), min(until, end), seed=int(rng.integers(1, 32000)), paved=False), 0.9))
            start = until
    return out
