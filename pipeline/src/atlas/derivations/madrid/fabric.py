"""The houses of Madrid before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Lots lie between today's streets, since the streets of the old town keep the lines of the medieval and the 17th-century
ones, except where streets such as the Gran Vía were cut through later. Mayrit's houses were of rammed earth and stone
around a yard; the Christian town's of brick, rammed earth and timber; the court's city of plastered brick with tiled
roofs, low at first, as the law that lodged courtiers in houses of two floors made owners build one, and higher from the
18th century. A house of today that came long after the city reached its place had one before it (`before`). Around the
city stand villages of adobe and farms.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.city.lots import Growth, courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.madrid.modern import House
from atlas.importers.osm import Feature

# The conquest, the court's coming, the Bourbons' rebuilding, and the 19th century: houses changed with each.
TURNS = (1085, 1561, 1720, 1860)
LANES = {"residential", "living_street", "pedestrian", "unclassified", "tertiary", "secondary", "primary", "footway", "steps", "service"}
TILES = 0.55
# Today's houses that came more than this many years after the city reached their place had one before them.
GAP = 35
# Houses in the war's front line were ruined from 1936 to 1939, and stood as ruins until they were cleared.
WAR = (1936, 1939)


def lanes(features: list[Feature], towns: BaseGeometry, opened: BaseGeometry) -> BaseGeometry:
    """Today's streets inside the towns, as ground without houses, but not those cut through later."""
    shapely.prepare(towns)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in LANES and not f.tags.get("tunnel")]
    ground = shapely.union_all([line.buffer(3.5 if line.length > 300 else 2.3, cap_style="flat", quad_segs=2) for line in lines if towns.intersects(line)])
    return ground.difference(opened)


def opened(geography: dict) -> list[tuple[int, BaseGeometry]]:
    """The streets that were cut through old houses: the year and their ground."""
    return [(place.year(s["year"]), place.line(s["points"]).buffer(s["width"] / 2, cap_style="flat")) for s in geography["opened"]]


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    seed, throw = int(rng.integers(1, 32000)), rng.random()
    if start < 1085:
        # Houses of rammed earth and stone around a small yard.
        body = courtyard(shape, rng.uniform(3.5, 5)) if throw < 0.6 else _smaller(shape, rng)
        return roofed(Building(body, "courtyard", rng.uniform(3.4, 5.0), start, end, seed=seed), 0.45)
    if start < 1561:
        # Brick, rammed earth and timber, one or two floors, often with a yard or an orchard behind.
        tall = rng.uniform(4.5, 7.5) if style == "villa" else rng.uniform(3.6, 6.5)
        return roofed(Building(_smaller(shape, rng) if style == "arrabal" or throw < 0.4 else shape, "medieval", tall, start, end, seed=seed), TILES)
    if start < 1720:
        # The court's city, with many low houses of one floor towards the street.
        low = throw < (0.45 if style == "corte" else 0.3)
        tall = rng.uniform(4.5, 6.5) if low else rng.uniform(7.5, 11)
        body = courtyard(shape, rng.uniform(5, 7)) if not low and rng.random() < 0.5 else shape
        return roofed(Building(body, "plastered" if rng.random() < 0.65 else "courtyard", tall, start, end, seed=seed), TILES)
    if start < 1860:
        tall = rng.uniform(9, 14)
        return roofed(Building(courtyard(shape, rng.uniform(5.5, 7.5)) if throw < 0.6 else shape, "plastered", tall, start, end, seed=seed), TILES)
    tall = rng.uniform(14, 20)
    return roofed(Building(courtyard(shape, rng.uniform(6, 8)) if throw < 0.6 else shape, "umbertine" if rng.random() < 0.7 else "plastered", tall, start, end, seed=seed), 0.45)


