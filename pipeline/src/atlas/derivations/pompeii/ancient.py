"""The ancient town of Pompeii, house by house until 79, and its walls as they stand since they were dug out.

OpenStreetMap maps the ruins closely: the streets, the outlines of some three hundred houses and shops, and the walls of
their rooms. The streets and outlines give the town of 79. Where no house is mapped, lots are cut from the blocks by
rule, and in the third that is not dug out the streets are estimates too (`undug_streets` in geography.yaml). How much of
the town was built on in a year is a guess for three parts of it (`built`). The walls of the rooms give the ruins, each
from the year when its part of the town was dug out (`digs`), at a height drawn by chance.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import courtyard, halves, lots
from atlas.derivations.city.quarters import Quarter

END = 79
# The new town was laid out about 310 BCE, and lava paved the streets of the Roman colony.
LAID_OUT, PAVED = -309, -79
# Streets wider than the lanes, in metres between the houses.
WIDTHS = {"Via dell'Abbondanza": 8, "Via di Mercurio": 9, "Via Stabiana": 7.5, "Via Vesuvio": 7, "Via Nola": 7, "Via del Foro": 7, "Via della Fortuna": 6.5,
          "Via delle Terme": 6.5, "Via Marina": 6.5, "Via Consolare": 5.5, "Via di Nocera": 5.5, "Via Nocera": 5.5, "Via di Castricio": 5, "Via degli Augustali": 5,
          "Via dei Teatri": 5, "Via delle Scuole": 5, "Via del Tempio d'Iside": 4.5, "Via delle Tombe": 7}
LANE = 3.5
# Paths of today's visitors that no ancient street lies under.
PATHS = ("Percorso", "Passeggiata", "Viale", "Piazza", "Via Villa", "Via Provinciale", "Via Plinio", "Via Masseria", "Via Andolfi", "Traversa", "Arena")
# Room walls: how thick, and into squares of how many metres they are gathered.
THICK, CELL = 0.55, 45
# The kinds of place in the map that hold many houses.
WHOLE = ("regiones", "city", "sanctuary", "theatre", "roman_amphitheatre", "baths")
LOT = 230
# Metres of wall for each square metre of a lot, below which the map does not show its rooms.
MAPPED = 0.12
# Square metres of a room, or of a few small ones, where they are drawn by rule.
ROOMS = 62


def wall(geography: dict) -> shapely.Polygon:
    return shapely.Polygon(place.area(geography["wall"]))


def digs(geography: dict) -> list[tuple[BaseGeometry, int, int]]:
    """The parts that were dug out with the years, without what an earlier one of the list holds."""
    out, before = [], shapely.Polygon()
    for entry in geography["digs"]:
        shape = place.area(entry["area"])
        out.append((shape.difference(before), int(entry["from"]), int(entry["to"])))
        before = before.union(shape)
    return out


def streets(features, geography: dict) -> tuple[list[dict], BaseGeometry]:
    """The streets of the town for the index, and their ground. They show until 79, and again from when they were dug out."""
    town = wall(geography)
    old = place.area(geography["old_town"])
    courses: list[tuple[BaseGeometry, float, bool]] = []
    named: dict[str, list] = {}
    for f in features:
        name = f.tags.get("name", "")
        if f.tags.get("highway") and f.shape.geom_type == "LineString" and name.startswith(("Via ", "Vicolo", "projected")) and not name.startswith(PATHS):
            shape = place.plane(f.shape)
            reach = town.buffer(330) if name == "Via delle Tombe" else town.buffer(2)
            if shape.intersects(reach):
                named.setdefault(name, []).append(shape.intersection(reach))
    for name, shapes in sorted(named.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(shapes))):
            if piece.geom_type == "LineString" and piece.length > 12:
                courses.append((piece.simplify(0.5), WIDTHS.get(name, LANE), True))
    known = shapely.union_all([c.buffer(9) for c, _, _ in courses])
    for entry in geography["undug_streets"]:
        for piece in shapely.get_parts(place.line(entry["points"]).intersection(town.buffer(-5)).difference(known)):
            if piece.geom_type == "LineString" and piece.length > 20:
                courses.append((piece, entry["width"], False))
    parts = digs(geography)
    ways = []
    for course, width, mapped in courses:
        first = place.year("580 BCE") if old.contains(course.interpolate(0.5, normalized=True)) else LAID_OUT
        rows = [(first, PAVED, "earth", course), (PAVED, END, "basalt", course)]
        if mapped:
            rows += [(int(end), place.NOW, "basalt", course.intersection(shape)) for shape, _, end in parts if course.intersects(shape)]
        for start, end, surface, line in rows:
            for piece in shapely.get_parts(line):
                if piece.geom_type == "LineString" and piece.length > 5:
                    ways.append({"from": start, "to": end, "width": width - 0.8, "surface": surface, "points": np.round(np.array(piece.segmentize(12).coords), 1).tolist()})
    return ways, shapely.union_all([c.buffer(w / 2, cap_style="square") for c, w, _ in courses])


def _mapped(features, town: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The outlines of houses and shops in the map, none over another."""
    found = {}
    for f in features:
        if f.tags.get("historic") != "archaeological_site" or f.tags.get("archaeological_site") in WHOLE or not f.shape.geom_type.endswith("Polygon"):
            continue
        name = f.tags.get("name", "")
        if name.startswith(("Insula", "Regio", "Scavi")) or not f.shape.is_valid:
            continue
        for part, shape in enumerate(place.polygons(place.plane(f.shape))):
            if 25 < shape.area < 3200 and town.contains(shape.centroid):
                found[f"{f.id}.{part}"] = shape
    out, held = [], closed
    # The smallest first, so that a shop keeps its room in the house around it.
    for _, shape in sorted(found.items(), key=lambda item: (item[1].area, item[0])):
        for piece in place.polygons(shape.difference(held)):
            if piece.area > 25 and piece.area > shape.area * 0.4:
                out.append(piece)
        held = held.union(shape)
    return out


