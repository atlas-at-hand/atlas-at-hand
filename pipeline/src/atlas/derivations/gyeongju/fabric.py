"""The houses of Gyeongju before today's, of which nobody knows each, so they are estimates (city/quarters.py).

The villages of Saro are pit houses under thatch, as Seoul's Baekje towns. The blocks of the Silla city hold houses of
timber and earth around yards, under grey tiles or rice straw: Samguk yusa says that in the 880s every house of the
capital was roofed with tiles, so the share of tiles grows towards then (`tiles` in each ward). The palaces hold halls
around courts. After 935 the capital empties, and from the Joseon the town lies inside and around its walls north-west
of the tombs, between today's lanes, with villages in the country around. The house rules are Seoul's (seoul/fabric.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing.fabric import lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.gyeongju import grid
from atlas.derivations.kyoto import fabric as kyoto
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import even
from atlas.derivations.seoul import fabric as seoul
from atlas.derivations.xian.fabric import built

# The fall of Silla, the Mongols' war, the Imjin War: houses changed with each.
TURNS = (935, 1238, 1592)
LASTS = (120, 320)
# Square metres of a lot in the wards of the Silla city, of a lot in a palace, and in the Joseon town.
LOT, PALACE, TOWN = 420, 1100, 300
# A street of the plan is drawn while at least this many houses stand beside it, no longer than this year, and the houses
# beside it reach so deep into the block, in metres.
BESIDE, STREETS_UNTIL, DEEP = 3, 1300, 18


def _tiles(entry: dict) -> np.ndarray:
    return np.array([[place.year(y), share] for y, share in entry.get("tiles", [[0, 0.3]])], float)


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, tiles: np.ndarray) -> Building:
    """A pit house of Saro, a hall of a palace, or a house of the city under tiles or straw by the share of its year."""
    if style == "pit":
        return seoul.house("baekje", shape, start, end, rng)
    if style == "palace":
        return seoul.house("palace", shape, start, end, rng)
    return seoul.house("hanok", shape, start, end, rng, float(np.interp(start, tiles[:, 0], tiles[:, 1])))


def wards(geography: dict, closed: BaseGeometry, seed: int = 676) -> list[Building]:
    """The wards of the Silla city, on the blocks of the plan inside each ward's area, and the villages of Saro and the
    palaces, which keep to their own drawn areas."""
    found, styles, tiles = [], {}, {}
    taken = shapely.Polygon()
    for entry in geography["wards"]:
        area = place.area(entry["area"]).difference(taken)
        taken = taken.union(place.area(entry["area"]))
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        shares = np.array([share for _, share in entry["levels"]], float)
        if entry.get("plan", True):
            area = shapely.union_all([shape.intersection(area) for _, shape in grid.blocks(area)])
        style = entry.get("style", "silla")
        found.append(Quarter(entry["name"], area, years, shares, entry.get("lot", PALACE if style == "palace" else LOT)))
        styles[entry["name"]], tiles[entry["name"]] = style, _tiles(entry)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng, tiles[quarter.name])

    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        """A ward fills in patches of a few blocks, not evenly over it."""
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        return even(0.7 * noise.share(x, y, 380.0, seed) + 0.3 * rng.random(len(x)))

    return laid_out(built(found), closed, geography["gardens"], build, turns=TURNS[:2], rng=np.random.default_rng(seed), lot=LOT,
                    block=5200, lasts=LASTS, ranks=ranks)


def streets(geography: dict, houses: list[Building]) -> list[dict]:
    """The streets of the plan around the blocks of the wards, each piece from its ward's `laid_out` for the years in
    which at least BESIDE houses stood beside it. Where nobody lived the streets went back to the fields."""
    pieces, laid = [], []
    seen: set = set()
    for entry in geography["wards"]:
        if not entry.get("plan", True):
            continue
        keys = {key for key, _ in grid.blocks(place.area(entry["area"]))} - seen
        seen |= keys
        for line, wide, _ in grid.streets(keys):
            pieces.append((line, wide, DEEP))
            laid.append(place.year(entry.get("laid_out", entry["levels"][0][0])))
    early = [b for b in houses if b.start < STREETS_UNTIL and b.kind != "farm"]
    if not pieces or not early:
        return []
    years = np.arange(min(laid), STREETS_UNTIL)
    starts = np.clip(np.array([b.start for b in early]) - years[0], 0, len(years))
    ends = np.clip(np.array([b.end for b in early]) - years[0], 0, len(years))
    zones = [line.buffer(width / 2 + deep + 4, cap_style="flat") for line, width, deep in pieces]
    which, found = shapely.STRtree([b.shape for b in early]).query(zones, predicate="intersects")
    count = np.zeros((len(pieces), len(years) + 1), int)
    np.add.at(count, (which, starts[found]), 1)
    np.add.at(count, (which, ends[found]), -1)
    lived = kyoto._together(pieces, np.cumsum(count, axis=1)[:, :-1] >= BESIDE)
    out = []
    for (line, width, _), on, first in zip(pieces, lived, laid, strict=True):
        on = kyoto._steady(on & (years >= first))
        for start, end in kyoto._runs(on, years):
            out.append({"from": start, "to": end, "width": width, "surface": "earth", "points": np.round(np.array(line.coords), 1).tolist()})
    return _merged(out)


def _merged(pieces: list[dict]) -> list[dict]:
    groups: dict[tuple, list] = {}
    for p in pieces:
        groups.setdefault((p["from"], p["to"], p["width"]), []).append(shapely.LineString(p["points"]))
    out = []
    for (start, end, width), lines in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(lines))):
            out.append({"from": start, "to": end, "width": width, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def towns(geography: dict, features: list, closed: BaseGeometry, seed: int = 1392) -> list[Building]:
    """The town of the Goryeo and the Joseon inside and around its walls, between today's lanes, which there follow the
    old ones. It fills in patches, from the gates and the government offices out."""
    styles = {entry["name"]: entry.get("style", "hanok") for entry in geography["towns"]}
    tiles = {entry["name"]: _tiles(entry) for entry in geography["towns"]}
    found = built(quarters(geography["towns"], lot=TOWN))
    lanes_ = lanes(features, shapely.union_all([q.area for q in found]), half=2.2)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng, tiles[quarter.name])

    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        return even(0.6 * noise.share(x, y, 200.0, seed) + 0.4 * rng.random(len(x)))

    return laid_out(found, shapely.union_all([closed, lanes_]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed),
                    lot=TOWN, block=2600, lasts=LASTS, ranks=ranks)


villages = seoul.villages
country = seoul.country
