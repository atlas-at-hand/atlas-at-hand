"""The houses of Paris before today's: on every plot of the survey of 1810 to 1836, from the year the mapped city reached it.

The plots of the old city hardly changed between the 13th century and Haussmann, so the houses before the survey stand
on its plots too. That is an assumption, and so are their years. In the early centuries a house took the front of its
plot, and wings around the yard came later. Before about 1200 there is no map, and city/quarters.py lays out lots.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, mansard, roofed
from atlas.derivations.city.landmarks import over_water
from atlas.derivations.city.lots import Growth, courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters, streets
from atlas.derivations.paris.survey import BUILT, Survey

# Roman houses gave way to those of the early Middle Ages, and these to the houses on the plots of the survey.
TURNS = (290, 560)
# How deep a house stood behind the street, and how deep in the suburbs of 1820.
FRONT = 13.0
# The frontage of a house on a plot that is wider, as square metres of its front.
WIDE = 230
# Wings around the yards came in these years.
WINGS = (1560, 1760)
# A timber house did not last as long as one of stone.
LASTS = (110, 280)
# How far the houses of a village along one street reach from its middle, in metres.
ROW = 28.0
# The survey came after the Revolution, which had sold many of the gardens and convents by then.
SURVEYED = 1820


def early(geography: dict, closed: BaseGeometry, seed: int = 52) -> list[Building]:
    """Lutetia and the small towns that followed it, up to the 12th century, and the villages around."""
    closed = shapely.union_all([streets(geography, until=1100), closed])
    return laid_out(quarters(geography["early"], lot=300), closed, geography["gardens"], _early, turns=TURNS, rng=np.random.default_rng(seed), lot=300, lasts=(70, 190))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    if start < TURNS[0] - 30:
        kind, height = ("domus", rng.uniform(4.5, 7)) if throw < 0.35 else ("house", rng.uniform(4, 7.5))
        shape = courtyard(shape, 5.5) if throw < 0.55 else shape
    elif start < 1000:
        kind, height = ("house", rng.uniform(3.5, 6)) if throw < 0.35 else ("hut", rng.uniform(2.6, 4))
    else:
        kind, height = "timbered", rng.uniform(4, 8)
    return roofed(Building(_part(shape, rng) if start > 600 else shape, kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.75 if start > 600 else 0.42)


def _part(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with a yard or a garden behind it."""
    pieces = list(halves(shape, shape.area * 0.6, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry, seed: int = 1100) -> list[Building]:
    """The villages around the city until it swallowed them. `centres` are places of today's oldest houses there. A village
    with `along` is two rows of houses beside that street."""
    rng, tree = np.random.default_rng(seed), cKDTree(centres)
    found = []
    for entry in entries:
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        if "along" in entry:
            street = place.line(entry["along"])
            rows = street.buffer(ROW, cap_style="flat").difference(street.buffer(6))
            found.append(Quarter(entry["name"], rows, years, shares, 420))
            continue
        x, y = place.spot(entry["at"])
        near = tree.query_ball_point([x, y], 450)
        if len(near) > 5:
            # Where the old houses stand closest together.
            spots = centres[near]
            crowd = [len(tree.query_ball_point(s, 120)) for s in spots]
            x, y = spots[int(np.argmax(crowd))]
        r = entry["radius"]
        # A dense middle along the street, and a looser edge.
        middle, whole = (_patch(x, y, r * part, rng) for part in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.5, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 420))
    return laid_out(found, closed, [], _village, turns=(), rng=rng, lot=420, lasts=(100, 240))


def _patch(x: float, y: float, r: float, rng: np.random.Generator) -> shapely.Polygon:
    """The ground of a village: longer along its street than across it, with an uneven edge."""
    angles = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    reach = r * (1 + sum(rng.uniform(-0.16, 0.16) * np.cos(k * angles + rng.uniform(0, 6)) for k in (2, 3, 4, 5, 7)))
    turn, long = rng.uniform(0, np.pi), rng.uniform(1.15, 1.6)
    ring = np.column_stack([reach * np.cos(angles) * long, reach * np.sin(angles) / long])
    cos, sin = np.cos(turn), np.sin(turn)
    return shapely.make_valid(shapely.Polygon(ring @ np.array([[cos, sin], [-sin, cos]]) + (x, y)))


def _village(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    kind = "hut" if start < 1200 else "timbered" if start < 1550 else "plastered"
    height = rng.uniform(2.8, 4) if kind == "hut" else rng.uniform(3.5, 7.5)
    return roofed(Building(_part(shape, rng), kind, height, start, end, seed=int(rng.integers(1, 32000))), 0.8)


class Plots:
    """The survey's plots, each with the ground its house took at first and the ground it took in the end."""

    def __init__(self, survey: Survey):
        blocks = [p for f in survey.read("Vasserot_2_Ilots_calibres") for p in place.polygons(f.shape)]
        edges = [b.exterior.buffer(FRONT, 2) for b in blocks]
        shapely.prepare(edges)
        self.blocks = shapely.STRtree(blocks)
        pieces = [p for f in survey.read("Vasserot_1_Bati") if f.tags["BATI"] == BUILT for p in place.polygons(f.shape)]
        tree = shapely.STRtree([p.representative_point() for p in pieces])
        self.rows: list[tuple[shapely.Polygon, BaseGeometry, BaseGeometry | None]] = []
        surveyed = prep(shapely.union_all([p.buffer(2) for p in pieces]).buffer(40))
        for feature in survey.read("Vasserot_1_Parcelles"):
            for plot in place.polygons(feature.shape):
                if plot.area < 18:
                    continue
                at = plot.representative_point()
                block = self.blocks.query(at, predicate="within")
                front = plot.intersection(edges[block[0]]) if len(block) else plot
                inside = [pieces[i] for i in tree.query(plot.buffer(0.3), predicate="contains")]
                full = shapely.union_all(inside) if inside else None
                # Nothing was built on a plot that the survey drew empty.
                if full is None and surveyed.contains(at):
                    continue
                if full is not None:
                    first = full.intersection(front)
                    front = first if first.area > 15 else full
                self.rows.append((plot, front, full))


def on_plots(plots: Plots, survey: Survey, geography: dict, closed: BaseGeometry, seed: int = 1300) -> list[Building]:
    """The houses of the mapped city until something later needs their ground (see `until`)."""
    rng = np.random.default_rng(seed)
    before = Growth(geography["growth"], rng, before=60)
    grown = [(year, prep(shape)) for year, shape in survey.grown]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    empty = [(place.year(e["until"]), place.year(e["filled"]), prep(place.area(e["area"]))) for e in geography["empty"]]
    shut = prep(closed)
    out: list[Building] = []
    for plot, front, full in plots.rows:
        at = plot.representative_point()
        if shut.contains(at):
            continue
        reached = before.year(at)
        if reached is None:
            last = place.year(geography["growth"][-1]["year"])
            for year, shape in grown:
                if shape.contains(at):
                    reached = int(rng.integers(last, year))
                    break
                last = year
            else:
                reached = int(rng.integers(last, SURVEYED))
        for opened, gone, garden in gardens:
            if opened < reached + 60 and gone > reached and garden.contains(at):
                reached = gone + int(rng.integers(0, 30))
        for until_, filled, ground in empty:
            if reached < until_ and ground.contains(at):
                reached = int(rng.integers(until_, filled))
        wings = max(int(rng.integers(*WINGS)), reached)
        fronts = _houses(front, rng)
        wholes = _houses(full, rng, whole=True) if full is not None else fronts
        # A large plot had more garden than house along its street, until the town closed the gaps.
        loose = plot.area > 1800
        for pieces, start, end in ((fronts, reached, wings), (wholes, wings, place.NOW)):
            for piece in pieces:
                first = start
                if loose and full is None:
                    if rng.random() > 0.7:
                        continue
                    first = start + int(rng.integers(0, 60))
                while end - first >= 12:
                    last = end if end - first < LASTS[1] or first > 1640 else first + int(rng.integers(*LASTS))
                    out.append(_house(piece, first, min(last, end), rng))
                    first = last
    return out


def _houses(shape: BaseGeometry, rng: np.random.Generator, whole: bool = False) -> list[shapely.Polygon]:
    out = []
    for part in place.polygons(shape):
        # A wide front is more than one house, and a drawn building stays as it was drawn.
        pieces = halves(part, WIDE, 0.0, rng) if part.area > WIDE * 1.4 and not whole else [part]
        for piece in pieces:
            outline = clean(piece, 0.5) if piece.geom_type == "Polygon" else None
            if outline is not None and outline.area > 14:
                out.append(outline)
    return out


def _house(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    small = shape.area < 40
    if start < 1540:
        return roofed(Building(shape, "timbered", rng.uniform(4.5, 8) if start < 1250 or small else rng.uniform(7, 12.5), start, end, seed=seed), 1.0)
    height = rng.uniform(5, 9) if small else rng.uniform(8.5, 15) if start < 1700 else rng.uniform(10.5, 17)
    building = Building(shape, "plastered", height, start, end, seed=seed)
    return roofed(building, 0.9) if not shape.interiors and rng.random() < 0.6 else mansard(building, 2.2, 3.4)


def until(old: list[Building], new: list[Building], opened: list[tuple[int, BaseGeometry]], seed: int = 1853, young: tuple[int, int] = (1846, 1976)) -> list[Building]:
    """End each old house when a later one takes a good part of its ground, or else when its ground became a street.

    `opened` are streets with the year they were cut. Where none is known, the house ends with the first new ones
    beside it that are of the years `young`, as those went up along a new street.
    """
    rng = np.random.default_rng(seed)
    shapes, starts = np.array([b.shape for b in new]), np.array([b.start for b in new])
    tree = shapely.STRtree(shapes)
    mine = np.array([b.shape for b in old])
    a, b = tree.query(mine, predicate="intersects")
    share = shapely.area(shapely.intersection(mine[a], shapes[b])) / shapely.area(mine[a])
    ends = np.full(len(old), place.NOW)
    strong = share > 0.22
    np.minimum.at(ends, a[strong], starts[b[strong]])
    cut = shapely.STRtree([shape for _, shape in opened])
    for i, j in cut.query(shapely.centroid(mine), predicate="within").T.tolist():
        ends[i] = min(ends[i], opened[j][0] - int(rng.integers(0, 3)))
    beside_ = (starts > young[0]) & (starts < young[1])
    near = cKDTree(shapely.get_coordinates(shapely.centroid(shapes[beside_])))
    left = np.flatnonzero(ends == place.NOW)
    _, beside = near.query(shapely.get_coordinates(shapely.centroid(mine[left])), k=4)
    ends[left] = np.sort(starts[beside_][beside], axis=1)[:, 1]
    out = []
    for building, end in zip(old, ends.tolist(), strict=True):
        building.end = min(building.end, end)
        if building.end - building.start >= 4:
            out.append(building)
    return out


def churches(survey: Survey, seed: int = 1380) -> list[Building]:
    """The churches and chapels of the map of 1380, with the years that the survey's list of churches gives them."""
    rng = np.random.default_rng(seed)
    listed = [f for f in survey.read("Eglises") if f.shape.geom_type == "Point" and max(abs(f.shape.x), abs(f.shape.y)) < place.HALF]
    spots = cKDTree([(f.shape.x, f.shape.y) for f in listed])
    out = []
    for feature in survey.read("1380_usages_sol"):
        if feature.tags["LEGENDE"] not in ("Eglises et chapelles", "Edifices religieux, batiment"):
            continue
        for part in place.polygons(feature.shape):
            outline = clean(part, 0.8)
            if outline is None or outline.area < 50:
                continue
            near = [listed[i].tags for i in spots.query_ball_point(outline.centroid.coords[0], 35)]
            begun = [int(t["DD1"]) for t in near if t.get("DD1")]
            # Most were built again in stone, and larger, in the 12th and 13th centuries.
            start = max(min(begun, default=1250), 1080) + int(rng.integers(0, 60))
            church = feature.tags["LEGENDE"] == "Eglises et chapelles"
            building = Building(outline, "church" if church else "timbered", rng.uniform(11, 16) if church and outline.area > 250 else rng.uniform(7, 10), start, 1791 + int(rng.integers(0, 14)), seed=int(rng.integers(1, 32000)))
            out.append(roofed(building, 1.1))
    return out


def on_bridges(entries: list[dict], channel: BaseGeometry, seed: int = 1421) -> list[Building]:
    """The houses that lined the old bridges, drawn from the water up."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in entries:
        line = over_water(place.spot(entry["at"]), entry["bearing"], entry["length"], channel)
        middle, deep, start, end = line.centroid, entry.get("deep", 6), place.year(entry["from"]), place.year(entry["to"])
        a = np.radians(entry["bearing"])
        for side in (-1, 1):
            for along in np.arange(-entry["length"] / 2 + 3.5, entry["length"] / 2 - 3, 7):
                aside = side * (entry["gap"] + deep) / 2
                x, y = middle.x + np.sin(a) * along + np.cos(a) * aside, middle.y + np.cos(a) * along - np.sin(a) * aside
                shape = shapely.geometry.polygon.orient(place.rectangle(x, y, deep, 6.9, entry["bearing"]))
                kind = "timbered" if start < 1500 else "plastered"
                out.append(roofed(Building(shape, kind, rng.uniform(15, 18) if start > 1500 else rng.uniform(13, 17), start + int(rng.integers(0, 6)), end, seed=int(rng.integers(1, 32000)), paved=False), 0.9))
    return out


def new_streets(entries: list[dict], features: list) -> list[tuple[int, float, BaseGeometry]]:
    """The streets that were cut through old houses: the year, the width, and today's line."""
    names: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            names.setdefault(name, []).append(f.shape)
    out = []
    for entry in entries:
        if entry["street"] not in names:
            raise ValueError(f"OpenStreetMap has no street {entry['street']}")
        lines = [s for s in (place.plane(shape) for shape in names[entry["street"]]) if np.hypot(*s.centroid.coords[0]) < 6000]
        out.append((entry["year"], entry["width"], shapely.line_merge(shapely.union_all(lines))))
    return out
