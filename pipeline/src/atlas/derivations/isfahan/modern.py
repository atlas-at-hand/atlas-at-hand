"""Today's buildings of Isfahan, with the years they were built.

OpenStreetMap has the outlines of about 25,000 buildings around Isfahan, a small part of what stands, and neither Overture
Maps nor Microsoft's outlines from satellite pictures cover the city. Its streets and lanes are mapped well, though. So
where no outline is mapped, houses are laid out by rule on lots between today's streets: as many as the built-up share of
each hectare that satellites saw (GHS-BUILT-S), as high as its mean height (GHS-BUILT-H), and from the year its built-up
ground grew. Each stands on the north side of its lot with its yard to the south, as Iranian houses do. These houses are
an estimate of the city's grain, and no single one is evidence of a house in that place.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, clean
from atlas.derivations.city.lots import Growth, lots
from atlas.derivations.city.today import CHURCHES, HALLS, dice, number, started
from atlas.derivations.mexico_city.work import spread
from atlas.importers.osm import Feature

# Half widths of today's streets by their class, in metres. Lanes of the old city are narrow.
WIDTHS = {"trunk": 14, "primary": 11, "secondary": 9, "tertiary": 7, "unclassified": 4.5, "residential": 3.5, "living_street": 3,
          "service": 2.5, "pedestrian": 4, "motorway": 16}
# Ground that is no lot: water, parks, fields, graveyards, works, the army's land and schools' yards.
OPEN = {"park", "garden", "pitch", "stadium", "sports_centre", "golf_course", "playground", "farmland", "orchard", "meadow", "grass", "cemetery",
        "grave_yard", "forest", "wood", "scrub", "military", "quarry", "construction", "railway", "landfill", "university", "school", "college",
        "hospital", "allotments", "farmyard", "vineyard", "greenfield", "heath", "bare_rock", "grassland", "brownfield", "parking", "water"}
# Square metres of a lot near the middle, and how deep a house stands into it from its north side. Lots grow by a share
# for each kilometre away, so that the far suburbs, of which nobody would see single houses, need fewer.
LOT, DEPTH, WIDER = 240.0, 0.62, 0.22
# In the old city most houses of today came after the first of these years and before the last, and one in so many is older.
REBUILT = (1890, 1965, 2010)
KEPT = 0.08
# Higher than this only with steel and lifts.
TOWER = 40


def outlines(features: list[Feature], taken: set[str]) -> list[today.Outline]:
    return today.outlines(features, taken)


def streets(features: list[Feature]) -> BaseGeometry:
    """Today's streets and lanes as ground."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = [(place.plane(f.shape), WIDTHS[f.tags["highway"]]) for f in features
             if f.shape.geom_type == "LineString" and f.tags.get("highway") in WIDTHS and not f.tags.get("tunnel")]
    parts = [line.buffer(half, cap_style="flat", quad_segs=2) for line, half in lines if line.intersects(window)]
    return shapely.union_all(parts)


def open_ground(features: list[Feature]) -> BaseGeometry:
    shapes = []
    for f in features:
        if not f.shape.geom_type.endswith("Polygon"):
            continue
        kinds = {f.tags.get(k) for k in ("landuse", "leisure", "amenity", "natural")}
        if kinds & OPEN:
            shapes.append(shapely.make_valid(place.plane(f.shape)))
    return shapely.union_all(shapes)


def blocks(features: list[Feature], closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets, without `closed` ground. Pieces of 16 tiles side by side, joined by processes."""
    roads = streets(features)
    shapely.prepare(roads)
    side = 2 * place.HALF / 16

    def piece(i: int) -> list[shapely.Polygon]:
        x0, y0 = -place.HALF + (i % 16) * side, -place.HALF + (i // 16) * side
        box = shapely.box(x0, y0, x0 + side, y0 + side)
        land = box.difference(roads.intersection(box)).difference(closed.intersection(box))
        return [p for p in place.polygons(land) if p.area > 60]

    return [p for part in spread(piece, 256) for p in part]


def made_up(pieces: list[shapely.Polygon], data_dir: Path, seed: int = 1598, part: Callable[[shapely.Polygon], shapely.Polygon | None] | None = None) -> list[Building]:
    """Houses on lots between the streets, as dense as satellites saw the built-up ground, each on the north of its lot.

    `part` cuts the house out of its lot in another way.
    """

    def cut(i: int) -> list[shapely.Polygon]:
        rng = np.random.default_rng(seed + i)
        out = []
        for block in pieces[i::512]:
            away = float(np.hypot(*block.centroid.coords[0])) / 1000
            out += list(lots(block, block=4200, lot=LOT * (1 + WIDER * away), gap=0.0, rng=rng))
        return out

    plots = [p for part in spread(cut, 512) for p in part]
    x, y = np.array([p.centroid.coords[0] for p in plots]).T
    shares = built.shares(data_dir, x, y)
    heights = built.heights(data_dir, x, y)
    rng = np.random.default_rng(seed)
    throws = rng.random(len(plots))
    years = built.years(shares, rng.random(len(plots)))
    out = []
    for plot, share, high, throw, year in zip(plots, shares[:, -1].tolist(), heights.tolist(), throws.tolist(), years.tolist(), strict=True):
        # The share of the hectare that roofs cover. A house takes about 62 % of its lot, and streets about a fifth of the hectare.
        if throw > min(1.0, share / 10_000 / (DEPTH * 0.78)):
            continue
        house = (part or _north_part)(plot)
        if house is None:
            continue
        out.append(Building(house, "house", float(high), int(year), place.NOW, seed=int(rng.integers(1, 32000))))
    return out


def _north_part(plot: shapely.Polygon) -> shapely.Polygon | None:
    """The part of a lot on its north side, so that the yard lies to the south in the sun."""
    x0, y0, x1, y1 = plot.bounds
    cut = y1 - (y1 - y0) * DEPTH
    part = plot.intersection(shapely.box(x0 - 1, cut, x1 + 1, y1 + 1))
    if part.geom_type != "Polygon" or part.area < 30:
        return None
    return clean(part.buffer(-0.4, join_style="mitre"), 0.5)


def dated(houses: list[Building], rows: list[today.Outline], data_dir: Path, geography: dict, seed: int = 1925) -> list[Building]:
    """Years, heights and looks for the made-up houses and the mapped ones."""
    later = Growth(geography["later"], np.random.default_rng(seed), before=20)
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    out = []
    for b in houses:
        rng = np.random.default_rng(b.seed)
        middle = b.shape.centroid
        year = _year(middle, b.start, later, old, rng)
        kind, height = looks("yes", b.shape.area, year, b.height, None, None, rng)
        out.append(Building(b.shape, kind, height, year, place.NOW, seed=b.seed))
    if rows:
        x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
        seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows]))
        mean = built.heights(data_dir, x, y)
        for row, drawn, usual in zip(rows, seen.tolist(), mean.tolist(), strict=True):
            rng = dice(row.name)
            year = started(row.tags, rng) or _year(row.middle, drawn, later, old, rng)
            kind, height = looks(row.tags["building"], row.shape.area, year, usual, number(row.tags.get("building:levels")), number(row.tags.get("height")), rng)
            out.append(Building(row.shape, kind, height, year, place.NOW, seed=int(rng.integers(1, 32000))))
    return out


def _year(middle: shapely.Point, drawn: int, later: Growth, old, rng: np.random.Generator) -> int:
    if old.contains(middle):
        return int(rng.integers(1750, 1890)) if rng.random() < KEPT else int(rng.triangular(*REBUILT))
    year = later.year(middle) or drawn
    # Many houses of the first years of a quarter made way for higher ones.
    if year < 1960 and rng.random() < 0.45:
        year = max(drawn, int(rng.integers(1965, 2015)))
    return year


def looks(use: str, area: float, year: int, usual: float, levels: float | None, tagged: float | None, rng: np.random.Generator) -> tuple[str, float]:
    """A kind and a height. Tagged heights and floors win over the mean of the hectare."""
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 7) * rng.uniform(0.75, 1.4) / 3.2), 1, 16)) * 3.2 + 0.6
    if area < 90:
        height = min(height, 10.2)
    if use in CHURCHES:
        return "khedival", min(6 + area**0.5 * 0.3, 16)
    if use in HALLS or (area > 2500 and use in ("yes", "university", "school", "hospital", "government", "office", "commercial")):
        return "hall", min(height, rng.uniform(7, 14))
    if levels and levels < 60:
        height = levels * 3.2 + 0.8
    if tagged and 2 < tagged < 250:
        height = tagged
    if year < 1930:
        # Houses of mud brick around a court, of one or two floors.
        return "mudbrick", min(height, rng.uniform(3.5, 7.5))
    if year < 1965:
        return "baghdadi", min(height, round(rng.uniform(1, 2.6)) * 3.4 + 0.6)
    if height > TOWER and year > 1985:
        return ("glass" if rng.random() < 0.2 else "slab"), height
    # Facades of yellow brick, and since the 1990s of pale stone.
    stone = year > 1995 and rng.random() < 0.55
    return ("flats" if stone and height > 12 else "dusty" if stone else "baghdadi"), height

