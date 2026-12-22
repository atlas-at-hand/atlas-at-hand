"""Today's buildings of Havana, with the years they were built.

Their outlines come from OpenStreetMap, which has nearly every house of the old city, Vedado, Miramar and Marianao, but few
in Regla, Guanabacoa, San Miguel del Padrón and the south. Where it has none, they are those that Microsoft's programs drew
from pictures taken from above (`traced`). Where neither has any but satellites see built ground, houses are laid out by
rule between today's streets (`laid_out`), and no single one of those is evidence of a house in that place. Hardly any
mapped house has a year or a height. In the parts of the city that were full before 1960 the year comes from a rule for each
part (`RULES`), because little was built there since. Elsewhere hand-drawn outlines of the growing city give it until 1958,
and satellites after that (city/built.py). Heights are the mean of the houses in each hectare, seen from space.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.ndimage import binary_dilation
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations import city
from atlas.derivations.athens.gaps import SAME, unmapped
from atlas.derivations.city import built, place, today
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.today import CHURCHES, HALLS, HOUSES, dice, number, started
from atlas.derivations.hue.water import Change
from atlas.derivations.isfahan.modern import blocks, made_up, open_ground
from atlas.derivations.mexico_city.modern import front
from atlas.derivations.mexico_city.work import spread
from atlas.fetch import raw_path
from atlas.importers import microsoft_buildings
from atlas.importers.osm import Feature

# Years, as (share, first, last), of the houses that stand today in each part that was full before 1960.
RULES = {
    "old": ((0.4, 1700, 1863), (0.15, 1863, 1900), (0.35, 1900, 1935), (0.1, 1935, 1959)),
    "centro": ((0.3, 1840, 1895), (0.55, 1895, 1930), (0.15, 1930, 1959)),
    "vedado": ((0.12, 1880, 1905), (0.58, 1905, 1935), (0.25, 1935, 1959), (0.05, 1975, 2015)),
}
# Higher than this only with steel or concrete and lifts.
TOWER = 38
# Microsoft's outlines under this many square metres are sheds, and those with more than this share of their ground on a
# street, in water or in a park are left out.
SHED, ASTRAY = 30, 0.3


def unmapped_land(features: list[Feature], closed: BaseGeometry, geography: dict) -> list[shapely.Polygon]:
    """The land between today's streets where the map may lack houses. `closed` is ground without houses today, and the parts
    in `zones` are mapped in full, so what is empty there is a square or a park."""
    full = [place.area(points) for areas in geography["zones"].values() for points in areas]
    return blocks(features, shapely.union_all([closed, *full]))


def traced(rows: list[today.Outline], land: list[shapely.Polygon], data_dir: Path) -> list[today.Outline]:
    """Microsoft's outlines on `land` of houses that `rows` lacks."""
    west, south = place.to_globe(-place.HALF, -place.HALF)
    east, north = place.to_globe(place.HALF, place.HALF)
    lock = city.lock(microsoft_buildings.HAVANA)
    found = {f"{file.name.split('.')[0]}-{i}": shape for file in lock.files
             for i, shape in enumerate(microsoft_buildings.read(raw_path(data_dir, file.sha256), (west, south, east, north)))}
    shapes = list(place.plane(shapely.GeometryCollection(list(found.values()))).geoms)
    return free(once(unmapped(rows, shapes, list(found), shapely.Polygon(), smallest=SHED), rows), land)


def once(new: list[today.Outline], rows: list[today.Outline]) -> list[today.Outline]:
    """The outlines but those that hold a small house of `rows`, which `unmapped` does not see in a large one."""
    shapes, tree = np.array([r.shape for r in new]), shapely.STRtree([r.shape for r in rows])
    mine, theirs = tree.query(shapes, predicate="intersects")
    other = tree.geometries[theirs]
    same = shapely.area(shapely.intersection(shapes[mine], other)) > SAME * np.minimum(shapely.area(shapes[mine]), shapely.area(other))
    twice = set(mine[same].tolist())
    return [r for i, r in enumerate(new) if i not in twice]


