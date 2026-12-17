"""The houses of Berlin before today's.

In the historic middle the State of Berlin's maps give the built blocks of 1650, 1690, 1750, 1800 and 1850, and the
buildings of 1945 with their damage (maps.py). Houses stand in rows along the edges of each block from the map that
first shows it built on, and the buildings of 1945 stand from the late 19th century, or earlier where the block is old.
Where the map of 1945 shows a building destroyed, it ends in the bombing of 1943 to 1945 and stands as a burned-out
shell until the rubble was cleared.

Outside the maps, the blocks of tenements of 1860 to 1918 come from the state's survey of the types of its blocks. Their
houses stand in rows around courts where no house of before 1945 stands today. They are reached from the middle
outwards, and end in the bombing where a house of the years after it stands, or where none does. Inside the Ringbahn,
land with no house in 1940 among built-up blocks gets tenements too: mostly blocks that the bombs ended and that became
parks, car parks or wider streets after the war. Towns and villages
have their own rows along their streets. That houses stood on these lines, and their years and heights, are estimates.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import shapely
import shapely.affinity
from affine import Affine
from rasterio.features import rasterize, shapes
from scipy import ndimage
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.berlin.maps import YEARS, Maps
from atlas.derivations.berlin.modern import DECADES, ESTATES, MIXED_OLD, NEW_FLATS, PUBLIC_LATER, REBUILT, ROWS_1950S, TENEMENTS, Blocks, House
from atlas.derivations.city import place
from atlas.derivations.city.buildings import FLAT, Building, clean, mansard, roofed
from atlas.derivations.city.lots import box_around, courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.london.fabric import rows
from atlas.importers.osm import Feature

# The years of the bombing, with the share of the houses it ended in each, and the years in which the rubble was cleared.
BOMBED, BOMB_SHARES, CLEARED = (1943, 1944, 1945), (0.2, 0.35, 0.45), (1946, 1958)
# Metres along the street and behind it of a lot in the maps' blocks, by the map that first shows them built on.
LOTS = {1650: (8.0, 13.0), 1690: (13.0, 14.0), 1750: (15.0, 15.0), 1800: (16.0, 15.0), 1850: (18.0, 16.0)}
# A house before the 18th century did not last: after this many years another stood on its lot.
LASTS = (70, 170)
# Lots of the tenements: metres along the street, and behind it around one or more courts.
TENEMENT = (19.0, 34.0)
# Blocks larger than this in square metres are cut into blocks of about this side, by streets this wide.
SPLIT = (14_000.0, 110.0, 14.0)
# Land inside the Ringbahn with no house in 1940 is filled where at least GAP_SHARE of the ground within GAP_REACH metres
# around it is built on, up to GAP_LARGEST square metres, on a grid of GAP_CELL metres. Houses build on the ground
# within GAP_NEAR metres of them.
GAP_SHARE, GAP_REACH, GAP_LARGEST, GAP_CELL, GAP_NEAR = 0.6, 60.0, 100_000.0, 10.0, 18.0
# Railways and their yards stay open this many metres either side of a track of today's or a disused one.
GAP_RAIL = 40.0
# Land that stays open: cemeteries, railways, allotments, woods and sports grounds, parks larger than OLD_PARK square
# metres, and the squares that the plan of 1862 laid out, whose names end in "platz".
KEEP_OPEN = {"cemetery", "grave_yard", "railway", "allotments", "forest", "wood", "pitch", "stadium", "sports_centre", "water"}
OLD_PARK = 50_000.0
# Half the width of the streets that cut a town into blocks.
STREETS = {"primary": 8, "secondary": 7, "tertiary": 6, "unclassified": 5, "residential": 5, "living_street": 4, "pedestrian": 4.5}
# The streets that a village's farms stand along take this much of each side, and its farms these metres of street.
VILLAGE_STREET, FARM = 7.0, (24.0, 36.0)


def _spans(start: int, end: int, rng: np.random.Generator) -> Iterator[tuple[int, int]]:
    """One house after another on a lot until `end`. Houses from the 18th century on last."""
    while end - start >= 8:
        last = end if start >= 1700 else min(end, start + int(rng.integers(*LASTS)))
        yield start, last
        start = last + int(rng.integers(0, 3))


def _old(shape: shapely.Polygon, start: int, end: int, central: bool, rng: np.random.Generator) -> Building:
    """A house of the town before the tenements."""
    seed = int(rng.integers(1, 32000))
    if start < 1450:
        return roofed(Building(shape, "timbered", rng.uniform(5, 7.5), start, end, seed=seed), 1.15)
    if start < 1680:
        return roofed(Building(shape, "timbered" if rng.random() < 0.6 else "plastered", rng.uniform(6.5, 10) if central else rng.uniform(5, 7.5), start, end, seed=seed), 1.0)
    if start < 1800:
        return roofed(Building(shape, "plastered", rng.uniform(9, 13) if central else rng.uniform(6, 9), start, end, seed=seed), 0.8)
    return roofed(Building(shape, "biedermeier", rng.uniform(11, 15) if central else rng.uniform(7, 11), start, end, seed=seed), 0.7)


def _tenement(shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator, height: tuple[float, float] = (16.5, 21.0)) -> Building:
    """A house of the years 1860 to 1918, five floors under a steep roof along the street and the courts."""
    # Before the 1860s the houses of the suburbs had three or four floors.
    early = start < 1862
    building = Building(shape, "biedermeier" if early else "gruenderzeit", rng.uniform(*height) * (0.72 if early else 1.0), start, end, seed=int(rng.integers(1, 32000)))
    building = mansard(building, 2.5, 3.6)
    if building.roof == FLAT:
        building = roofed(building, 0.7)
    building.height = max(building.height - building.rise * 0.9, 6)
    return building


def _bombed(rng: np.random.Generator) -> int:
    return int(rng.choice(BOMBED, p=BOMB_SHARES))


def in_window(maps: Maps, cores: list[dict], wall: BaseGeometry, closed: BaseGeometry, seed: int = 1650) -> list[Building]:
    """Rows of houses along the blocks of the maps of 1650 to 1850, each from the map that first shows its place built on."""
    rng = np.random.default_rng(seed)
    built = {year: prep(maps.built[year]) for year in YEARS}
    circles = [shapely.Point(place.spot(c["at"])).buffer(c["radius"]) for c in cores]
    core, walled, shut = prep(shapely.union_all(circles)), prep(wall), prep(closed)
    out: list[Building] = []
    eras = [year for year in YEARS if year in LOTS]
    for i, year in enumerate(eras):
        before = eras[i - 1] if i else None
        for block in place.polygons(maps.built[year]):
            for shape in rows(block, *LOTS[year], rng):
                at = shape.centroid
                if shut.contains(at) or not built[year].contains(at) or (before and any(built[y].contains(at) for y in eras[:i])):
                    continue
                if before is None:
                    reached = int(rng.integers(1190, 1237)) if core.contains(at) else int(rng.integers(1237, 1300)) if walled.contains(at) else int(rng.integers(1450, 1645))
                else:
                    reached = int(rng.integers(before + 1, year))
                # A later map that shows the place unbuilt ends what stood there.
                gone = next((y for y in YEARS if y > year and not built[y].contains(at)), None)
                last = int(rng.integers(YEARS[YEARS.index(gone) - 1], gone)) if gone else place.NOW
                central = walled.contains(at) or year > 1650
                out += [_old(shape, first, end, central, rng) for first, end in _spans(reached, last, rng)]
    return out


def _pieces(shape: shapely.Polygon, cell: float, rng: np.random.Generator) -> list[shapely.Polygon]:
    """A building of the map of 1945, which joins every house of a block, cut into houses along the lines of the
    rectangle around it."""
    if shape.area < cell * cell * 1.6:
        return [shape]
    corners = box_around(shape)
    turn = float(np.degrees(np.arctan2(*(corners[1] - corners[0])[::-1])))
    flat = shapely.affinity.rotate(shape, -turn, origin=(0, 0))
    west, south, east, north = flat.bounds
    out = []
    xs = np.concatenate([[west], np.cumsum(rng.uniform(0.75, 1.25, int((east - west) / cell) + 2)) * cell + west])
    ys = np.concatenate([[south], np.cumsum(rng.uniform(0.75, 1.25, int((north - south) / cell) + 2)) * cell + south])
    for x0, x1 in zip(xs, xs[1:], strict=False):
        for y0, y1 in zip(ys, ys[1:], strict=False):
            for piece in place.polygons(flat.intersection(shapely.box(x0, y0, x1, y1))):
                piece = clean(shapely.affinity.rotate(piece, turn, origin=(0, 0)), 0.5)
                if piece is not None and piece.area > 20:
                    out.append(piece)
    return out


def of_1945(maps: Maps, standing: list[House], closed: BaseGeometry, seed: int = 1945) -> tuple[list[Building], list[Building]]:
    """The buildings of the map of 1945 that no house of today stands for, and those that the bombs ended."""
    rng = np.random.default_rng(seed)
    shapes = np.array([h.shape for h in standing], dtype=object)
    starts = np.array([h.start for h in standing])
    tree = shapely.STRtree(shapes)
    built = {year: prep(maps.built[year]) for year in YEARS}
    shut = prep(closed)
    out, ended = [], []
    for destroyed, found in ((True, maps.destroyed), (False, maps.damaged)):
        for part in place.polygons(found):
            outline = clean(part, 0.6)
            if outline is None or outline.area < 25 or shut.contains(outline.representative_point()):
                continue
            near = tree.query(outline, predicate="intersects")
            shares = shapely.area(shapely.intersection(shapes[near], outline)) / np.maximum(shapely.area(shapes[near]), 1)
            # A house of before 1945 that stands today is the same house.
            old = near[(starts[near] < 1945) & (shares > 0.5)]
            if len(old):
                outline = outline.difference(shapely.union_all(shapes[old]).buffer(0.5))
            for piece in place.polygons(outline):
                for shape in _pieces(piece, 21.0, rng):
                    at = shape.representative_point()
                    first = next((year for year in YEARS if built[year].contains(at)), None)
                    if first is None or first <= 1850:
                        start = int(rng.integers(1855, 1911)) if rng.random() < 0.75 else int(rng.integers(min(max(first or 1750, 1700), 1840), 1850))
                    else:
                        start = int(rng.integers(YEARS[YEARS.index(first) - 1] + 1, first + 1))
                    later = near[starts[near] >= 1945]
                    taken = [int(starts[j]) for j in later if shapes[j].intersection(shape).area > 0.25 * shape.area]
                    end = _bombed(rng) if destroyed else min(taken) if taken else int(rng.integers(1950, 1973))
                    house = _tenement(shape, start, end, rng, (17.0, 21.5)) if start >= 1855 else roofed(
                        Building(shape, "biedermeier", rng.uniform(11, 15), start, end, seed=int(rng.integers(1, 32000))), 0.7)
                    out.append(house)
                    if destroyed:
                        ended.append(house)
    return out, ended


def ruins(ended: list[Building], seed: int = 1946) -> list[Building]:
    """Burned-out shells of the houses that the bombs and the battle ended, until the rubble was cleared."""
    rng = np.random.default_rng(seed)
    out = []
    for b in ended:
        if rng.random() > 0.65 or b.shape.area < 40:
            continue
        walls = b.shape.difference(b.shape.buffer(-rng.uniform(0.7, 1.1)))
        (x, y), turn = b.shape.centroid.coords[0], rng.uniform(0, np.pi)
        cuts = shapely.union_all([shapely.LineString([(x - 60 * np.cos(a), y - 60 * np.sin(a)), (x + 60 * np.cos(a), y + 60 * np.sin(a))]).buffer(rng.uniform(2, 6))
                                  for a in (turn, turn + rng.uniform(1.0, 2.1))])
        cleared = int(rng.integers(*CLEARED))
        top = b.height + b.rise * 0.5
        for piece in place.polygons(walls.difference(cuts)):
            if piece.area > 3 and rng.random() < 0.75:
                out.append(Building(piece, "ruin", top * rng.uniform(0.35, 0.9), b.end, cleared, seed=b.seed, paved=False))
    return out


def tenements(blocks: Blocks, ring: BaseGeometry, drawn: BaseGeometry, standing: list[House], closed: BaseGeometry,
              seed: int = 1871) -> tuple[list[Building], list[Building]]:
    """The tenements and the houses of 1860 to 1918 where no house of before 1945 stands today, and those of them that
    the bombs ended. Where the maps draw the city, the buildings of the map of 1945 stand for them."""
    rng = np.random.default_rng(seed)
    shapes = np.array([h.shape for h in standing], dtype=object)
    starts = np.array([h.start for h in standing])
    tree = shapely.STRtree(shapes)
    inner, shut, mapped = prep(ring), prep(closed), prep(drawn)
    old_kinds = TENEMENTS | REBUILT | MIXED_OLD | {29, 38}
    later_kinds = ESTATES | ROWS_1950S | NEW_FLATS | PUBLIC_LATER
    out, ended = [], []
    for block, kind, counts in zip(blocks.shapes, blocks.types.tolist(), blocks.counts, strict=True):
        if kind not in old_kinds and not (kind in later_kinds and inner.contains(block.representative_point())):
            continue
        if mapped.contains(block):
            continue
        middle = block.representative_point()
        away = float(np.hypot(middle.x, middle.y))
        base = int(np.clip(1835 + away / 1000 * 11 + rng.integers(-8, 9), 1845, 1914))
        if counts[0] > 0 and counts[1:3].sum() == 0:
            base = min(base, 1899)
        elif counts[0] == 0 and counts[1:3].sum() > 0:
            base = max(base, 1901)
        deep = TENEMENT[1] if kind in (1, 2) or kind in REBUILT or kind in later_kinds else 15.0
        for part in _split(block):
            for shape in rows(part, TENEMENT[0] * rng.uniform(0.85, 1.15), deep, rng):
                at = shape.centroid
                if shut.contains(at) or mapped.contains(at):
                    continue
                near = tree.query(shape, predicate="intersects")
                cover = shapely.area(shapely.intersection(shapes[near], shape)) if len(near) else np.zeros(0)
                old = near[(starts[near] < 1945) & (cover > 0.3 * shape.area)]
                if len(old):
                    continue
                touching = near[starts[near] < 1945]
                if len(touching):
                    shape = shape.difference(shapely.union_all(shapes[touching]).buffer(0.5))
                    if shape.geom_type != "Polygon" or shape.area < 60:
                        continue
                later = [int(starts[j]) for j, c in zip(near.tolist(), cover.tolist(), strict=True) if starts[j] >= 1945 and c > 0.2 * shape.area]
                first = min(later) if later else None
                start = int(np.clip(base + rng.integers(-3, 4), 1845, 1918))
                # Houses that a house of the years of rebuilding replaced, or that none replaced, mostly ended in the
                # bombing. Others came down for the new estates of the 1960s and 1970s.
                if first is None or first <= 1960 or (first <= 1985 and rng.random() < 0.5):
                    end, bombed = _bombed(rng), True
                    if first is None and kind in TENEMENTS and rng.random() < 0.35:
                        end, bombed = int(rng.integers(1960, 1986)), False
                else:
                    end, bombed = first - int(rng.integers(1, 3)), False
                if end - start < 8:
                    continue
                house = _tenement(courtyard(shape, 8.5) if deep > 20 else shape, start, end, rng)
                out.append(house)
                if bombed:
                    ended.append(house)
    return out, ended


def gaps(standing: list[Building], ring: BaseGeometry, features: list[Feature], closed: BaseGeometry) -> Blocks:
    """Land inside the Ringbahn with no house in 1940, among blocks that are mostly built on, as blocks of tenements
    between today's streets. Parks that were parks before the war, cemeteries, railways and the like stay open."""
    cells = int(2 * place.HALF / GAP_CELL)
    grid = dict(out_shape=(cells, cells), transform=Affine(GAP_CELL, 0, -place.HALF, 0, -GAP_CELL, place.HALF))
    then = [b.shape.buffer(GAP_NEAR, quad_segs=2) for b in standing if b.start <= 1940 < b.end]
    built = rasterize(then, **grid).astype(bool)
    kept = [closed]
    for f in features:
        if f.tags.get("railway") in ("rail", "disused", "abandoned", "light_rail") and f.shape.geom_type == "LineString":
            kept.append(place.plane(f.shape).buffer(GAP_RAIL, quad_segs=2))
        if not f.shape.geom_type.endswith("Polygon"):
            continue
        tags = f.tags
        kinds = {tags.get(k) for k in ("landuse", "leisure", "amenity", "natural")}
        name = tags.get("name", "")
        if kinds & KEEP_OPEN or ("park" in kinds and (name.lower().endswith("platz") or place.plane(f.shape).area > OLD_PARK)):
            kept.append(place.plane(f.shape))
    open_ = rasterize([k for k in kept if not k.is_empty], **grid).astype(bool)
    inside = rasterize([ring], **grid).astype(bool)
    candidates = ndimage.binary_opening(~built & ~open_ & inside, iterations=2)
    labels, _ = ndimage.label(candidates)
    gap = np.zeros_like(candidates)
    reach = int(GAP_REACH / GAP_CELL)
    for number, window in enumerate(ndimage.find_objects(labels), start=1):
        if window is None:
            continue
        rows, columns = window
        if (rows.stop - rows.start) * (columns.stop - columns.start) * GAP_CELL**2 > GAP_LARGEST * 4:
            continue
        around = (slice(max(rows.start - reach, 0), rows.stop + reach), slice(max(columns.start - reach, 0), columns.stop + reach))
        part = labels[around] == number
        if part.sum() * GAP_CELL**2 > GAP_LARGEST:
            continue
        band = ndimage.binary_dilation(part, iterations=reach) & ~part
        if built[around][band].mean() >= GAP_SHARE:
            gap[around] |= part
    area = shapely.union_all([shapely.geometry.shape(g) for g, v in shapes(gap.astype(np.uint8), mask=gap, transform=grid["transform"]) if v])
    found = [b for b in _blocks(features, area, closed) if b.area > 800]
    return Blocks(np.array(found, dtype=object), np.zeros((len(found), len(DECADES))), np.full(len(found), 2))


