"""The houses of Nanjing before today's, of which nobody knows each, so they are estimates (city/quarters.py).

They are built as Xi'an's are (xian/fabric.py). Beiyinyangying is a village of huts on its mound, as Banpo is. The
towns before the Ming have courts of rammed earth and timber, and the palaces of Jiankang and of the Ming their halls
around courts. Since the Ming the houses of the lanes are of grey brick, and the villas of the Republic stand along
Yihe Road, as those of Beijing's legations do (beijing/fabric.py).

A quarter that was not full had its houses along its streets and rivers, in patches, and fewer towards the outer edge
of the town, so those lots fill first and the others last (`Order`). Inside the Ming walls the houses crowded the south
around the Qinhuai and thinned out towards the north, which held fields and ponds until the 20th century (`core` in the
geography). The hills stayed open.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from affine import Affine
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing import fabric as beijing
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter, laid_out
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import even
from atlas.derivations.xian import fabric as xian
from atlas.importers.osm import Feature

# The fall of Jiankang to the Sui, the Ming walls, the end of the Taiping war, and the 1950s: houses changed with each.
TURNS = (589, 1368, 1864, 1955)
LASTS = xian.LASTS
# Today's main streets and rivers, which mostly follow the old ones. The many lanes of today would be near every lot.
ROADS = {"trunk", "primary", "secondary", "tertiary"}
STREAMS = {"river", "canal", "stream"}
# Metres of a cell of the grids that measure how far a lot lies from the streets, the edge of its town and the core.
CELL = 10.0
# Beyond these distances in metres a lot counts as far from a street, from the edge of its town and from the core.
FAR_STREET, FAR_EDGE, FAR_CORE = 250.0, 300.0, 6000.0
# Metres across a patch of houses or of gardens and empty lots.
PATCH = 260.0
# How much a lot's distance from a street, its nearness to the edge and its patch count in its rank, the rest being chance.
STREET, EDGE, PATCHES = 0.25, 0.25, 0.3


class Order:
    """The order in which the lots of the quarters fill, for `laid_out(ranks=...)`."""

    def __init__(self, entries: list[dict], lines: list[BaseGeometry], town: BaseGeometry, core: BaseGeometry | None, seed: int):
        size = int(2 * place.HALF / CELL)
        self.size, self.seed = size, seed
        transform = Affine(CELL, 0, -place.HALF, 0, -CELL, place.HALF)
        self.street = self._away(rasterize(lines, out_shape=(size, size), transform=transform, fill=0, default_value=1, dtype="uint8"))
        inside = rasterize([town], out_shape=(size, size), transform=transform, fill=0, default_value=1, dtype="uint8")
        self.edge = distance_transform_edt(inside).astype(np.float32) * CELL
        self.core = None if core is None else self._away(rasterize([core], out_shape=(size, size), transform=transform, fill=0, default_value=1, dtype="uint8"))
        self.weights = {e["name"]: e.get("core", 0.0) for e in entries}

    def _away(self, on: np.ndarray) -> np.ndarray:
        return distance_transform_edt(on == 0).astype(np.float32) * CELL

    def _at(self, grid: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        rows = np.clip(((place.HALF - y) / CELL).astype(int), 0, self.size - 1)
        columns = np.clip(((x + place.HALF) / CELL).astype(int), 0, self.size - 1)
        return grid[rows, columns]

    def __call__(self, quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        if not pieces:
            return np.zeros(0)
        x, y = shapely.get_coordinates(shapely.point_on_surface(pieces)).T
        street = np.clip(self._at(self.street, x, y) / FAR_STREET, 0, 1)
        edge = 1 - np.clip(self._at(self.edge, x, y) / FAR_EDGE, 0, 1)
        patch = noise.share(x, y, PATCH, self.seed)
        rest = 1 - STREET - EDGE - PATCHES
        out = STREET * street + EDGE * edge + PATCHES * patch + rest * rng.random(len(x))
        core = self.weights.get(quarter.name, 0.0)
        if core and self.core is not None:
            out = core * np.clip(self._at(self.core, x, y) / FAR_CORE, 0, 1) + (1 - core) * out
        return even(out)


def lines(features: list[Feature], geography: dict) -> list[BaseGeometry]:
    """Today's main streets and rivers, and the hand-drawn streets of the past."""
    found = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString"
             and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    return [*found, *(place.line(s["points"]) for s in geography["streets"])]