def free(rows: list[today.Outline], land: list[shapely.Polygon]) -> list[today.Outline]:
    """The outlines that stand on the `land` between the streets, but for a small share."""
    tree = shapely.STRtree(land)
    row, piece = tree.query([r.shape for r in rows], predicate="intersects")
    on = np.zeros(len(rows))
    np.add.at(on, row, shapely.area(shapely.intersection(np.array([r.shape for r in rows])[row], tree.geometries[piece])))
    return [r for r, area in zip(rows, on.tolist(), strict=True) if area >= (1 - ASTRAY) * r.shape.area]


def laid_out(features: list[Feature], rows: list[today.Outline], land: list[shapely.Polygon], data_dir: Path) -> list[today.Outline]:
    """Houses by rule on `land` where satellites see built ground and `rows` has no house near.

    Where `rows` has some houses, the rest of what satellites count as built lies on wharves and in yards of factories, and is
    taken for paving.
    """
    closed = shapely.union_all([open_ground(features), near(rows)])
    empty = [p for part in shapely.difference(land, closed) for p in place.polygons(part) if p.area > 60]
    houses = made_up(empty, data_dir) if empty else []
    middles = [b.shape.centroid for b in houses]
    return [today.Outline(f"rule.{i}", {"building": "yes"}, b.shape, at) for i, (b, at) in enumerate(zip(houses, middles, strict=True))
            if max(abs(at.x), abs(at.y)) < place.HALF * 0.985]