def _split(block: BaseGeometry) -> list[shapely.Polygon]:
    """A block of today as the blocks of the tenements' time. The estates after the war joined several blocks into one
    and took away the streets between them, so a large block is cut by streets on a grid along its sides."""
    out = []
    for part in place.polygons(block):
        if part.area < SPLIT[0]:
            out.append(part)
            continue
        corners = box_around(part)
        along, across = corners[1] - corners[0], corners[3] - corners[0]
        cuts = []
        for side, other in ((along, across), (across, along)):
            length = float(np.hypot(*side))
            pieces = max(1, round(length / SPLIT[1]))
            for i in range(1, pieces):
                at = corners[0] + side * i / pieces
                cuts.append(shapely.LineString([at - other * 0.1, at + other * 1.1]).buffer(SPLIT[2] / 2, cap_style="flat"))
        rest = part.difference(shapely.union_all(cuts)) if cuts else part
        out += [p for p in place.polygons(rest) if p.area > 400]
    return out


def _blocks(features: list[Feature], area: BaseGeometry, closed: BaseGeometry) -> list[shapely.Polygon]:
    """The land between today's streets inside an area."""
    strips = []
    for f in features:
        half = STREETS.get(f.tags.get("highway", ""))
        if half is None or f.shape.geom_type != "LineString" or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape)
        if line.distance(area) < 60:
            strips.append(line.buffer(half, quad_segs=2))
    return [p for p in place.polygons(area.difference(shapely.union_all([closed, *strips]))) if p.area > 150]


