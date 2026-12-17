"""The houses of Vienna before today's.

The cadastre of 1829 drew every house of the city, its suburbs and its villages. Those houses stand from the year that
the town reached their place: the settlement of the 10th century, its growth by the end of the 12th, the ring of the
Babenberg wall, the villages with the year they are first named, and the suburbs and villages of a map of 1704. Outside
the walls they burn in the sieges of 1529 and 1683 and rise again. That houses stood on the plots of 1829 in earlier
centuries is an assumption, and so are their years and heights.

Before the town and where the cadastre has nothing, as in the Roman camp and its suburbs, the suburbs that made way for
the field of fire in front of the walls, and the villages of the Bronze and Iron Ages, city/quarters.py lays out lots by
rule. Houses built after 1829 that are gone stand where a later house of today stands in a quarter of the 19th century.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
import shapely.affinity
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import FLAT, Building, clean, mansard, roofed
from atlas.derivations.city.lots import box_around, courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.vienna.modern import House
from atlas.derivations.vienna.ogd import Ogd

# What the cadastre calls a building: of stone or brick, of wood, public, military, and churches.
BUILT = {"Stein": "biedermeier", "Holz": "wooden", "Oefftl": "palazzo", "Militaer": "biedermeier", "Kirche": "church"}
# The sieges, in which the Ottoman armies and the defenders burned the suburbs and many villages.
SIEGES = (1529, 1683)
# The houses of the map of 1704 stood by then.
MAPPED = 1704
SURVEYED = 1829
# The year the fortress was mostly gone.
FORTRESS = 1862
# A house did not last forever before the 18th century: after this many years another one stood on its plot.
LASTS = (110, 260)
# Where more than this share of the ground within REACH metres was built on in 1829, the town was dense.
DENSE, REACH = 0.32, 70.0
# Gone houses of the 19th century stand where a later house of today stands among older ones, and the bombs of 1944 and
# 1945 ended those that were followed by houses of these years.
GRUENDERZEIT, BOMBED = 1919, (1946, 1962)


@dataclass
class Zones:
    """The town and its villages through time, from the city's archaeologists and historians."""

    tenth: BaseGeometry
    twelfth: BaseGeometry
    walled: BaseGeometry
    villages: list[tuple[int, int, BaseGeometry]]
    mapped: BaseGeometry

    @classmethod
    def read(cls, data: Ogd) -> Zones:
        settled = data.read("MITTELALTSDLGOGD")
        tenth = shapely.union_all([f.shape for f in settled if int(f.tags["TYP"]) in (1, 2)])
        twelfth = shapely.union_all([f.shape for f in settled if int(f.tags["TYP"]) == 3])
        ring = next(f.shape for f in data.read("MITTELALTMAUEROGD") if "Babenberg" in f.tags["TYP_TEXT"])
        walled = shapely.Polygon(ring.coords).buffer(0).union(twelfth).union(tenth)
        dated = [f for f in data.read("ARCHAEODATIERUNGOGD") if f.tags.get("HAUPT_KATEGORIE") == "Siedlung" and f.tags.get("BEGINN") is not None]
        villages = [(int(f.tags["BEGINN"]), int(f.tags["ENDE"]), f.shape) for f in dated if f.tags["HAUPT_ART"] == "Dorf" and 1000 < int(f.tags["BEGINN"]) < 1529]
        mapped = shapely.union_all([f.shape for f in dated if int(f.tags["BEGINN"]) in range(1690, 1705)])
        return cls(tenth, twelfth, walled, villages, mapped)

    def reached(self, at: shapely.Point, rng: np.random.Generator) -> int:
        """When the town or a village reached a place that the cadastre shows built on."""
        if self.tenth.contains(at):
            return int(rng.integers(950, 1100))
        if self.twelfth.contains(at):
            return int(rng.integers(1100, 1200))
        if self.walled.contains(at):
            return int(rng.integers(1200, 1300))
        for first, _, shape in self.villages:
            if shape.contains(at):
                # Villages are older than the first record of their name.
                return int(rng.integers(first - 60, first + 40))
        if self.mapped.contains(at):
            return int(rng.integers(1684, MAPPED))
        return int(MAPPED + (SURVEYED - MAPPED) * rng.random() ** 0.8)


def _dense(shapes: list[shapely.Polygon]) -> np.ndarray:
    """Which houses stood among many others in 1829."""
    spots = shapely.get_coordinates(shapely.centroid(np.array(shapes, dtype=object)))
    areas = shapely.area(np.array(shapes, dtype=object))
    near = cKDTree(spots).query_ball_point(spots, REACH)
    return np.array([areas[n].sum() / (np.pi * REACH**2) for n in near]) > DENSE


