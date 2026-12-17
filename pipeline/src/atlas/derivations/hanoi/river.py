"""The Red River, its dikes, and the lakes and ponds of Hanoi in every age.

Today's river and lakes are OpenStreetMap's. Before the sand built out between the right-bank dike and the water, the
river ran closer to the town: content/hanoi/geography.yaml says how far outside the dike its bank lay in each age, and
which sandbanks stood in it. The lakes that were dug or filled, and the old course of the Tô Lịch, are drawn by hand.
The ponds that the growing city filled are placed by rule in the low ground it built on, so each of them is an estimate.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.river import channel, rough
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.importers.osm import Feature

# Smaller water of today is pools and tanks, which would show as specks.
SMALLEST = 400
# The river's arms are larger than this, in square metres. Smaller water of its kind is a stream or a canal.
ARM = 200_000
# The years until which the water is drawn anew. Each pond, lake and moat that comes or goes does so at one of them;
# a moat dug in 621 needs 620, or it is water in every year before the first age.
AGES = (620, 766, 1009, 1013, 1427, 1619, 1804, 1888, 1895, 1899, 1924, 1945, 1959, 1974, 1985, 1995, 2004, 2011, 2018)


def today(features: list[Feature], inland: list[shapely.Polygon]) -> tuple[BaseGeometry, BaseGeometry]:
    """The Red River and the Đuống, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")]
    river = shapely.union_all(rivers).intersection(window).buffer(3).buffer(-3)
    river = shapely.union_all([p for p in place.polygons(river) if p.area > ARM])
    return river, shapely.union_all([river, *(p for p in inland if p.area > SMALLEST)])


def dike(entry: dict) -> shapely.LineString:
    """A dike as one line through its pieces, in the order they are written."""
    return shapely.LineString([place.spot(p) for piece in entry["pieces"] for p in piece])


def dikes(geography: dict) -> list[dict]:
    """The dikes as banks of earth, one for each phase of their raising."""
    out = []
    for entry in geography["dikes"]:
        line, first = dike(entry), place.year(entry["from"])
        for start, end, height, width in geography["dike_phases"]:
            start, end = max(place.year(start), first), place.year(end)
            if end > start:
                out.append({"name": entry["name"], "from": start, "to": end, "width": width, "height": height, "surface": "bank", "lines": [line]})
    return out


def _toward(line: shapely.LineString, river: BaseGeometry, by: float) -> shapely.LineString:
    """The line moved `by` metres towards the river."""
    side = 1 if shapely.distance(line.offset_curve(60), river) < shapely.distance(line.offset_curve(-60), river) else -1
    return line.offset_curve(side * by, join_style="round")


def banks(geography: dict, river: BaseGeometry) -> list[tuple[int, BaseGeometry]]:
    """The whole river until each age's year: today's, and the water between the bank of the age and today's river."""
    entry = geography["river"]
    line = dike(geography["dikes"][0])
    south, north = (place.spot([lat, place.here().lon])[1] for lat in entry["between"])
    reach = shapely.box(-place.HALF, south, place.HALF, north)
    out = []
    for age in entry["ages"]:
        edge, far = _toward(line, river, age["from_dike"]), _toward(line, river, 3000)
        band = shapely.make_valid(shapely.Polygon([*edge.coords, *far.coords[::-1]]))
        # Up to today's river, and not beyond it.
        added = band.intersection(reach).intersection(river.buffer(1200)).difference(river.buffer(-5))
        water = shapely.union_all([rough(added, 25, 400), river])
        bars = shapely.union_all([rough(place.area(points), 20, 300) for points in age.get("bars", [])])
        out.append((place.year(age["until"]), water.difference(bars).buffer(2).buffer(-2)))
    return out


@dataclass
class Lake:
    shape: BaseGeometry
    start: int
    end: int


