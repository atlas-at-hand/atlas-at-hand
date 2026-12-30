"""The houses of Novgorod before today's: the log homesteads of the old town and the houses of the regular plan.

The digs have laid open many homesteads of the 10th to the 15th century: a palisade around a plot that kept its line
for centuries, a gate on a street paved with split logs, a dwelling of logs and several smaller ones, stables, barns
and sheds along the fence. The town between its ramparts is cut into such plots along the streets of the plan of 1756
(`streets`, `sides` and `large` in content/novgorod/geography.yaml). The outlines of `town` say when the homesteads
reached a place, `lived` which share of them was lived on in a year, and `fires` when a great fire took them. Every
single homestead is therefore an estimate, but the size of the plots, the fences and the houses follow the digs.

The regular plan of 1778 gave the town the streets it still has, so the houses from then on stand along today's
streets until today's building takes their ground. The war of 1941 to 1944 ended nearly all of them.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.geometry.polygon import orient
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import HIP, Building, roofed
from atlas.derivations.city.lots import Growth, box_around, lots
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.st_petersburg.fabric import blocks, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import Smooth
from atlas.derivations.umea.fabric import Edge, Fires
from atlas.importers.osm import Feature

# Square metres: a block between lanes, and a homestead in the ends of the first settlers and elsewhere.
BLOCK, LARGE, SMALL = 9_000, 1_350, 620
LANE = 4.0
# The palisade: how high in metres, how thick it is drawn, and how far inside the plot it stands.
FENCE, POST, INSIDE = 2.4, 0.4, 0.3
# The style of the palisade: dark and without windows, as weathered posts are. It was made for tents of black goat hair.
PALISADE = "tent"
# How many places a house tries along the fence.
TRIES = 14
# How long a homestead kept its houses. Dwellings were built anew about every generation, each on the last one's place;
# drawing every one would tell no more.
LASTS = (60, 130)
# The regular plan of 1778 was carried out over about these years.
REPLANNED = (1782, 1822)
# Metres along the street and behind it, for a house of the regular town, and for the sheds behind the yard.
FRONT, BACK, YARD = (22.0, 9.5), (11.0, 6.0), 9.0
# The share of the front that was fences, gates and gardens.
OPEN = 0.6
# The share of houses that were plastered: by the market, the Detinets and the main streets, and elsewhere.
PLASTERED = ((500, 0.38), (900, 0.14), (np.inf, 0.05))
CENTRES = ((-450, 800), (330, 500))
WAR, TODAY = 1940, 2026


def homesteads(geography: dict, closed: BaseGeometry, dry: Dry, seed: int = 859) -> list[Building]:
    """The fenced plots of the town from the 10th century until the regular plan, with their houses."""
    rng = np.random.default_rng(seed)
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 0.8, cap_style="flat") for s in geography["streets"]])
    large = shapely.union_all([place.area(a) for a in geography["large"]])
    ground = shapely.union_all([place.area(a) for a in geography["sides"]]).difference(shapely.union_all([streets, closed]))
    # The larger blocks first, so that no block is cut where the plots of two sizes meet.
    plots = [p for part_, size in ((ground.intersection(large), LARGE), (ground.difference(large), SMALL))
             for p in lots(part_, block=BLOCK, lot=size, gap=LANE, rng=rng)]
    middles = [p.centroid for p in plots]
    xy = np.array([[m.x, m.y] for m in middles])
    growth = Growth(geography["town"], rng, before=20)
    edge = Edge(size=45.0)
    reached = np.array([edge.reached(growth, m) or growth_last(geography) for m in middles])
    # The outer plots emptied first and filled last, some streets sooner than others.
    ranks = _ranks(0.55 * (reached - 930) / 470 + 0.3 * Smooth(260.0, seed)(xy[:, 0], xy[:, 1]) + 0.55 * rng.random(len(plots)))
    years = np.array([y for y, _ in geography["lived"]])
    shares = np.array([s for _, s in geography["lived"]], float)
    fires = Fires(geography["fires"])
    cleared = [(place.year(c["from"]), prep(place.area(c["area"]))) for c in geography["cleared"]]
    out: list[Building] = []
    for plot, middle, first, rank in zip(plots, middles, reached.tolist(), ranks.tolist(), strict=True):
        last = min(int(rng.integers(*REPLANNED)), next((year for year, area in cleared if area.contains(middle)), REPLANNED[1]))
        plans = [_plan(plot, streets, rng) for _ in range(2)]
        for start, end in _lived(years, shares, rank, first, last, rng):
            out += _fence(plot, start, end, rng)
            turn = 0
            for a, b in fires.spans(middle, start, end, rng):
                while b - a >= 5:
                    until = b if b - a < LASTS[1] else a + int(rng.integers(*LASTS))
                    out += _houses(plans[turn % 2], a, until, rng)
                    a, turn = until, turn + 1
    return on_land(out, dry)


def growth_last(geography: dict) -> int:
    return place.year(geography["town"][-1]["year"])


def _ranks(values: np.ndarray) -> np.ndarray:
    """Each value's place among all, from 0 to 1."""
    out = np.empty(len(values))
    out[np.argsort(values)] = (np.arange(len(values)) + 0.5) / len(values)
    return out


def _lived(years: np.ndarray, shares: np.ndarray, rank: float, first: int, last: int, rng: np.random.Generator) -> list[tuple[int, int]]:
    """The years between `first` and `last` in which more than `rank` of the town was lived in, without gaps of a few years."""
    every = np.arange(first, last + 1)
    if len(every) < 8:
        return []
    on = np.interp(every, years, shares) > rank
    edges = np.flatnonzero(np.diff(np.concatenate([[False], on, [False]]).astype(int)))
    spans = [(first + int(a), min(first + int(b), last)) for a, b in zip(edges[::2], edges[1::2], strict=True)]
    return [(a if a == first else a + int(rng.integers(0, 4)), b) for a, b in spans if b - a >= 8]


def _fence(plot: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    outer = plot.buffer(-INSIDE, join_style="mitre")
    inner = outer.buffer(-POST, join_style="mitre")
    if outer.geom_type != "Polygon" or inner.geom_type != "Polygon" or inner.is_empty or outer.interiors:
        return []
    ring = orient(shapely.Polygon(outer.exterior, [inner.exterior]))
    return [Building(ring, PALISADE, FENCE, start, end, seed=int(rng.integers(1, 32000)))]


def _plan(plot: shapely.Polygon, streets: BaseGeometry, rng: np.random.Generator) -> list[tuple[shapely.Polygon, bool]]:
    """Where the houses of a homestead stand: the dwelling near the street, or two in a large plot, and lesser houses along the fence.
    Each is square to the plot, and none touches another."""
    box = box_around(plot)
    along = box[1] - box[0]
    turn = float(np.degrees(np.arctan2(along[0], along[1])))
    inside = plot.buffer(-1.4, join_style="mitre")
    if inside.is_empty:
        return []
    rich = plot.area > 900
    street = shapely.clip_by_rect(streets, *plot.buffer(40).bounds)
    wanted = [(rng.uniform(8, 10), rng.uniform(7.5, 9), True) for _ in range(1 + rich)]
    wanted += [(rng.uniform(4.5, 7), rng.uniform(4, 5.5), False) for _ in range(int(rng.integers(2, 4)) + 2 * rich)]
    out: list[tuple[shapely.Polygon, bool]] = []
    rim = inside.exterior if inside.geom_type == "Polygon" else max(shapely.get_parts(inside), key=lambda p: p.area).exterior
    pull = np.array(plot.centroid.coords[0])
    shapely.prepare(inside)
    for wide, deep, home in wanted:
        # Places along the fence, each pulled in as far as the house is deep.
        at = shapely.get_coordinates(shapely.line_interpolate_point(rim, rng.uniform(0, rim.length, TRIES)))
        far = np.maximum(np.hypot(*(pull - at).T), 0.1)
        middle = at + (pull - at) * np.minimum((max(wide, deep) / 2 + 0.3) / far, 0.8)[:, None]
        turned = np.radians(turn + 90 * (rng.random(TRIES) < 0.5))
        ahead = np.column_stack([np.sin(turned), np.cos(turned)]) * deep / 2
        right = np.column_stack([np.cos(turned), -np.sin(turned)]) * wide / 2
        shapes = shapely.polygons(np.stack([middle - right - ahead, middle + right - ahead, middle + right + ahead, middle - right + ahead], axis=1))
        fits = shapely.contains(inside, shapes)
        for other, _ in out:
            fits &= shapely.distance(other, shapes) >= 1.2
        if fits.any():
            shapes = shapes[fits]
            out.append((shapes[int(np.argmin(shapely.distance(street, shapes)))] if home else shapes[0], home))
    return out


def _houses(plan: list[tuple[shapely.Polygon, bool]], start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """Log houses: dwellings on a cellar of logs with the rooms above, or low ones on the ground, and sheds."""
    out = []
    for shape, home in plan:
        height = rng.uniform(4.6, 6.6) if home else rng.uniform(2.8, 4.0)
        half = min(np.hypot(*np.diff(shapely.get_coordinates(shape)[:3], axis=0).T)) / 2 * 0.98
        out.append(Building(shape, "swedish_log", height, start, end, HIP, min(half * 0.85, 5.0), half, seed=int(rng.integers(1, 32000))))
    return out


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1778) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the regular plan along today's streets, and the gardens inside the blocks with the year they began."""
    rng = np.random.default_rng(seed)
    # The town grew over farmland after the war, straight into the houses that today's map has.
    geography = {**geography, "growth": [g for g in geography["growth"] if place.year(g["year"]) <= WAR]}
    growth = Growth(geography["growth"], rng, before=12)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    parks = prep(green)
    edge = Edge(seed=1778, size=60.0)
    patches = Smooth(170.0, 1778)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def begins(at: shapely.Point) -> int:
        return (edge.reached(growth, at) or last) + int(rng.exponential(22))

    def open_(at: shapely.Point) -> bool:
        return OPEN > 0.6 * rng.random() + 0.4 * float(np.clip(0.5 + patches(at.x, at.y) / 2, 0, 1))

    for block in blocks(features, geography, closed):
        away = min(np.hypot(block.centroid.x - x, block.centroid.y - y) for x, y in CENTRES)
        stone = next(share for reach, share in PLASTERED if away < reach)
        for shape in rows(block, *FRONT, rng):
            at = shape.centroid
            if parks.contains(at) or open_(at):
                continue
            out += _lot(shape, begins(at), fires, stone, rng)
        for yard in place.polygons(block.buffer(-(FRONT[1] + YARD), join_style="mitre")):
            for shape in rows(yard, *BACK, rng):
                at = shape.centroid
                if parks.contains(at):
                    continue
                if rng.random() < 0.2:
                    out += _lot(shape, begins(at) + int(rng.integers(3, 25)), fires, 0.0, rng, back=True)
                else:
                    yards.append((shape, begins(at)))
    return on_land(out, dry), yards


def _lot(shape: shapely.Polygon, start: int, fires: Fires, stone: float, rng: np.random.Generator, back: bool = False) -> list[Building]:
    """One house after another on a lot until today's building takes its ground."""
    out = []
    plastered = rng.random() < stone
    own = shape.buffer(-rng.uniform(0.3, 1.0), join_style="mitre") if not back else part(shape, rng)
    if own.geom_type != "Polygon" or own.area < 18:
        return out
    for first, last in fires.spans(shape.centroid, start, place.NOW, rng):
        while last - first >= 5:
            until = last if min(last, TODAY) - first < LASTS[1] or plastered else first + int(rng.integers(*LASTS))
            seed = int(rng.integers(1, 32000))
            if plastered and first < WAR:
                height = float(rng.choice([4.8, 8.0, 8.4], p=[0.3, 0.45, 0.25]))
                out.append(roofed(Building(orient(own), "pastel", height, first, until, seed=seed), 0.42))
                if WAR < until < 1945:
                    # The walls of the burned houses stood for some years.
                    out.append(Building(orient(own), "ruin", height * rng.uniform(0.5, 0.9), until, 1945 + int(rng.integers(1, 7)), seed=seed))
            else:
                height = rng.uniform(2.8, 3.8) if back else rng.uniform(3.9, 5.2) if rng.random() < 0.75 else rng.uniform(6.2, 7.4)
                out.append(roofed(Building(orient(own), "log", height, first, until, seed=seed), 0.8))
            first = until
    return out