def near(rows: list[today.Outline]) -> BaseGeometry:
    """The hectares that hold the middle of a house, and the eight around each."""
    side = int(2 * place.HALF // 100)
    held = np.zeros((side, side), bool)
    column, row = np.clip((np.array([[r.middle.x, r.middle.y] for r in rows]).T + place.HALF) // 100, 0, side - 1).astype(int)
    held[column, row] = True
    west, south = np.array(np.nonzero(binary_dilation(held, np.ones((3, 3))))) * 100 - place.HALF
    return shapely.union_all(shapely.box(west, south, west + 100, south + 100))


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict, made: list[Change], seed: int = 1863) -> list[Building]:
    x, y = np.array([[r.middle.x, r.middle.y] for r in rows]).T
    seen = built.years(built.shares(data_dir, x, y), np.array([dice(r.name).random() for r in rows])).tolist()
    mean = built.heights(data_dir, x, y).tolist()
    zones = {name: prep(shapely.union_all([place.area(points) for points in areas])) for name, areas in geography["zones"].items()}
    grown = front(geography["later"], x, y, np.random.default_rng(seed)).tolist()
    # Nothing stood on land won from the sea before it was land.
    fills = [(prep(c.shape), c.end) for c in made if c.wet]
    size = -(-len(rows) // 64)

    def part(n: int) -> list[Building]:
        out = []
        for i in range(n * size, min((n + 1) * size, len(rows))):
            row = rows[i]
            zone = next((name for name, shape in zones.items() if shape.contains(row.middle)), None)
            since = max((year for shape, year in fills if shape.contains(row.middle)), default=-9999)
            out.append(_building(row, seen[i], mean[i], grown[i], since, zone))
        return out

    return [b for found in spread(part, 64) for b in found]


def _building(row: today.Outline, drawn: int, usual: float, reached: float, since: int, zone: str | None) -> Building:
    own = dice(row.name)
    if known := started(row.tags, own):
        year = known
    elif zone:
        year = by_zone(zone, own)
        # Halls and long blocks came late.
        if row.shape.area > 2500:
            year = max(year, int(own.integers(1900, 1959)))
    elif np.isnan(reached):
        year = drawn if drawn > 1975 else int(own.integers(1955, 1985))
    else:
        year = int(reached) + int(own.integers(0, 12))
        if own.random() < 0.12:
            year = max(year, int(own.integers(1945, 1995)))
    # Hardly anything was higher than these before 1915 and before 1950, and those few are landmarks.
    high = looks(row, 2000, usual, zone, dice(row.name + "high"))[1] if year < 1950 else 0
    if high > TOWER:
        year = int(own.integers(1950, 1990))
    elif high > 18 and year < 1915:
        year = int(own.integers(1920, 1959))
    year = min(max(year, since + 3 + int(own.integers(0, 15)) if since > 0 else year), place.NOW)
    kind, height, pitch = looks(row, year, usual, zone, own)
    building = Building(row.shape, kind, height, year, place.NOW, seed=int(own.integers(1, 32000)))
    return roofed(building, pitch) if pitch else building


def by_zone(zone: str, rng: np.random.Generator) -> int:
    throw, total = rng.random(), 0.0
    for share, first, last in RULES[zone]:
        total += share
        if throw < total:
            return int(rng.integers(first, last))
    return RULES[zone][-1][2]


def looks(row: today.Outline, year: int, usual: float, zone: str | None, rng: np.random.Generator) -> tuple[str, float, float]:
    """A kind, a height and the pitch of the roof, 0 for a flat one. Tagged heights and floors win over the mean of the hectare."""
    use, area, throw = row.tags["building"], row.shape.area, rng.random()
    levels, tagged = number(row.tags.get("building:levels")), number(row.tags.get("height"))
    storey = 4.4 if year < 1935 and zone in ("old", "centro") else 3.4
    # The mean counts sheds and low houses too, and roofs lie on whole floors.
    height = float(np.clip(round((usual or 5) * rng.uniform(0.85, 1.5) / storey), 1, 12)) * storey + 0.6
    if area < 80:
        height = min(height, 8)
    elif area < 200 and zone is None:
        # In the suburbs such a house has one or two floors. The mean of its hectare counts the blocks of flats near it too.
        height = min(height, 2 * storey + 0.6)
    if use in CHURCHES:
        return "church", min(7 + area**0.5 * 0.35, 18), 0.5
    if use in HALLS or (area > 2600 and use in ("yes", "university", "school", "hospital", "industrial", "warehouse")):
        return "hall", min(height, rng.uniform(6, 11)), 0.0
    if levels and levels < 60:
        height = levels * storey + 0.8
    if tagged and 2 < tagged < 200:
        height = tagged
    if year < 1900:
        kind = "whitewashed" if throw < 0.2 else "venetian" if throw < 0.5 else "neoclassical"
        return kind, min(height, 13), 0.4 if zone == "old" and rng.random() < 0.4 else 0.0
    if year < 1935:
        if zone in ("old", "centro"):
            # Houses of the eclectic years, plastered and painted, with tall doors, balconies and arcades on the avenues.
            return ("neoclassical" if throw < 0.4 else "khedival" if throw < 0.65 else "venetian" if throw < 0.85 else "pastel"), height, 0.0
        return ("villa" if throw < 0.4 else "neoclassical" if throw < 0.8 else "pastel"), min(height, 14), 0.35 if rng.random() < 0.25 and area < 700 else 0.0
    if height > TOWER:
        return ("slab" if year < 1990 or throw < 0.4 else "glass"), height, 0.0
    if height > 13:
        return ("panel" if 1970 <= year < 1992 and throw < 0.75 else "flats" if throw < 0.7 else "slab"), height, 0.0
    if year < 1960:
        return ("villa" if throw < 0.6 and use in (*HOUSES, "yes", "residential") else "flats" if throw < 0.8 else "painted"), height, 0.0
    # Blocks of the building brigades, and houses that their owners raised floor by floor.
    if area > 350 and 1970 <= year < 1995:
        return "panel", max(height, 9), 0.0
    return ("painted" if throw < 0.55 else "dusty" if throw < 0.85 else "redbrick"), min(height, 9), 0.0