def houses(features, geography: dict, ground: BaseGeometry, taken: list[tuple[BaseGeometry, int, int]], seed: int = 79) -> tuple[list[Building], list[shapely.Polygon]]:
    """Every house of the town until 79, and the lots of that year."""
    rng = np.random.default_rng(seed)
    town = wall(geography).buffer(-8)
    ancient = [(shape, start, end) for shape, start, end in taken if start < END and shape.intersects(town)]
    # What was there from the start of the new town or took little land keeps its ground for good. Older houses stand under the rest.
    late = [(shape, start) for shape, start, end in ancient if start > LAID_OUT + 60 and shape.area > 150 and end >= END]
    kept = shapely.union_all([shape for shape, _, _ in ancient])
    closed = shapely.union_all([ground, kept, shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if g["to"] == END]),
                                *(place.area(s["area"]) for s in geography["squares"])])
    outlines = _mapped(features, town, closed)
    rest = town.difference(shapely.union_all([closed, *(o.buffer(0.3) for o in outlines)]))
    plots = [(o, END) for o in outlines]
    plots += [(shape, END) for shape in lots(rest, block=1e9, lot=LOT, gap=0.0, rng=rng)]
    for shape, start in late:
        under = shape.intersection(town).difference(ground)
        plots += [(piece, start) for piece in lots(under, block=1500, lot=LOT, gap=3.0, rng=rng)]
    old, west = prep(place.area(geography["old_town"])), prep(place.area(geography["west"]))
    parts = {name: Quarter(name, town, np.array([place.year(y) for y, _ in levels]), np.array([s for _, s in levels], float), LOT, 6) for name, levels in geography["built"].items()}
    out: list[Building] = []
    for shape, last in plots:
        middle = shape.representative_point()
        quarter = parts["old_town" if old.contains(middle) else "west" if west.contains(middle) else "east"]
        for start, end in quarter.spans(rng.random(), rng):
            end = min(end, last)
            while end - start >= 6:
                until = end if end - start < 190 else start + int(rng.integers(90, 190))
                out += _house(shape, start, until, rng)
                start = until
    return out, [shape for shape, last in plots if last == END]


