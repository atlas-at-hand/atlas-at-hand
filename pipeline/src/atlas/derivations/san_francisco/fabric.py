"""The houses of San Francisco before today's.

The city's blocks and the houses along their edges come from the same code as Los Angeles's (los_angeles/fabric.py), with
lots as narrow as San Francisco's, 25 feet, and its looks: adobe and boards in Yerba Buena, wood and canvas in the gold
rush, brick by the wharves after the fires, painted wooden houses with bay windows everywhere else, and brick and stone
downtown after 1906. The code runs once for each time a fire emptied a block: the first houses end in the fire, and the
next ones fill the ground again. The Yelamu's villages, the mission's people, the tents of the gold rush, the refugees'
camps and the war workers' housing are laid out by rule at the places that history names. All of them are estimates.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.derivations.los_angeles import fabric as grid
from atlas.derivations.london.fabric import part
from atlas.derivations.miami.fabric import villages  # noqa: F401
from atlas.derivations.moscow.waters import Dry

# Lots of 25 feet, wall to wall: metres along the street and deep, back from it, and between neighbours.
PLOTS = grid.Plots(core=(8.5, 21.0, 0.0, 0.0), house=(7.7, 16.0, 2.0, 0.0), over=(3, 9), shortest=1)
# After a fire everyone built again at once.
AGAIN = grid.Plots(core=PLOTS.core, house=PLOTS.house, over=(1, 2), shortest=1)
# Downtown rose again in larger buildings on two or three lots each.
LARGER = grid.Plots(core=(17.0, 26.0, 0.0, 0.0), house=PLOTS.house, over=(1, 2), shortest=1)
# The share of the lots built on again by so many years after a fire: in the gold rush within months, after 1906 in about nine years.
REBUILT = {1906: [[1, 0.0], [2, 0.25], [3, 0.55], [6, 0.85], [10, 1.0]]}
QUICK = [[0, 0.75], [1, 0.9], [3, 1.0]]


def fires(geography: dict) -> list[tuple[int, object]]:
    """The year of each fire and the ground it burned, prepared, without what it spared in 1906."""
    spared = shapely.union_all([place.area(a) for a in geography["spared"]])
    return [(f["year"], prep(place.area(f["area"]).difference(spared) if f["year"] == 1906 else place.area(f["area"]))) for f in geography["fires"]]


def before(blocks: list[shapely.Polygon], reached: np.ndarray, today: list[Building], zones: dict, cleared: list, open_: BaseGeometry,
           burned: list[tuple[int, object]], filled: np.ndarray) -> list[Building]:
    """Houses on the lots of each block, from the year the city reached it to the first fire, and from each fire to the next."""
    middles = [b.representative_point() for b in blocks]
    # For each block the years in which its houses begin anew.
    turns = [[(year, 0), *((when, when) for when, ground in burned if when > year and ground.contains(m))] if year else [] for year, m in zip(reached.tolist(), middles, strict=True)]
    out: list[Building] = []
    for fire in (0, *(when for when, _ in burned)):
        begun, ends = np.zeros(len(blocks), int), []
        for i, spans in enumerate(turns):
            at = next((k for k, (_, which) in enumerate(spans) if which == fire), None)
            if at is None:
                continue
            begun[i] = spans[at][0]
            if at + 1 < len(spans):
                ends.append((blocks[i], spans[at + 1][0], spans[at + 1][0]))
        again = np.array([[fire + since, share] for since, share in REBUILT.get(fire, QUICK)], float) if fire else filled
        out += grid.lined(blocks, begun, today, zones, [*cleared, *ends], open_, seed=1847 + fire, looks=looks, filled=again, plots=PLOTS if not fire else LARGER if fire == 1906 else AGAIN)
    return out


def looks(shape: shapely.Polygon, start: int, end: int, dense: bool, zones: dict, rng: np.random.Generator) -> Building:
    """A house of its time that is gone."""
    seed = int(rng.integers(1, 32000))
    middle = shape.centroid
    if start < 1852:
        if start < 1847 and rng.random() < 0.4:
            return Building(part(shape, rng), "adobe", rng.uniform(3.2, 4.4), start, end, seed=seed, paved=False)
        if start >= 1849 and rng.random() < 0.3:
            # Tents and houses of canvas on frames.
            return roofed(Building(part(shape, rng), "plastered", rng.uniform(2.2, 3.4), start, end, seed=seed, paved=False), 0.9)
        return roofed(Building(part(shape, rng), "redwood", rng.uniform(3.4, 7), start, end, seed=seed), 0.7)
    if dense or zones["chinatown"].contains(middle):
        if start < 1870:
            kind = "redbrick" if rng.random() < 0.3 else "victorian" if rng.random() < 0.25 else "redwood"
            return Building(shape, kind, rng.uniform(7, 13), start, end, seed=seed)
        if start < 1906:
            return Building(shape, "redbrick" if (which := rng.random()) < 0.27 else "victorian" if which < 0.5 else "redwood", rng.uniform(9, 20), start, end, seed=seed)
        return Building(shape, "redbrick" if (which := rng.random()) < 0.33 else "portland" if which < 0.8 else "victorian", rng.uniform(9, 26), start, end, seed=seed)
    if zones["soma"].contains(middle) and start < 1906:
        return roofed(Building(shape, "redwood", rng.uniform(5, 11), start, end, seed=seed), 0.35)
    if start < 1870:
        return roofed(Building(part(shape, rng), "redwood", rng.uniform(4, 8), start, end, seed=seed), 0.7)
    if start < 1916:
        building = Building(shape, "redwood", rng.uniform(6.5, 12), start, end, seed=seed)
        return roofed(building, 0.5) if rng.random() < 0.55 else building
    return Building(shape, "plastered" if rng.random() < 0.5 else "redwood", rng.uniform(6, 13), start, end, seed=seed)


def dry(houses: list[Building], land: Dry) -> list[Building]:
    """Without houses in water, and with those on made land no older than the land. Some of the first stood on piles."""
    out = []
    for b in houses:
        if won := land.since(b.shape.centroid):
            b.start = max(b.start, won if won < 1860 else won + 1)
        if b.end > b.start:
            out.append(b)
    return out


# What stands outside the town: metres wide and deep, the style, the height, the pitch of the roof, and the space around each
# in a camp that was laid out in rows.
KINDS = {
    "adobe": ((6, 12), (5, 6.5), "adobe", (2.8, 3.6), 0.35, None),
    "tents": ((4, 4), (5, 5), "plastered", (1.6, 1.6), 1.0, (8.5, 11.0)),
    "cottages": ((4.3, 4.3), (5.5, 5.5), "redwood", (2.4, 2.4), 0.6, (7.0, 9.5)),
    "barracks": ((9, 9), (26, 30), "whitewashed", (5.5, 5.8), 0.35, (18.0, 40.0)),
    "cars": ((3, 3), (8, 10), "redwood", (2.8, 3.2), 0.0, None),
}
HOUSES = ((6, 11), (5, 9), "redwood", (2.8, 4.2), 0.7, None)


def farms(entries: list[dict], closed: BaseGeometry, seed: int = 1849) -> list[Building]:
    """Houses, tents and camps outside the streets, scattered around the places that history names or in rows there."""
    rng = np.random.default_rng(seed)
    shapely.prepare(closed)
    out: list[Building] = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        first, last, count, spread = place.year(entry["from"]), place.year(entry["to"]), entry["count"], entry["spread"]
        wide, deep, style, high, pitch, apart = next((KINDS[k] for k in KINDS if entry.get(k)), HOUSES)
        if apart and count >= 100:
            turn = rng.uniform(0, 90)
            steps = np.arange(-60, 61)
            grid_x, grid_y = (g.ravel() for g in np.meshgrid(steps * apart[0], steps * apart[1]))
            # Streets between blocks of tents.
            keep = (np.tile(steps, len(steps)) % 9 != 0) & (np.hypot(grid_x, grid_y) < spread)
            order = np.argsort(np.hypot(grid_x, grid_y)[keep])[:round(count * 1.6)]
            a = np.radians(turn)
            gx, gy = grid_x[keep][order], grid_y[keep][order]
            spots = np.column_stack([x + gx * np.cos(a) + gy * np.sin(a), y - gx * np.sin(a) + gy * np.cos(a)])
            turns = np.full(len(spots), turn)
        else:
            spots = rng.normal((x, y), spread / 2, (count * 20, 2))
            turns = rng.uniform(0, 180, len(spots))
        made: list[shapely.Polygon] = []
        for (px, py), turn in zip(spots.tolist(), turns.tolist(), strict=True):
            if len(made) == count:
                break
            shape = clean(place.rectangle(px, py, rng.uniform(*wide), rng.uniform(*deep), turn), 0.2)
            if shape is None or closed.intersects(shape.buffer(4)) or any(shape.distance(m) < 2 for m in made[-400:]):
                continue
            made.append(shape)
            begun = first + (0 if last - first < 15 or 2 * len(made) <= count else int(rng.integers(0, (last - first) // 3)))
            building = Building(shape, style, rng.uniform(*high), begun, last, seed=int(rng.integers(1, 32000)), paved=False)
            out.append(roofed(building, pitch) if pitch else building)
    return out