def lakes(features: list[Feature], geography: dict) -> list[Lake]:
    """Every lake and pond of today with the years it held water, and those that are gone."""
    entry = geography["waters"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    by_id = {f.id: f for f in features if f.tags.get("natural") == "water" and f.shape.geom_type.endswith("Polygon")
             and f.tags.get("water") not in ("river", "pool", "fountain", "wastewater", "basin")}
    named: dict[str, int] = {}
    for made in entry["made"]:
        if missing := [i for i in made["osm"] if i not in by_id]:
            raise ValueError(f"OpenStreetMap has no lake {', '.join(missing)}")
        named |= {i: place.year(made["from"]) for i in made["osm"]}
    areas = [(place.area(a["area"]), place.year(a["from"])) for a in entry["made_in"]]
    out = []
    for f in by_id.values():
        shape = shapely.make_valid(place.plane(f.shape)).intersection(window)
        if shape.area < SMALLEST:
            continue
        start = named.get(f.id)
        if start is None:
            at = shape.representative_point()
            start = max((year for area, year in areas if area.contains(at)), default=place.here().first)
        out.append(Lake(shape, start, place.NOW))
    walls = {w["name"]: w for w in geography["walls"]}
    for gone in entry["gone"]:
        if "line" in gone:
            shape = channel([[*p, gone["width"]] for p in gone["line"]])
        elif "around" in gone:
            inside = place.area(walls[gone["around"]]["points"])
            shape = inside.buffer(gone["out"] + gone["width"], join_style="mitre").difference(inside.buffer(gone["out"], join_style="mitre"))
        else:
            shape = rough(natural(place.area(gone["area"]), gone["name"]), 4, 80)
        out.append(Lake(shape, place.year(gone["from"]), place.year(gone["to"])))
    out += [Lake(moat(wall), place.year(wall["from"]), place.year(wall["to"])) for wall in geography["walls"] if "moat" in wall]
    return out


def moat(wall: dict) -> BaseGeometry:
    """The water outside a wall, `moat` metres wide, a metre beyond its foot. Outside is the side whose line is longer."""
    line = place.line(wall["points"])
    off = wall["width"] / 2 + 1 + wall["moat"] / 2
    side = max((line.offset_curve(sign * off) for sign in (1, -1)), key=lambda s: s.length)
    return side.buffer(wall["moat"] / 2, cap_style="flat")


# Waves along a natural shore: their lengths as shares of the lake's size, and their weights.
WAVES = ((0.9, 1.0), (0.42, 0.6), (0.19, 0.35))


def natural(shape: BaseGeometry, name: str, wiggle: float = 0.07, radius: float = 0.12) -> BaseGeometry:
    """A lake drawn as a few points, with a natural shore: moved in and out in smooth waves by up to `wiggle` of its
    size, and its corners rounded by `radius` of its size. The waves close on themselves around the shore."""
    size = shape.area**0.5
    ring = np.array(shapely.segmentize(shape.exterior, size / 30).coords)[:-1]
    steps = np.hypot(*(np.roll(ring, -1, axis=0) - ring).T)
    along, around = np.concatenate([[0.0], np.cumsum(steps)[:-1]]), float(steps.sum())
    tangent = np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0)
    normal = np.column_stack([tangent[:, 1], -tangent[:, 0]]) / np.maximum(np.hypot(*tangent.T), 1e-6)[:, None]
    rng = np.random.default_rng(sum(map(ord, name)))
    waves = sum(w * np.sin(2 * np.pi * max(1, round(around / (share * size))) * along / around + rng.uniform(0, 2 * np.pi)) for share, w in WAVES)
    moved = shapely.make_valid(shapely.Polygon(ring + normal * (waves / sum(w for _, w in WAVES) * wiggle * size)[:, None]))
    r = radius * size
    rounded = moved.buffer(r).buffer(-2 * r).buffer(r)
    return max(place.polygons(rounded), key=lambda p: p.area)


def ponds(heights: ground.Ground, reached, avoid: BaseGeometry, seed: int = 1890, count: int = 700) -> list[Lake]:
    """Ponds in the low ground of the fields, filled once the city built over them.

    `reached` gives for places the year from which today's houses stand there, or NaN where none do. Ponds lie where the
    ground is lower than around it, as old maps show the land strewn with them, and end a few years before the houses.
    """
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-place.HALF * 0.95, place.HALF * 0.95, (2, count * 8))
    around = np.mean([heights.at(x + dx, y + dy) for dx, dy in ((160, 0), (-160, 0), (0, 160), (0, -160))], axis=0)
    low = heights.at(x, y) - around
    years = reached(x, y)
    keep = (~np.isnan(years)) & (years > 1900) & (low < -0.15) & ~shapely.contains_xy(avoid, x, y)
    order = np.argsort(low[keep] + rng.normal(0, 0.35, int(keep.sum())))[:count]
    out = []
    turns = np.linspace(0, 2 * np.pi, 11, endpoint=False)
    for i in np.flatnonzero(keep)[order]:
        size = float(np.exp(rng.normal(np.log(30), 0.45)))
        reach = size * rng.uniform(0.6, 1.1, len(turns))
        blob = shapely.Polygon(np.column_stack([np.cos(turns) * reach * rng.uniform(1.0, 1.8), np.sin(turns) * reach]))
        blob = shapely.affinity.translate(shapely.affinity.rotate(blob.buffer(size * 0.2).buffer(-size * 0.2), rng.uniform(0, 180), origin=(0, 0)), x[i], y[i])
        out.append(Lake(blob, place.here().first, int(years[i]) - int(rng.integers(1, 6))))
    return out


def waters(river: BaseGeometry, whole: BaseGeometry, river_ages: list[tuple[int, BaseGeometry]], every: list[Lake]) -> Waters:
    """Today's water, and all water until each of AGES."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    out = []
    for until in AGES:
        course = next((shape for end, shape in river_ages if until <= end), river)
        here = [lake.shape for lake in every if lake.start <= until < lake.end]
        out.append((until, shapely.union_all([course, *here]).intersection(window)))
    return Waters(whole, out)


def relief(surface: ground.Ground, bare: ground.Ground, river: BaseGeometry, lakes: BaseGeometry) -> ground.Ground:
    """The bare ground with the rivers and the lakes of today below their banks.

    terrain.bare is given no water, as it would put it at the level of the sea. The river falls evenly downstream, at
    the height the model of heights measured on it, and the lakes lie a metre and a half below the ground around them.
    """
    grids = []
    for raw, grid, half in ((surface.all, bare.all, place.HALF), (surface.inner, bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        flowing = shapely.contains_xy(river, x.ravel(), y.ravel()).reshape(x.shape)
        still = shapely.contains_xy(lakes, x.ravel(), y.ravel()).reshape(x.shape) & ~flowing
        out = np.where(still, grid - 1.5, grid)
        if flowing.any():
            plane, *_ = np.linalg.lstsq(np.column_stack([x[flowing], y[flowing], np.ones(int(flowing.sum()))]), raw[flowing], rcond=None)
            level = plane[0] * x + plane[1] * y + plane[2]
            out[flowing] = np.minimum(level[flowing], grid[flowing] - 2.0)
        grids.append(out)
    return ground.Ground(*grids)