def towns(entries: list[dict], features: list[Feature], closed: BaseGeometry, seed: int = 1232) -> list[Building]:
    """The old towns outside the maps, in rows along today's streets from the year the town began."""
    rng = np.random.default_rng(seed)
    out: list[Building] = []
    for entry in entries:
        first = place.year(entry["from"])
        for block in _blocks(features, place.area(entry["area"]), closed):
            for shape in rows(block, 9.0, 13.0, rng):
                start = first + int(rng.integers(0, 90))
                out += [_old(shape, a, b, False, rng) for a, b in _spans(start, place.NOW, rng)]
    return out


def _side_lots(line: shapely.LineString, rng: np.random.Generator) -> Iterator[tuple[shapely.Point, np.ndarray]]:
    """Places of farms along a street, on both sides, with the direction away from it."""
    at = rng.uniform(4, 12)
    while at < line.length - 8:
        p, q = line.interpolate(at), line.interpolate(min(at + 2, line.length))
        along = np.array([q.x - p.x, q.y - p.y])
        along /= max(np.hypot(*along), 1e-6)
        for side in (1, -1):
            yield p, np.array([-along[1], along[0]]) * side
        at += rng.uniform(*FARM)


def _farm(front: np.ndarray, out: np.ndarray, rng: np.random.Generator) -> list[shapely.Polygon]:
    """A farmstead: the house along the street, a barn across the back of the yard and a stable along one side."""
    along = np.array([out[1], -out[0]])

    def box(centre: np.ndarray, length: float, depth: float, axis: np.ndarray) -> shapely.Polygon:
        across = np.array([-axis[1], axis[0]])
        corners = [centre + axis * length / 2 * a + across * depth / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return shapely.geometry.polygon.orient(shapely.Polygon(corners))

    house = box(front + out * (VILLAGE_STREET + 5), rng.uniform(12, 16), rng.uniform(8, 9.5), along)
    barn = box(front + out * (VILLAGE_STREET + rng.uniform(32, 40)), rng.uniform(18, 24), rng.uniform(9, 11), along)
    side = rng.choice([-1, 1])
    stable = box(front + out * (VILLAGE_STREET + 20) + along * side * rng.uniform(7, 9), rng.uniform(12, 16), rng.uniform(5.5, 7), out)
    return [house, barn, stable] if rng.random() < 0.8 else [house, barn]


def villages(entries: list[dict], features: list[Feature], closed: BaseGeometry, seed: int = 1375) -> list[Building]:
    """Farms along the streets of the villages, from the years they were founded."""
    rng = np.random.default_rng(seed)
    byid = {f.id: f for f in features if f.shape.geom_type.endswith("Polygon")}
    lines: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(f.shape)
    shut = prep(closed)
    out: list[Building] = []
    for entry in entries:
        middle = place.plane(byid[entry["church"]].shape).centroid if "church" in entry else shapely.Point(place.spot(entry["at"]))
        reach = entry.get("reach", 450)
        streets = [place.plane(s) for name in entry["streets"] for s in lines.get(name, [])]
        streets = shapely.line_merge(shapely.union_all([s for s in streets if s.distance(middle) < reach]).intersection(middle.buffer(reach)))
        if streets.is_empty:
            raise ValueError(f"no street of {entry['name']} near its church")
        # The green between the two streets of a village, where the church stands but no farm.
        green = prep(shapely.union_all([p.buffer(4) for p in shapely.get_parts(shapely.polygonize([shapely.node(streets)])) if p.area < 80_000]))
        placed: list[shapely.Polygon] = []
        first = place.year(entry["from"])
        church = middle.buffer(22)
        for line in shapely.get_parts(shapely.line_merge(streets)):
            line = line.simplify(3)
            for front, away in _side_lots(line, rng):
                spot = shapely.Point(front.x + away[0] * 20, front.y + away[1] * 20)
                if green.contains(spot) or shut.contains(spot) or church.contains(spot):
                    continue
                farm = _farm(np.array(front.coords[0]), away, rng)
                if any(p.intersects(f) for f in farm for p in placed[-40:]) or shapely.union_all(farm).distance(streets) < VILLAGE_STREET - 1:
                    continue
                placed += farm
                start = first + int(rng.integers(-5, 40))
                for a, b in _spans(start, place.NOW, rng):
                    kind = "timbered" if a < 1750 else "plastered"
                    for i, shape in enumerate(farm):
                        height = rng.uniform(4, 5.5) if i == 0 else rng.uniform(5, 7.5) if i == 1 else rng.uniform(3.2, 4.2)
                        out.append(roofed(Building(shape, kind if i == 0 else "farm", height, a, b, seed=int(rng.integers(1, 32000)), paved=False), 1.0 if a < 1750 else 0.8))
    return out


def early(entries: list[dict], closed: BaseGeometry, seed: int = 750) -> list[Building]:
    """Settlements before the towns, laid out by rule on their ground: villages of the Bronze and Iron Ages and the
    Slavic castles and their settlements."""
    found = []
    for entry in entries:
        shape = shapely.Point(place.spot(entry["at"])).buffer(entry["radius"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        found.append(Quarter(entry["name"], shape, years, np.array([s for _, s in entry["levels"]], float), 520))
    return laid_out(found, closed, [], _early, turns=(), rng=np.random.default_rng(seed), lot=520, lasts=(60, 160))


def _early(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    pieces = list(halves(shape, shape.area * 0.3, 0.0, rng))
    house = shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape
    if start < 1150:
        return roofed(Building(house, "hut", rng.uniform(2.6, 3.8), start, end, seed=int(rng.integers(1, 32000)), paved=False), 0.8)
    return roofed(Building(house, "timbered", rng.uniform(4, 6), start, end, seed=int(rng.integers(1, 32000)), paved=False), 1.0)