def _smaller(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with a yard or a garden behind it."""
    pieces = list(halves(shape, shape.area * rng.uniform(0.5, 0.75), 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, cut: BaseGeometry, seed: int = 1561) -> list[Building]:
    """Every quarter of the geography. `closed` is ground without houses in every age, and `cut` the streets opened later."""
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=320)
    closed = shapely.union_all([closed, lanes(features, shapely.union_all([q.area for q in found]), cut)])

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        return house(styles[quarter.name], shape, start, end, rng)

    made = laid_out(found, closed, geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed), lot=320, block=2400, lasts=(140, 320),
                    ranks=outward(geography, found))
    return [b for b in made if b.end - b.start >= 4]


def outward(geography: dict, found: list[Quarter]):
    """The order in which a quarter's lots fill: the suburbs and the city of the court grow outwards from the older town and
    along the roads out of it, so that their edge is ragged and their outer lots fill last; patches of gardens and empty
    lots stay among them. `outward` in a town of the geography says how strongly, 0.65 if not given. The first quarter, the
    citadel, fills at random."""
    roads = shapely.union_all([place.line(s["points"]) for s in geography["streets"] if place.year(s["from"]) < 1600]).buffer(30)
    shapely.prepare(roads)
    inner = {}
    weight = {t["name"]: t.get("outward", 0.65) for t in geography.get("towns", [])}
    before = shapely.Polygon()
    for quarter in found:
        inner[quarter.name] = before
        before = before.union(quarter.area)
    field = Field(np.random.default_rng(1625))

    def ranks(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        chance = rng.random(len(pieces))
        if inner[quarter.name].is_empty or not pieces:
            return chance
        at = shapely.points([p.representative_point().coords[0] for p in pieces])
        outside = shapely.union_all([p.exterior for p in place.polygons(quarter.area.union(inner[quarter.name]))])
        near = shapely.distance(at, inner[quarter.name])
        far = shapely.distance(at, outside)
        out = near / np.maximum(near + far, 1.0)
        out = np.where(shapely.contains(roads, at), out * 0.3, out)
        xy = shapely.get_coordinates(at)
        share = weight.get(quarter.name, 0.65)
        return np.clip((1 - share) * chance + share * out + 0.25 * (field(xy) - 0.5), 0.0, 0.999)

    return ranks


class Field:
    """A smooth random field between 0 and 1, with patches of about 150 metres."""

    def __init__(self, rng: np.random.Generator, waves: int = 8, size: float = 150.0):
        self.turns = rng.uniform(0, np.pi, waves)
        self.lengths = size * rng.uniform(0.7, 1.6, waves)
        self.shifts = rng.uniform(0, 2 * np.pi, waves)

    def __call__(self, xy: np.ndarray) -> np.ndarray:
        along = xy[:, :1] * np.cos(self.turns) + xy[:, 1:2] * np.sin(self.turns)
        return 0.5 + 0.5 * np.sin(2 * np.pi * along / self.lengths + self.shifts).sum(axis=1) / np.sqrt(len(self.turns) * 2)


def until(old: list[Building], new: list[Building], cuts: list[tuple[int, BaseGeometry]], seed: int = 1910) -> list[Building]:
    """End each old house when a house of today takes a good part of its ground, or when a street was cut through it.
    Where neither happened, it ends when the houses of today around it were built."""
    rng = np.random.default_rng(seed)
    shapes, starts = np.array([b.shape for b in new], dtype=object), np.array([b.start for b in new])
    mine = np.array([b.shape for b in old], dtype=object)
    a, b = shapely.STRtree(shapes).query(mine, predicate="intersects")
    share = shapely.area(shapely.intersection(mine[a], shapes[b])) / shapely.area(mine[a])
    ends = np.full(len(old), place.NOW)
    strong = share > 0.22
    np.minimum.at(ends, a[strong], starts[b[strong]])
    if cuts:
        tree = shapely.STRtree([shape for _, shape in cuts])
        for i, j in tree.query(shapely.centroid(mine), predicate="within").T.tolist():
            ends[i] = min(ends[i], cuts[j][0] + int(rng.integers(0, 4)))
    left = np.flatnonzero(ends == place.NOW)
    if len(left):
        near = cKDTree(shapely.get_coordinates(shapely.centroid(shapes)))
        _, beside = near.query(shapely.get_coordinates(shapely.centroid(mine[left])), k=4)
        ends[left] = np.sort(starts[beside], axis=1)[:, 1]
    out = []
    for building, end in zip(old, ends.tolist(), strict=True):
        building.end = min(building.end, end)
        if building.end - building.start >= 4:
            out.append(building)
    return out


def before(found: list[House], growth: Growth, front: BaseGeometry, town: BaseGeometry | None = None, seed: int = 1870) -> list[Building]:
    """The houses that stood where a house of today stands, outside the old town, from the time the city reached the place:
    houses of the Ensanche with four or five floors, and low houses and workshops in the suburbs. In the front line of the
    war they end in ruins. `town` is the old town, whose houses are laid out by rule; outside it, nobody built much
    before 1850."""
    rng = np.random.default_rng(seed)
    shapely.prepare(front)
    if town is not None:
        shapely.prepare(town)
    out = []
    for house_ in found:
        at = house_.shape.centroid
        reached = growth.year(at)
        if reached is None or (town.contains(at) if town is not None else reached < 1840):
            continue
        reached = max(reached, 1850)
        if house_.start - reached < GAP:
            continue
        if house_.tags.get("building") in ("industrial", "warehouse", "garage", "hangar"):
            continue
        start = reached + int(rng.integers(0, 12))
        end = house_.start - int(rng.integers(0, 3))
        ruined = shapely.contains(front, at) and WAR[0] < end and start < WAR[0]
        if ruined:
            end = WAR[0] + int(rng.integers(0, 3))
        if end - start < 15:
            continue
        seed_ = int(rng.integers(1, 32000))
        ensanche = reached < 1905 and house_.floors >= 4
        for part in place.polygons(house_.shape):
            outline = clean(part, 0.5)
            if outline is None or outline.area < 30:
                continue
            if ensanche:
                building = roofed(Building(outline, "umbertine" if rng.random() < 0.7 else "plastered", rng.uniform(15, 19), start, end, seed=seed_), 0.45)
            else:
                body = _smaller(outline, rng) if outline.area > 120 else outline
                building = roofed(Building(body, "plastered" if rng.random() < 0.6 else "courtyard", rng.uniform(4, 7.5), start, end, seed=seed_), TILES)
            out.append(building)
            if ruined and house_.start > end + 1:
                out.extend(ruins(building, end, house_.start, rng))
    return out


def ruins(b: Building, start: int, end: int, rng: np.random.Generator) -> list[Building]:
    """Broken walls of a house that the shelling ruined, until the ground was cleared."""
    inside = b.shape.buffer(-rng.uniform(1.0, 1.5))
    walls = b.shape.difference(inside)
    (x, y), turn = b.shape.centroid.coords[0], rng.uniform(0, np.pi)
    cuts = shapely.union_all([shapely.LineString([(x - 60 * np.cos(a), y - 60 * np.sin(a)), (x + 60 * np.cos(a), y + 60 * np.sin(a))]).buffer(rng.uniform(1.5, 4))
                              for a in (turn, turn + rng.uniform(1.0, 2.1))])
    clear = min(end, start + int(rng.integers(4, 14)))
    out = []
    for piece in shapely.get_parts(walls.difference(cuts)):
        if piece.geom_type == "Polygon" and piece.area > 2 and rng.random() < 0.7:
            out.append(Building(shapely.geometry.polygon.orient(piece), "ruin", b.height * rng.uniform(0.3, 0.75), start, clear, seed=b.seed, paved=False))
    # The fallen floors and roof lie as a low heap inside, so that a ruined block reads as rubble from above. The heap takes
    # the pale earth and plaster colours of the adobe style, as the ruins' own flat tops are overgrown.
    for piece in place.polygons(inside.buffer(-0.5)):
        if piece.area > 6:
            out.append(Building(shapely.geometry.polygon.orient(piece), "adobe", rng.uniform(1.2, 2.6), start, clear, seed=b.seed, paved=False))
    return out


def villages(entries: list[dict], centres: np.ndarray, closed: BaseGeometry, seed: int = 1200) -> list[Building]:
    """The villages around the city until it swallowed them: houses of adobe and rammed earth, whitewashed or bare, with
    yards and corrals. `centres` are places of today's oldest houses, where the old middle of a village lies."""
    from atlas.derivations.paris.fabric import _patch

    rng, tree = np.random.default_rng(seed), cKDTree(centres)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        near = tree.query_ball_point([x, y], 450)
        if len(near) > 5:
            spots = centres[near]
            crowd = [len(tree.query_ball_point(s, 120)) for s in spots]
            x, y = spots[int(np.argmax(crowd))]
        r = entry["radius"]
        years = np.array([place.year(v) for v, _ in entry["levels"]])
        shares = np.array([v for _, v in entry["levels"]], float)
        middle, whole = (_patch(x, y, r * part, rng) for part in (0.6, 1.05))
        for share, shape in ((1.0, middle), (0.45, whole.difference(middle))):
            found.append(Quarter(entry["name"], shape, years, shares * share, 420))

    def build(_, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        throw = rng.random()
        body = courtyard(shape, rng.uniform(4, 5.5)) if throw < 0.35 else _smaller(shape, rng)
        kind = "adobe" if start < 1850 and throw > 0.5 else "courtyard"
        return roofed(Building(body, kind, rng.uniform(3.4, 6.0), start, end, seed=int(rng.integers(1, 32000)), paved=start > 1850), TILES)

    return laid_out(found, closed, [], build, turns=(1561, 1850), rng=rng, lot=420, lasts=(100, 240))


def front(geography: dict) -> BaseGeometry:
    return shapely.union_all([place.area(points) for points in geography.get("front", [])])


def farms(water: BaseGeometry, near: BaseGeometry, seed: int = 1300) -> list[Building]:
    """Roman villas' farmsteads and, later, the farms of the villages and the country houses of the court, scattered over
    the land around the city."""
    from atlas.derivations.city.quarters import farms as scattered

    ages = (((1, 100, 300, 450), 25, (16, 30)), ((1250, 1600, 1800, 1960), 110, (12, 24)))
    return scattered(water, near, ages, seed=seed)


def thinned(houses: list[Building], area: BaseGeometry) -> list[Building]:
    """Houses outside an area, such as a royal precinct."""
    inside = prep(area)
    return [b for b in houses if not inside.contains(b.shape.centroid)]