def surveyed(data: Ogd, zones: Zones, closed: BaseGeometry, seed: int = 1829) -> list[Building]:
    """The houses of the cadastre, from the year their place was reached until something later needs their ground."""
    rng = np.random.default_rng(seed)
    found = [(f.tags["TYP"], p) for f in data.read("FRANZKATOGD") if f.tags.get("TYP") in BUILT for p in place.polygons(f.shape)]
    # The cadastre draws the walls of the fortress as narrow military buildings, which the walls of the geography
    # stand for. The fortress's own buildings went with it from 1858.
    found = [(kind, shape) for kind, shape in found if shape.area > 14 and (kind != "Militaer" or 2 * shape.area / shape.length > 8)]
    fortress = prep(shapely.union_all([f.shape for f in data.read("STADTBEFESTIGOGD")]).buffer(15))
    dense = _dense([shape for _, shape in found])
    shut, walled = prep(closed), prep(zones.walled)
    middle = shapely.Point(0, 0)
    out: list[Building] = []
    for (kind, shape), crowded in zip(found, dense.tolist(), strict=True):
        at = shape.representative_point()
        if shut.contains(at):
            continue
        outline = clean(shape, 0.4)
        if outline is None or outline.area < 14:
            continue
        inside = walled.contains(at)
        start = zones.reached(at, rng)
        near = at.distance(middle) < 2600
        spans = []
        for siege in SIEGES:
            if inside or start >= siege or rng.random() > (1.0 if near else 0.7):
                continue
            spans.append((start, siege))
            start = siege + int(rng.integers(3, 40 if siege == 1529 else 22))
        spans.append((start, FORTRESS if kind == "Militaer" and fortress.intersects(shape) else place.NOW))
        parts = _wings(outline)
        for first, last in spans:
            while last - first >= 6:
                end = last if first >= 1700 or last - first < LASTS[1] else first + int(rng.integers(*LASTS))
                # The parts of one large house are of one height.
                seed = int(rng.integers(1, 1 << 30))
                out += [_house(part, BUILT[kind], first, min(end, last), inside, crowded, np.random.default_rng(seed)) for part in parts]
                first = end
    return out


def _wings(outline: shapely.Polygon, cell: float = 28.0) -> list[shapely.Polygon]:
    """A large house whose outline takes no roof, such as a hospital around several courts, cut into pieces that each
    take one, along the lines of the rectangle around it."""
    if outline.area < 600 or roofed(Building(outline, "palazzo", 10, 0, 1), 0.8).roof != FLAT or mansard(Building(outline, "palazzo", 10, 0, 1), 3.0, 4.0).roof != FLAT:
        return [outline]
    corners = box_around(outline)
    turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0])[::-1])))
    flat = shapely.affinity.rotate(outline, -turn, origin=(0, 0))
    west, south, east, north = flat.bounds
    out = []
    for x in np.arange(west, east, cell):
        for y in np.arange(south, north, cell):
            for piece in place.polygons(flat.intersection(shapely.box(x, y, x + cell, y + cell))):
                piece = clean(shapely.affinity.rotate(piece, turn, origin=(0, 0)), 0.4)
                if piece is not None and piece.area > 14:
                    out.append(piece)
    return out or [outline]


