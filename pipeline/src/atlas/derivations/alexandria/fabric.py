"""The streets of Deinocrates' grid and the houses of Alexandria before today's, of which nobody knows each (city/quarters.py).

Inside the Ptolemaic walls the lots lie on the blocks between the grid's streets, so they follow them. The quarters
outside, the Turkish town on the isthmus and the villages are laid out by rule as well.
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.prepared
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import rough
from atlas.derivations.city import lots, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, laid_out

# Rome took the city, the Arabs took it, and the Ottomans: houses changed with each.
TURNS = (-30, 641, 1517)
LOT = 330


class Grid:
    """Deinocrates' streets: lines along the Canopic Way and across it, `along` and `across` metres apart."""

    def __init__(self, entry: dict):
        self.entry = entry
        self.middle = np.array(place.spot(entry["at"]))
        a = np.radians(entry["bearing"])
        self.u, self.v = np.array([np.sin(a), np.cos(a)]), np.array([-np.cos(a), np.sin(a)])

    def spot(self, along: float, across: float) -> np.ndarray:
        return self.middle + along * self.u + across * self.v

    def lines(self) -> list[tuple[BaseGeometry, float]]:
        """Each street with its width, as long as the grid reaches."""
        e = self.entry
        (r0, r1), (c0, c1) = e["rows"], e["columns"]
        out = []
        for row in range(r0, r1 + 1):
            out.append((shapely.LineString([self.spot(c0 * e["along"], row * e["across"]), self.spot(c1 * e["along"], row * e["across"])]), e["main"] if row == 0 else e["width"]))
        for column in range(c0, c1 + 1):
            out.append((shapely.LineString([self.spot(column * e["along"], r0 * e["across"]), self.spot(column * e["along"], r1 * e["across"])]), e["main"] if column == 0 else e["width"]))
        return out

    def streets(self) -> BaseGeometry:
        """The ground of the streets."""
        return shapely.union_all([line.buffer(width / 2 + 1, cap_style="flat") for line, width in self.lines()])

    def blocks(self) -> BaseGeometry:
        """The blocks between the streets, each its own polygon, so that lots line up with them."""
        e = self.entry
        (r0, r1), (c0, c1) = e["rows"], e["columns"]
        corners = [self.spot(a * e["along"], b * e["across"]) for a, b in ((c0, r0), (c1, r0), (c1, r1), (c0, r1))]
        return shapely.Polygon(corners).difference(self.streets())

    def ways(self, ancient: BaseGeometry, walled: BaseGeometry) -> list[dict]:
        """The streets for the index: inside the walls of the 9th century until the modern town, outside them until the city shrank."""
        e = self.entry
        out = []
        for line, width in self.lines():
            for inside, until in ((line.intersection(walled), e["walled_until"]), (line.intersection(ancient).difference(walled.buffer(-1)), e["outside_until"])):
                for piece in shapely.get_parts(inside):
                    if piece.geom_type == "LineString" and piece.length > 20:
                        out.append({"from": place.year(e["from"]), "to": place.year(until), "width": width, "surface": "stone",
                                    "points": np.round(np.array(piece.segmentize(60).coords), 1).tolist()})
        return out


def quarters(geography: dict, ancient: BaseGeometry, blocks: BaseGeometry) -> list[tuple[Quarter, str]]:
    """The quarters with their own land and style. What two of them hold belongs to the first."""
    out, before = [], shapely.Polygon()
    for entry in geography["ancient"]:
        shape = place.area(entry["area"])
        if entry.get("grid"):
            shape = shape.intersection(ancient).intersection(blocks)
        elif entry["style"] not in ("turkish",):
            shape = rough(shape, 18, 150)
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        out.append((Quarter(entry["name"], shape.difference(before), years, shares, entry.get("lot", LOT)), entry["style"]))
        before = before.union(shape)
    return out


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A house of a style and an age. Roofs were flat, as they are in Egypt: walls of plastered stone or mud brick under
    terraces, which the kinds `adobe`, `baghdadi`, `mudbrick` and `bayed` draw."""
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "palace":
        # Halls of white stucco around courts and gardens.
        return Building(courtyard(shape, 9) if throw < 0.7 else shape, "adobe", rng.uniform(9, 15), start, end, seed=seed, paved=False)
    if style == "tombs":
        return Building(courtyard(shape, 3) if throw < 0.4 else shape, "adobe", rng.uniform(2.5, 4), start, end, seed=seed, paved=False)
    if style == "camp":
        return Building(shape, "adobe", rng.uniform(4, 6), start, end, seed=seed)
    if style == "turkish":
        return Building(shape, "bayed" if throw < 0.7 else "mudbrick", rng.uniform(6, 11), start, end, seed=seed)
    if start >= 641:
        if start >= 1200 and throw < 0.4:
            return Building(shape, "bayed", rng.uniform(5, 9), start, end, seed=seed)
        return Building(courtyard(shape, 4) if throw < 0.3 else shape, "mudbrick", rng.uniform(3.5, 7.5), start, end, seed=seed)
    if style == "egyptian":
        return Building(courtyard(shape, 4) if throw < 0.3 else shape, "mudbrick" if throw < 0.75 else "adobe", rng.uniform(3, 6.5), start, end, seed=seed)
    if start < -60:
        # Houses of the Greeks around a court, of plastered stone.
        return Building(courtyard(shape, 5) if throw < 0.5 else shape, "adobe", rng.uniform(5, 9), start, end, seed=seed)
    if start < 400:
        # Houses of several floors were common. Caesar wrote that they were of stone with vaults, so they did not burn.
        if throw < 0.3:
            return Building(shape, "baghdadi", rng.uniform(10, 17), start, end, seed=seed)
        if throw < 0.5:
            return Building(courtyard(shape, 6), "adobe", rng.uniform(6, 10), start, end, seed=seed)
        return Building(shape, "adobe" if throw < 0.8 else "baghdadi", rng.uniform(6, 11), start, end, seed=seed)
    return Building(courtyard(shape, 5) if throw < 0.2 else shape, "mudbrick" if throw < 0.5 else "adobe", rng.uniform(4.5, 9.5), start, end, seed=seed)


def houses(geography: dict, ancient: BaseGeometry, blocks: BaseGeometry, closed: BaseGeometry, seed: int = 331) -> list[Building]:
    found = quarters(geography, ancient, blocks)
    styles = {q.name: style for q, style in found}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out([q for q, _ in found], closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=LOT, block=3000, gap=4)


def villages(geography: dict, closed: BaseGeometry, seed: int = 1798) -> list[Building]:
    rng = np.random.default_rng(seed)
    entries = []
    for entry in geography["villages"]:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        reach = entry["radius"] * rng.uniform(0.7, 1.1, len(turns))
        ring = rough(shapely.Polygon(np.column_stack([x + np.cos(turns) * reach, y + np.sin(turns) * reach])).buffer(30).buffer(-30), 22, 120)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 170))
    build = lambda _, shape, start, end, rng: house("egyptian", shape, start, end, rng)  # noqa: E731
    return laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=430, block=1500)


# Farmsteads on the land between the lake and the sea: the years in which they began and ended, how many, and their sides.
FARMS = (((-300, -100, 500, 700), 160, (12, 22)), ((1700, 1800, 1880, 1950), 110, (10, 18)))


def farms(water: BaseGeometry, near: BaseGeometry, seed: int = 12) -> list[Building]:
    """Farmsteads of mud brick around a court, scattered over the country. Their roofs are flat, as in all of Egypt."""
    rng = np.random.default_rng(seed)
    out = []
    town, wet = shapely.prepared.prep(near.buffer(150)), shapely.prepared.prep(water.buffer(60))
    for years, count, size in FARMS:
        for x, y in rng.uniform(-place.HALF * 0.97, place.HALF * 0.97, (count, 2)):
            at = shapely.Point(x, y)
            if town.contains(at) or wet.contains(at):
                continue
            start, end = int(rng.integers(years[0], years[1])), int(rng.integers(years[2], years[3]))
            shape = shapely.geometry.polygon.orient(place.rectangle(x, y, rng.uniform(*size), rng.uniform(*size), rng.uniform(0, 90)))
            out.append(Building(courtyard(shape, 4), "mudbrick", rng.uniform(3, 5), start, end, seed=int(rng.integers(1, 32000)), paved=False))
    return out


def predecessors(standing: list[Building], geography: dict, old: BaseGeometry, seed: int = 1882) -> list[Building]:
    """The houses of the 19th and early 20th centuries that today's took the place of: where the city had reached a
    lot before 1950 and today's house is later, an older one stands there from then until it."""
    rng = np.random.default_rng(seed)
    growth = lots.Growth(geography["later"], rng, before=20)
    shapely.prepare(old)
    out = []
    for b in standing:
        at = b.shape.centroid
        if b.start < 1950 or b.end != place.NOW or old.contains(at):
            continue
        if (year := growth.year(at)) and year < 1950 and year < b.start - 15:
            kind, height = ("khedival", rng.uniform(9, 18)) if year > 1860 else ("bayed", rng.uniform(7, 12))
            out.append(Building(b.shape, kind, round(min(height, b.height), 1), year, b.start, seed=b.seed))
    return out