def quarters(entries: list[dict], lot: float) -> list[Quarter]:
    """The quarters with their own land, as city/quarters.py makes them, on the ground of `shape` where an entry has one."""
    out, before = [], shapely.Polygon()
    for entry in entries:
        shape = entry.get("shape") or place.area(entry["area"])
        years = np.array([place.year(y) for y, _ in entry["levels"]])
        out.append(xian.Built(entry["name"], shape.difference(before), years, np.array([s for _, s in entry["levels"]], float), entry.get("lot", lot)))
        before = before.union(shape)
    return out


def hills(geography: dict, features: list[Feature]) -> BaseGeometry:
    """The hills inside and around the walls, on which nobody built before today: the shapes of the parks on them, or circles."""
    shapes = {f.id: f.shape for f in features if f.shape.geom_type.endswith("Polygon")}
    return shapely.union_all([place.plane(shapes[h["osm"]]) if "osm" in h else shapely.Point(place.spot(h["at"])).buffer(h["radius"]) for h in geography["hills"]])


def core(geography: dict) -> BaseGeometry:
    return shapely.union_all([place.line(points) for points in geography["core"]])


def ancient(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 589) -> list[Building]:
    """Beiyinyangying, the forts of Yue and Chu, Jiankang with its palace, and Jinling of the Southern Tang and the Song."""
    entries = [e for e in geography["ancient"] if e.get("style") != "hut"]
    styles = {e["name"]: e.get("style", "town") for e in entries}
    found = quarters(entries, 420)
    # The suburbs, the last quarter, reach far: the edge that their houses thin out towards is that of the towns inside them.
    town = shapely.union_all([q.area for q in found[:-1]]).buffer(400)
    order = Order(entries, lines(features, geography), town, core(geography), seed)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # The Ming's quarters take over in 1368 (towns), so that no rectangle of an older one is left standing beside them.
        return house(styles[quarter.name], shape, start, min(end, TURNS[1] + int(rng.integers(0, 12))), rng)

    made = laid_out(found, shapely.union_all([closed, hills(geography, features)]), geography["gardens"], build, turns=TURNS[:2], rng=np.random.default_rng(seed),
                    lot=520, block=4000, lasts=LASTS, ranks=order)
    huts = [hut for e in geography["ancient"] if e.get("style") == "hut" for hut in xian.banpo(e, seed=4000)]
    return [*made, *huts]


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, open_now: BaseGeometry, inside: BaseGeometry,
          seed: int = 1368) -> list[Building]:
    """The quarters since the Ming. `closed` is ground without houses in every age, `open_now` is today's parks and wide
    streets, and `inside` is the ground within the Ming walls, which is never the edge of the town."""
    entries = geography["towns"]
    styles = {entry["name"]: entry.get("style", "town") for entry in entries}
    stays = {entry["name"]: _stays(entry["stays"]) for entry in entries if entry.get("stays")}
    found = quarters(entries, 420)
    lanes = beijing.lanes(features, shapely.union_all([q.area for q in found]))
    town = shapely.union_all([*(q.area for q in found[:-1]), inside.buffer(600)])
    order = Order(entries, lines(features, geography), town, core(geography), seed)
    shapely.prepare(open_now)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        # Today's outlines miss some small houses of the lanes of the old city. Where none is mapped, an older one stays.
        if quarter.name in stays and end >= quarter.years[-1] and stays[quarter.name](shape) and not open_now.intersects(shape):
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(found, shapely.union_all([closed, lanes, hills(geography, features)]), geography["gardens"], build, turns=TURNS[2:], rng=np.random.default_rng(seed),
                    lot=420, block=3000, lasts=LASTS, ranks=order)


def _stays(given: bool | list) -> Callable[[shapely.Polygon], bool]:
    """Whether a lot lies where the older houses stay: everywhere in the quarter, or within the area given."""
    if given is True:
        return lambda _: True
    area = place.area(given)
    shapely.prepare(area)
    return lambda shape: area.contains(shape.representative_point())


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    if style == "legation":
        return beijing.house(style, shape, start, end, rng)
    return xian.house(style, shape, start, end, rng)


country = xian.country