def _house(shape: shapely.Polygon, kind: str, start: int, end: int, inside: bool, dense: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if kind == "church":
        return roofed(Building(shape, "church", rng.uniform(10, 15), start, end, seed=seed), 1.1)
    if kind == "wooden":
        return roofed(Building(shape, "wooden", rng.uniform(3.5, 5.5), start, end, seed=seed, paved=dense), 0.85)
    old = start < 1550
    if inside:
        height = rng.uniform(6, 9) if start < 1400 else rng.uniform(8, 12) if old else rng.uniform(11, 15) if start < 1700 else rng.uniform(14, 20)
    elif dense:
        height = rng.uniform(5, 8) if start < 1683 else rng.uniform(7, 12.5)
    else:
        height = rng.uniform(4, 6.5) if start < 1683 else rng.uniform(4.5, 7.5)
    if shape.area > 900 and kind == "palazzo":
        height = max(height, rng.uniform(12, 17))
    look = "medieval" if old else kind
    building = roofed(Building(shape, look, height, start, end, seed=seed, paved=dense or inside), 1.0 if old else 0.8)
    # Houses around several courts, or with many corners, have a steep roof along the street and every court.
    return mansard(building, 3.0, 4.0) if building.roof == FLAT else building


def lost(found: list[House], seed: int = 1890) -> list[Building]:
    """The houses of the 19th century that stood where a later one stands, among houses that are older than 1919."""
    rng = np.random.default_rng(seed)
    spots = np.array([[h.x, h.y] for h in found])
    starts = np.array([h.start for h in found])
    heights = np.array([h.height for h in found])
    old = np.flatnonzero((starts < GRUENDERZEIT) & (starts > 1840))
    tree = cKDTree(spots[old])
    later = np.flatnonzero(starts >= GRUENDERZEIT)
    around = cKDTree(spots).query_ball_point(spots[later], 110, return_length=True)
    mine = tree.query_ball_point(spots[later], 110, return_length=True)
    later = later[(around >= 6) & (mine >= 0.45 * around)]
    out = []
    for i, mine in zip(later.tolist(), tree.query_ball_point(spots[later], 110), strict=True):
        house = found[i]
        if house.tags.get("building") in ("house", "detached", "villa", "garage", "industrial", "warehouse"):
            continue
        first = int(np.median(starts[old][mine])) + int(rng.integers(-6, 7))
        last = int(rng.integers(1944, 1946)) if BOMBED[0] <= house.start <= BOMBED[1] else house.start
        if last - first < 12:
            continue
        top = float(np.median(heights[old][mine]) or 16) + float(rng.uniform(-1.5, 1.5))
        for part in place.polygons(house.shape):
            outline = clean(part, 0.5)
            if outline is not None and outline.area > 40:
                building = roofed(Building(outline, "gruenderzeit", max(top, 9), first, last, seed=int(rng.integers(1, 32000))), 0.75)
                building.height = max(building.height - building.rise * 0.9, 6)
                out.append(building)
    return out


def quarters_of(geography: dict, data: Ogd, zones: Zones, lot: float = 380) -> list[Quarter]:
    """The quarters laid out by rule: the Roman ones and the early town from the archaeologists' areas, the suburbs
    that were cleared for the field of fire, and the prehistoric villages. Their shares come from the geography."""
    roman = {f.tags["BEREICH"]: f.shape for f in data.read("ARCHAEOSDLGOGD")}
    out, before = [], shapely.Polygon()
    for entry in geography["early"]:
        shape = roman[entry["roman"]] if "roman" in entry else zones.tenth if entry.get("town") else place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(Quarter(entry["name"], shape.difference(before), years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", lot)))
        before = before.union(shape)
    # The suburbs and villages of the Middle Ages, where nothing of them stood in 1829.
    for first, last, shape in zones.villages:
        if last == 1529:
            out.append(Quarter("suburb", shape.difference(before), np.array([first - 60, first, 1300, 1528, 1529]), np.array([0, 0.3, 0.55, 0.6, 0]), 420))
    for f in data.read("ARCHAEODATIERUNGOGD"):
        tags = f.tags
        if tags.get("HAUPT_ART") == "Dorf" and tags.get("ENDE") is not None and -1000 < int(tags["ENDE"]) <= 0:
            first, last = max(int(tags["BEGINN"]), -1100), int(tags["ENDE"])
            out.append(Quarter("village", f.shape.difference(before), np.array([first, first + 40, last - 40, last]), np.array([0, 0.14, 0.14, 0]), 650))
    return out


def early(geography: dict, data: Ogd, zones: Zones, closed: BaseGeometry, seed: int = 97) -> list[Building]:
    return laid_out(quarters_of(geography, data, zones), closed, [], _early, turns=(400, 1100), rng=np.random.default_rng(seed), lot=380, lasts=(80, 200))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw = rng.random()
    seed = int(rng.integers(1, 32000))
    if start < 0:
        return roofed(Building(_part(shape, rng, 0.3), "hut", rng.uniform(2.6, 3.6), start, end, seed=seed, paved=False), 0.6)
    if start < 450:
        if quarter.name.startswith("Legionary camp"):
            return roofed(Building(_part(shape, rng, 0.75), "house", rng.uniform(4.5, 7), start, end, seed=seed), 0.42)
        # Outside the camp the houses stood along the roads with gardens behind them, so the ground between stays green.
        kind = "domus" if throw < 0.25 else "house"
        building = Building(courtyard(shape, 5.5) if kind == "domus" else _part(shape, rng, 0.55), kind, rng.uniform(4, 7), start, end, seed=seed, paved=False)
        return roofed(building, 0.42)
    if start < 1100:
        return roofed(Building(_part(shape, rng, 0.35), "hut", rng.uniform(2.8, 4.2), start, end, seed=seed, paved=False), 0.8)
    return roofed(Building(_part(shape, rng, 0.45), "timbered", rng.uniform(4, 7), start, end, seed=seed), 0.9)


def _part(shape: shapely.Polygon, rng: np.random.Generator, share: float) -> shapely.Polygon:
    """The house on a lot, with a yard or a garden beside it."""
    pieces = list(halves(shape, shape.area * share, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape
