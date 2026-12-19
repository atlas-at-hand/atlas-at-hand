"""The houses of Copenhagen before today's, and of the villages around it.

The lanes of the medieval town mostly kept their lines through the fires of 1728 and 1795, and the streets of
Christianshavn, Nyboder and Frederiksstaden are those that were laid out for them, so the houses before today's stand
along today's streets, from the year the town reached a place (`growth` in content/copenhagen/geography.yaml) until
today's building takes their ground. That is an assumption, and so are the houses' sizes and years. Where and from
when houses were of brick is drawn by hand (`stone`); elsewhere they are half-timbered under red tiles. Fires end some
of them. A house waits until its ground has been filled. The villages are laid out by rule (city/quarters.py).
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
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.constantinople.modern import Fires
from atlas.derivations.london.fabric import part, rows
from atlas.derivations.paris.fabric import _patch
from atlas.derivations.st_petersburg.fabric import blocks, on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm.fabric import BACK, YARD, Edge, _farmsteads, _patches
from atlas.importers.osm import Feature

# Metres along the street and behind it: a house in the medieval town, in the town of Christian IV and Frederik V, and further out.
CROWDED, NEAR, FAR = (8.0, 13.0), (12.0, 11.0), (16.0, 8.0)
# Within these distances of the Church of Our Lady.
TOWN, RAMPARTS = 650, 2000
CHURCH = [55.6797, 12.5729]
# The share of the street front that was fences, gates and empty lots outside the medieval town, before 1700 and after it, and inside it.
OPEN, OPEN_TOWN = (0.35, 0.15), 0.06
# Inside the ramparts most yards held wings, workshops and stables; outside them most were gardens.
BACK_FILL = ((TOWN, 0.6), (RAMPARTS, 0.35), (np.inf, 0.1))
TIMBER_LASTS = (50, 130)
BRICK_LASTS = (120, 260)
MEDIEVAL = 1500
# Most houses that stood in these years were changed in them: Christian IV's town, and the blocks of flats of the 1870s to 1900s.
TURNS = (1630, 1880)
# Brick houses before this year have the stepped gables of the Dutch Renaissance; after it they are plastered in yellow and ochre.
GABLED = 1730


def lined(features: list[Feature], geography: dict, closed: BaseGeometry, green: BaseGeometry, dry: Dry,
          seed: int = 1167) -> tuple[list[Building], list[tuple[shapely.Polygon, int]]]:
    """The houses of the town from the 11th century on, until something later needs their ground, and the gardens
    inside the blocks with the year they began."""
    rng = np.random.default_rng(seed)
    growth = Growth(geography["growth"], rng, before=20)
    last = place.year(geography["growth"][-1]["year"])
    fires = Fires(geography["fires"])
    stone = [(place.year(s["from"]), s.get("share", 1.0), prep(place.area(s["area"]))) for s in geography["stone"]]
    gardens = [(place.year(g["from"]), place.year(g["to"]), prep(place.area(g["area"]))) for g in geography["gardens"]]
    parks = prep(green)
    church = place.spot(CHURCH)
    edge = Edge(1254)
    out: list[Building] = []
    yards: list[tuple[shapely.Polygon, int]] = []

    def reached(at: shapely.Point) -> int | None:
        own = growth.year(at)
        return own if own is not None and own <= MEDIEVAL else growth.year(edge.point(at))

    def begins(at: shapely.Point, first: int) -> int:
        start = max(reached(at) or last, first - 20)
        for opened, gone, garden in gardens:
            if opened < start + 60 and gone > start and garden.contains(at):
                start = gone + int(rng.integers(0, 20))
        return start

    def stony(at: shapely.Point) -> tuple[int, float]:
        """From when houses here were of brick, and the share of them before the rules required it."""
        return min(((year, share) for year, share, area in stone if area.contains(at)), default=(1880, 0.0))

    for block in blocks(features, geography, closed):
        middle = block.representative_point()
        first = reached(middle) or last
        away = float(np.hypot(middle.x - church[0], middle.y - church[1]))
        size = CROWDED if away < TOWN else NEAR if away < RAMPARTS else FAR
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
                elif away < RAMPARTS:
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
        throw = 0.35 * throw + 0.65 * float(ndtr(_patches()(at.x, at.y)))
    required, share = stone
    for first, last in fires.spans(at, start, place.NOW, rng):
        while last - first >= 6:
            brick = first >= required or (early < share and first >= required - 200)
            lasts = BRICK_LASTS if brick else TIMBER_LASTS
            until = last if last - first < lasts[1] or first > 1880 else first + int(rng.integers(*lasts))
            for turn in TURNS:
                if first < turn - 10 < until and rng.random() < (0.6 if not brick else 0.3):
                    until = turn + int(rng.integers(-5, 30))
            if throw > (OPEN_TOWN if away < TOWN else OPEN[first > 1700]):
                house = _house(shape, first, min(until, last), away, brick, rng)
                if back:
                    house.height *= 0.7
                out.append(house)
            first = until
    return out


def _house(shape: shapely.Polygon, start: int, end: int, away: float, brick: bool, rng: np.random.Generator) -> Building:
    seed = int(rng.integers(1, 32000))
    if not brick:
        # Half-timbered houses of one storey, or two and a loft in the town, under steep roofs of red tile or thatch.
        height = rng.uniform(6, 10) if away < TOWN else rng.uniform(4.5, 7.5) if away < RAMPARTS else rng.uniform(3.6, 6)
        return roofed(Building(part(shape, rng), "timbered", height, start, end, seed=seed), 0.9)
    if start < GABLED:
        # Brick houses of the Renaissance and the baroque with their gables to the street, as in Christianshavn.
        return roofed(Building(shape, "canal", rng.uniform(9, 14), start, end, seed=seed), 1.0)
    if start < 1860:
        # The plastered houses of brick of the rebuilding after the fires, in yellow, ochre and grey, of three to five storeys.
        height = rng.uniform(11, 17) if away < RAMPARTS else rng.uniform(8, 12)
        return roofed(Building(shape, "biedermeier", height, start, end, seed=seed), 0.55)
    # The blocks of flats of the bridge quarters, of five or six storeys.
    return roofed(Building(shape, "gruenderzeit", rng.uniform(16, 22), start, end, seed=seed), 0.3)


def villages(entries: list[dict], closed: BaseGeometry, dry: Dry, seed: int = 1186) -> list[Building]:
    """The villages, the farms and the inns that the city swallowed, each a patch with the share of its lots built on in each year."""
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
    return on_land(laid_out(found, closed, [], _farm, turns=(1660, 1860), rng=rng, lot=900, lasts=TIMBER_LASTS, ranks=_farmsteads), dry)


def _farm(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    # Long houses of posts and wattle before the 13th century, then half-timbered farms around their yards.
    kind = "hut" if start <= 1200 else "timbered"
    return roofed(Building(part(shape, rng), kind, rng.uniform(3.4, 5.5), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.9)