def _house(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Iterator[Building]:
    """One house on a lot. Those of the Samnites and Romans lie round a court, and shops and flats are small and higher."""
    plain = clean(shapely.Polygon(shape.exterior), 0.9)
    if plain is None or plain.area < 18:
        return
    large = plain.area > 190
    if start < -330:
        kind, height = "house", rng.uniform(2.8, 4)
    elif large:
        kind, height = "domus", rng.uniform(5, 7)
    else:
        kind, height = ("insula", rng.uniform(6.2, 7.6)) if rng.random() < 0.4 and start > -120 else ("house", rng.uniform(3.6, 5.2))
    if large and len(plain.exterior.coords) == 5:
        side = 2 * plain.area / plain.length
        plain = courtyard(plain, float(np.clip(side * 0.36, 3.5, 7)))
    building = Building(plain, kind, height, start, end, seed=int(rng.integers(1, 32000)))
    yield roofed(building, 0.32)


def huts(geography: dict, seed: int = 740) -> list[Building]:
    """The five villages of the 8th and 7th century BCE, as rings of huts at places chosen as examples, and the huts of those who came back after 79."""
    rng = np.random.default_rng(seed)
    out = []

    def hut(x: float, y: float, start: int, end: int, kind: str) -> None:
        shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(4, 6), rng.uniform(6, 9), rng.uniform(0, 180)))
        out.append(roofed(Building(shape, kind, rng.uniform(2.3, 3.2), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.8))

    for village in geography["huts"]:
        x, y = place.spot(village["at"])
        for i in range(11):
            angle, away = i * 2.4 + rng.uniform(-0.3, 0.3), village["radius"] * np.sqrt((i + 0.6) / 11)
            hut(x + away * np.cos(angle), y + away * np.sin(angle), int(rng.integers(-800, -745)), int(rng.integers(-640, -590)), "hut")
    back = place.area(geography["return"])
    x0, y0, x1, y1 = back.bounds
    for x, y in rng.uniform((x0, y0), (x1, y1), (70, 2)):
        if back.contains(shapely.Point(x, y)):
            hut(x, y, int(rng.integers(84, 200)), int(rng.integers(400, 472)), "hut")
    return out


def ruins(features, geography: dict, plots: list[shapely.Polygon], free: BaseGeometry, seed: int = 1748) -> list[Building]:
    """The room walls since they were dug out, without a roof. `free` is the ground of landmarks that draw their own ruin.

    Where a dug-out part has hardly any walls in the map, the lots of 79 get their outer walls and rooms by rule.
    """
    rng = np.random.default_rng(seed)
    town = wall(geography)
    around = town.buffer(700)
    lines = []
    for f in features:
        if f.tags.get("barrier") == "wall" and f.shape.geom_type == "LineString" and f.id not in ("w395792282",):
            shape = place.plane(f.shape)
            if around.contains(shape) and (town.buffer(3).contains(shape) or shape.length < 60):
                lines.append(shape.simplify(0.15))
    tree = shapely.STRtree(lines)
    dug = shapely.union_all([area for area, _, _ in digs(geography)])
    shapely.prepare(dug)
    for plot in plots:
        if dug.contains(plot.centroid) and sum(lines[i].intersection(plot).length for i in tree.query(plot, predicate="intersects")) < MAPPED * plot.area:
            lines += [piece.exterior for piece in halves(plot, ROOMS, 0.0, rng)]
    tree = shapely.STRtree(lines)
    out: list[Building] = []
    for area, start, end in digs(geography):
        near = [lines[i] for i in tree.query(area, predicate="intersects")]
        out += _standing(near, area.difference(free), start, end, (1.6, 3.6), rng)
    return out


def _standing(lines: Iterable[BaseGeometry], area: BaseGeometry, start: int, end: int, height: tuple[float, float], rng: np.random.Generator) -> list[Building]:
    """Walls along lines in an area, gathered into squares that were dug out in one year each."""
    out = []
    whole = shapely.union_all([line.buffer(THICK / 2, cap_style="square", join_style="mitre") for line in lines])
    if whole.is_empty:
        return out
    x0, y0, x1, y1 = area.bounds
    for x in np.arange(x0, x1, CELL):
        for y in np.arange(y0, y1, CELL):
            cell = shapely.box(x, y, x + CELL, y + CELL).intersection(area)
            if cell.is_empty:
                continue
            year = int(rng.integers(start, end + 1))
            for piece in place.polygons(whole.intersection(cell)):
                piece = piece.simplify(0.08)
                if piece.geom_type == "Polygon" and piece.is_valid and piece.area > 0.8:
                    out.append(Building(shapely.geometry.polygon.orient(piece), "roofless", float(rng.uniform(*height)), year, place.NOW, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def herculaneum(features, geography: dict, free: BaseGeometry, seed: int = 1927) -> tuple[list[Building], BaseGeometry]:
    """The dug-out houses of Herculaneum before 79 and as ruins since. The map has their outlines, and the walls inside are by rule.

    Returns the ground of the dig too.
    """
    rng = np.random.default_rng(seed)
    site = shapely.union_all([place.plane(f.shape) for f in features if f.id == "w351900172" and f.shape.geom_type.endswith("Polygon")])
    out, seen = [], shapely.Polygon()
    rows = sorted({f.id: f for f in features if f.tags.get("building") in ("house", "yes", "ruins", "residential", "retail") and f.shape.geom_type.endswith("Polygon")
                   and (f.tags.get("historic") or f.tags["building"] == "house")}.values(), key=lambda f: f.id)
    for f in rows:
        for shape in place.polygons(place.plane(f.shape)):
            if not site.contains(shape.centroid) or shape.area < 20 or seen.intersection(shape).area > shape.area * 0.3:
                continue
            seen = seen.union(shape)
            if free.intersection(shape).area > shape.area * 0.3:
                continue
            start = int(rng.integers(-60, 45))
            out += _house(shape, start, END, rng)
            rooms = [piece.exterior for piece in halves(shapely.Polygon(shape.exterior), ROOMS, 0.0, rng)]
            out += _standing(rooms, shape.buffer(0.3), 1927, 1942, (3.2, 6.2), rng)
    return out, site
