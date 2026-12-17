"""The houses of Nara before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Heijō-kyō's blocks hold either the mansion of a noble family, its halls behind an earthen wall, or the houses of
commoners along the streets with gardens and fields behind them, as in Kyoto's Heian-kyō, which copied it. The palace
holds the halls of the offices of state around their courts. The towns of the Middle Ages and of the Edo period, Nara
around Kōfuku-ji and Kōriyama below its castle, lie between today's lanes and use Kyoto's rules (kyoto/fabric.py).
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.kyoto import fabric as kyoto
from atlas.derivations.nara import grid

# How deep the houses along a street of the plan reach into the block, in metres.
DEEP = 17
# A street of the plan is drawn while at least this many houses stand beside it, and no longer than this year.
BESIDE, STREETS_UNTIL, LAID_OUT = 3, 1300, 740
LASTS = (60, 140)
# How far from a street of the plan its blocks' gardens and fields can begin, in metres.
YARD = 3.0


def _levels(entry: dict) -> tuple[np.ndarray, np.ndarray]:
    return np.array([place.year(y) for y, _ in entry["levels"]]), np.array([share for _, share in entry["levels"]], float)


def _sides(spec: dict) -> list[str]:
    return ["east", "west"] if spec["side"] == "both" else [spec["side"]]


def heijo(geography: dict, closed: BaseGeometry, seed: int = 710) -> list[Building]:
    """The wards of Heijō-kyō: mansions on whole blocks, and the houses of commoners along the streets."""
    rng = np.random.default_rng(seed)
    out: list[Building] = []
    found, seen = [], set()
    for entry in geography["heijo"]:
        years, shares = _levels(entry)
        quarter = Quarter(entry["name"], shapely.Polygon(), years, shares, entry.get("lot", 140))
        parts = []
        for spec in entry["blocks"]:
            if entry.get("style") == "palace":
                parts.append(grid.area(spec))
                seen |= {key for side in _sides(spec) for key, _ in grid.blocks(side, spec["rows"], spec["columns"])}
                continue
            for side in _sides(spec):
                for key, block in grid.blocks(side, spec["rows"], spec["columns"]):
                    if key in seen:
                        continue
                    seen.add(key)
                    if entry.get("style") == "precinct":
                        continue
                    if rng.random() < entry.get("mansions", 0):
                        out += kyoto.estate(quarter, block, rng)
                    else:
                        parts.append(block.difference(block.buffer(-DEEP, join_style="mitre")))
        quarter.area = shapely.union_all(parts) if parts else shapely.Polygon()
        found.append(quarter)
    for shape, start, end in precincts(geography):
        out += kyoto.walled(shape, start, end, rng)
    styles = {entry["name"]: entry.get("style", "itaya") for entry in geography["heijo"]}

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return kyoto.house(styles[quarter.name], shape, start, end, rng)

    return out + laid_out(found, closed, geography["gardens"], build, turns=(), rng=rng, lot=140, block=900, lasts=LASTS, ranks=kyoto.patchy(711))


def precincts(geography: dict) -> list[tuple[shapely.Polygon, int, int]]:
    """The ground of the temples on the plan, as one rectangle each, with their years."""
    out = []
    for entry in geography["heijo"]:
        if entry.get("style") != "precinct":
            continue
        blocks = [shape for spec in entry["blocks"] for side in _sides(spec) for _, shape in grid.blocks(side, spec["rows"], spec["columns"])]
        years, _ = _levels(entry)
        whole = grid.placed(shapely.box(*shapely.union_all([grid_shape(b) for b in blocks]).bounds))
        out.append((whole, int(years[0]), place.NOW if years[-1] >= 2000 else int(years[-1])))
    return out


def grid_shape(shape: BaseGeometry) -> BaseGeometry:
    """A shape on the city's plane in the plan's own metres."""
    x, y = shapely.get_coordinates(shape).T
    u, v = grid.to_plan(x, y)
    return shapely.Polygon(np.column_stack([u, v])) if shape.geom_type == "Polygon" else shapely.MultiPoint(np.column_stack([u, v]))


def yards(geography: dict) -> list[BaseGeometry]:
    """The blocks of the plan but for their streets: where no house stands, gardens and fields, not trodden ground. The
    palace's and the temples' blocks are left out."""
    kept = set()
    for entry in geography["heijo"]:
        if entry.get("style") in ("palace", "precinct"):
            continue
        for spec in entry["blocks"]:
            for side in _sides(spec):
                kept |= {key for key, _ in grid.blocks(side, spec["rows"], spec["columns"])}
    return [shape.buffer(-YARD, join_style="mitre") for key, shape in grid.every() if key in kept]


def streets(geography: dict, houses: list[Building]) -> list[dict]:
    """The streets of the plan, each piece for the years in which houses stood beside it. Where nobody lived they went
    back to the fields, whose banks kept their lines."""
    first = min(place.year(e["levels"][0][0]) for e in geography["heijo"])
    years = np.arange(first, STREETS_UNTIL)
    inner: set[tuple] = set()
    for entry in geography["heijo"]:
        if entry.get("style") in ("palace", "precinct"):
            for spec in entry["blocks"]:
                for side in _sides(spec):
                    inner |= {key for key, _ in grid.blocks(side, spec["rows"], spec["columns"])}
    pieces = [(street.line, street.width, DEEP) for street in grid.streets() if not all(key in inner for key in street.beside)]
    temples = shapely.union_all([shape.buffer(1) for shape, _, _ in precincts(geography)])
    early = [b for b in houses if b.start < STREETS_UNTIL and b.kind not in ("kayabuki", "farm") and not temples.contains(b.shape)]
    starts = np.clip(np.array([b.start for b in early]) - first, 0, len(years))
    ends = np.clip(np.array([b.end for b in early]) - first, 0, len(years))
    zones = [line.buffer(width / 2 + deep + 4, cap_style="flat") for line, width, deep in pieces]
    which, found = shapely.STRtree([b.shape for b in early]).query(zones, predicate="intersects")
    count = np.zeros((len(pieces), len(years) + 1), int)
    np.add.at(count, (which, starts[found]), 1)
    np.add.at(count, (which, ends[found]), -1)
    lived = kyoto._together(pieces, np.cumsum(count, axis=1)[:, :-1] >= BESIDE)
    groups: dict[tuple, list] = {}
    for (line, width, _), on in zip(pieces, lived, strict=True):
        if width >= grid.AVENUE:
            # The whole plan was laid out at once, and its avenues stood open until the court left.
            on = on | ((years < LAID_OUT) & (years >= first))
        on = kyoto._steady(on)
        for start, end in kyoto._runs(on, years):
            groups.setdefault((start, end, round(width, 1)), []).append(line)
    out = []
    for (start, end, width), lines in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(lines))):
            out.append({"from": start, "to": end, "width": width, "surface": "earth", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out


def kuni(geography: dict, closed: BaseGeometry, seed: int = 740) -> list[Building]:
    """Hand-drawn wards whose houses have their own style, such as Kuni-kyō's, laid out like the commoners' of Heijō-kyō.
    Kuni-kyō lasted five years, so a house stands for as few years as its ward was full, not for a lifetime."""
    from atlas.derivations.city.lots import lots
    from atlas.derivations.city.quarters import quarters

    rng = np.random.default_rng(seed)
    styles = {entry["name"]: entry.get("style", "itaya") for entry in geography["wards"]}
    out = []
    for quarter in quarters(geography["wards"], lot=140):
        pieces = list(lots(quarter.area.difference(closed), block=900, lot=quarter.lot, gap=5, rng=rng))
        for shape, rank in zip(pieces, kyoto.patchy(741)(quarter, pieces, rng), strict=True):
            out += [kyoto.house(styles[quarter.name], shape, start, end, rng) for start, end in quarter.spans(rank, rng) if end > start]
    return out
