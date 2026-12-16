"""The houses of the ancient city and of quarters that are gone. Nobody knows each of them, so they are estimates.

Streets and lots are laid out by rule inside the outlines of content/rome/geography.yaml: the ground between the known
streets is cut in halves until a block, and then a lot, has the size that was usual. Each house gets its years from the
outlines, the fire of 64 and the decline after 400. The same seed always gives the same city.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.rome import place
from atlas.derivations.rome.buildings import Building, clean, inset, roofed
from atlas.derivations.rome.place import polygons

# Huts stood until houses with stone footings took their place, and these until the crowded blocks of the late Republic.
HUTS_END, HOUSES_END = (-660, -580), (-230, -110)
FILLING = (-580, -260)
# Roads outside the city were lined with tombs up to this far, in metres from the middle.
TOMBS_WITHIN = 6_500
LAST_ANCIENT = 1_000


def outlines(entries: list[dict]) -> list[tuple[int, BaseGeometry]]:
    """The ground built on by each year, every one holding those before it."""
    out: list[tuple[int, BaseGeometry]] = []
    whole: BaseGeometry = shapely.Polygon()
    for entry in entries:
        shapes = [place.area(points) for points in entry.get("areas", [])]
        shapes += [shapely.Point(place.spot(c["at"])).buffer(c["radius"], 8) for c in entry.get("circles", [])]
        whole = shapely.union_all([whole, *shapes])
        out.append((place.year(entry["year"]), whole))
    return out


class Growth:
    """When the city reached a place: some time between the last outline that leaves it out and the first that holds it."""

    def __init__(self, entries: list[dict], rng: np.random.Generator, before: int = 150):
        self.steps = [(year, prep(shape)) for year, shape in outlines(entries)]
        self.rng, self.before = rng, before

    def year(self, at: shapely.Point) -> int | None:
        last = self.steps[0][0] - self.before
        for year, shape in self.steps:
            if shape.contains(at):
                return int(self.rng.integers(last, year))
            last = year
        return None


def box_around(shape: shapely.Polygon) -> np.ndarray:
    """The four corners of the smallest rectangle around a shape, turned as it fits best.

    Shapely's own (2.2, GEOS 3.14) gives a rectangle without area for a few shapes in a hundred thousand, and a whole
    quarter of the city was lost with one of them.
    """
    ring = np.array(shape.convex_hull.exterior.coords)
    sides = np.diff(ring, axis=0)
    along = sides[np.hypot(*sides.T) > 1e-6]
    along = along / np.hypot(*along.T)[:, None]
    across = np.column_stack([-along[:, 1], along[:, 0]])
    u, v = ring @ along.T, ring @ across.T
    best = int(np.argmin(np.ptp(u, axis=0) * np.ptp(v, axis=0)))
    (u0, u1), (v0, v1) = ((w[:, best].min(), w[:, best].max()) for w in (u, v))
    return np.array([a * along[best] + b * across[best] for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])


def halves(shape: shapely.Polygon, target: float, gap: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    """Cut across the longer side until the pieces are smaller than `target`, leaving `gap` metres between them."""
    waiting = [shape]
    while waiting:
        piece = waiting.pop()
        if piece.area < target * rng.uniform(0.75, 1.35):
            yield piece
            continue
        box = box_around(piece)
        a, b = box[1] - box[0], box[2] - box[1]
        long, wide = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a)
        corner = box[0]
        if np.hypot(*wide) < 1:
            continue
        cut = rng.uniform(0.4, 0.6)
        part = gap / 2 / np.hypot(*long)
        over = wide * 0.05
        kept = 0.0
        for start, end in ((-0.05, cut - part), (cut + part, 1.05)):
            p, q = corner + long * start, corner + long * end
            side = shapely.Polygon([p - over, q - over, q + wide + over, p + wide + over])
            for rest in polygons(piece.intersection(side)):
                kept += rest.area
                if rest.area > 25:
                    waiting.append(rest)
        # The gap takes a strip across the piece, and nothing else may go.
        if kept < piece.area - gap * np.hypot(*wide) * 1.01 - 1:
            raise ValueError(f"{piece.area - kept:.0f} square metres got lost between the lots")


def lots(area: BaseGeometry, *, block: float, lot: float, gap: float, rng: np.random.Generator) -> Iterator[shapely.Polygon]:
    for piece in polygons(area):
        for square in halves(piece, block, gap, rng):
            for plot in halves(square, lot, 0.0, rng):
                shape = clean(plot, 0.6)
                if shape is not None and shape.area > lot * 0.2 and 4 * np.pi * shape.area / shape.length**2 > 0.3:
                    yield shape


def courtyard(shape: shapely.Polygon, wing: float) -> shapely.Polygon:
    """The same house around a court, if it has four corners and room for one."""
    ring = np.array(shape.exterior.coords)[:-1]
    if len(ring) != 4:
        return shape
    inner = shapely.Polygon(inset(ring, wing))
    if not inner.is_valid or not inner.exterior.is_ccw or inner.area < 30 or not shape.contains(inner):
        return shape
    return shapely.Polygon(shape.exterior, [inner.exterior.coords[::-1]])


def ancient(geography: dict, ground, river: BaseGeometry, seed: int = 64) -> list[Building]:
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng)
    steps = outlines(geography["growth"])
    until = {year: shape for year, shape in steps}
    streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1, cap_style="flat") for s in geography["streets"]])
    banks = river.buffer(14)
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    fire = prep(shapely.union_all([place.area(points) for points in geography["fire"]]))
    core = outlines(geography["later"])[0][1]
    out: list[Building] = []

    def add(shape: shapely.Polygon, kind: str, height: float, start: int, end: int, pitch: float | None, paved: bool = True) -> None:
        at = shape.representative_point()
        for opened, closed, garden in gardens:
            if garden.contains(at):
                if start < opened:
                    end = min(end, opened)
                elif start < closed:
                    start = closed
        if end - start < 5:
            return
        building = Building(shape, kind, height, start, end, seed=int(rng.integers(1, 32000)), paved=paved)
        out.append(roofed(building, pitch) if pitch else building)

    # Huts of wattle and clay, about 5 by 8 metres.
    for circle in next(e for e in geography["growth"] if place.year(e["year"]) == -699)["circles"]:
        x, y = place.spot(circle["at"])
        count = int((circle["radius"] / 14) ** 2 * 1.1)
        spots: list[np.ndarray] = []
        for _ in range(count * 4):
            r, a = circle["radius"] * np.sqrt(rng.random()), rng.random() * 2 * np.pi
            at = np.array([x + r * np.cos(a), y + r * np.sin(a)])
            if len(spots) >= count or any(np.hypot(*(at - other)) < 12 for other in spots):
                continue
            spots.append(at)
            start = growth.year(shapely.Point(at))
            if start is None or banks.contains(shapely.Point(at)):
                continue
            shape = place.rectangle(*at, rng.uniform(4, 5.5), rng.uniform(6, 9), rng.uniform(0, 180))
            add(shapely.geometry.polygon.orient(shape), "hut", 2.0, start, int(rng.integers(*HUTS_END)), 1.1)

    # Houses around a court, and simpler ones.
    early = until[-199].difference(streets).difference(banks)
    for shape in lots(early, block=3600, lot=330, gap=5, rng=rng):
        start = growth.year(shape.representative_point())
        # The first city was loosely built, with gardens and yards between its houses, and filled up over the centuries.
        if start is None or rng.random() < 0.22:
            continue
        start = max(start, int(rng.integers(*(HUTS_END if rng.random() < 0.45 else FILLING))))
        house = courtyard(shape, 5.0) if rng.random() < 0.55 else shape
        add(house, "house", rng.uniform(4, 7), start, int(rng.integers(*HOUSES_END)), 0.4)

    # The city of the late Republic and the Empire: blocks of flats, and the houses of the rich.
    whole = until[200].difference(streets).difference(banks)
    for shape in lots(whole, block=4600, lot=430, gap=6.5, rng=rng):
        at = shape.representative_point()
        start = growth.year(at)
        if start is None or rng.random() < 0.1:
            continue
        start = max(start, int(rng.integers(*HOUSES_END)))
        height_above = float(ground.at(at.x, at.y)[0])
        rich = rng.random() < (0.32 if height_above > 38 else 0.10)
        end = last_year(core.distance(at), rng)
        burnt = start < 64 and fire.contains(at)
        rebuilt = int(rng.integers(66, 90)) if burnt else int(rng.integers(80, 230)) if rng.random() < 0.45 else None
        if rebuilt is not None and rebuilt <= start:
            rebuilt = None
        first_end = 64 if burnt else (rebuilt or end)
        if rich:
            add(courtyard(shape, 6.5), "domus", rng.uniform(6, 9), start, first_end, 0.36)
            if rebuilt:
                add(courtyard(shape, 6.5), "domus", rng.uniform(7, 10), rebuilt, end, 0.36)
            continue
        add(shape, "insula", rng.uniform(10, 18), start, first_end, 0.36 if rng.random() < 0.8 else None)
        if rebuilt:
            add(courtyard(shape, 7.5) if rng.random() < 0.35 else shape, "brick", rng.uniform(13, 20), rebuilt, end, 0.34 if rng.random() < 0.6 else None)
        if rng.random() < 0.012:
            add(shape, "ruin", rng.uniform(2.5, 8), end, int(rng.integers(900, 1800)), None)

    # Tombs along the roads, outside the old city.
    inside = prep(until[-199].buffer(60))
    for street in geography["streets"]:
        road = place.line(street["points"])
        if street["name"] not in ("Via Appia", "Via Latina", "Via Flaminia", "Via Labicana", "Via Tiburtina", "Via Salaria", "Via Ostiensis", "Alta Semita"):
            continue
        for at in np.arange(0, road.length, 17.0):
            p, q = road.interpolate(at), road.interpolate(at + 1)
            if inside.contains(p) or p.distance(shapely.Point(0, 0)) > TOMBS_WITHIN or rng.random() < 0.45:
                continue
            side = rng.choice([-1, 1]) * rng.uniform(9, 14)
            dx, dy = q.x - p.x, q.y - p.y
            width = rng.uniform(4, 9)
            shape = place.rectangle(p.x - dy * side, p.y + dx * side, width, width * rng.uniform(0.8, 1.3), np.degrees(np.arctan2(dx, dy)))
            start = int(rng.integers(-120, 180))
            end = int(rng.integers(500, 1500))
            add(shapely.geometry.polygon.orient(shape), "domus", rng.uniform(4, 10), start, end, 0.5 if rng.random() < 0.5 else None, paved=False)
    return out


def last_year(from_core: float, rng: np.random.Generator) -> int:
    """When a house of the late city was left: early far out, and late by the river, where people stayed."""
    if from_core < 1:
        return int(rng.choice([rng.integers(410, 560), rng.integers(560, 750), rng.integers(750, LAST_ANCIENT)], p=[0.45, 0.3, 0.25]))
    return int(rng.choice([rng.integers(380, 460), rng.integers(455, 553), rng.integers(553, 700)], p=[0.35, 0.5, 0.15]))


def farms(ground, river: BaseGeometry, near: BaseGeometry, seed: int = 12) -> list[Building]:
    """Country houses of the ancient age, and farmhouses since the Middle Ages, scattered over the land around the city."""
    rng = np.random.default_rng(seed)
    out = []
    city, water = prep(near.buffer(250)), prep(river.buffer(120))
    for years, count, kind, size in (((-250, 150, 380, 620), 260, "farm", (16, 34)), ((1250, 1700, 1870, 1960), 150, "farm", (10, 22))):
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (count, 2)):
            at = shapely.Point(x, y)
            if city.contains(at) or water.contains(at):
                continue
            turn = rng.uniform(0, 90)
            start, end = int(rng.integers(years[0], years[1])), int(rng.integers(years[2], years[3]))
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(*size), rng.uniform(*size), turn))
            out.append(roofed(Building(courtyard(shape, 6), kind, rng.uniform(4, 7), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.36))
    return out


def lost_quarters(geography: dict, river: BaseGeometry, seed: int = 1870) -> list[Building]:
    """Quarters taken down since 1870, with small lots and narrow streets."""
    rng = np.random.default_rng(seed)
    out = []
    for quarter in geography["lost"]:
        start, end = place.year(quarter["from"]), place.year(quarter["to"])
        land = place.area(quarter["area"]).difference(river.buffer(5))
        for shape in lots(land, block=1700, lot=190, gap=5, rng=rng):
            building = Building(shape, "palazzo", rng.uniform(11, 18), start + int(rng.integers(-40, 40)), end - int(rng.integers(0, 4)), seed=int(rng.integers(1, 32000)))
            out.append(roofed(building, 0.36))
    return out
