"""The quays of Lisbon: upright walls of stone where land won from the river since the 1860s meets the water, around the
docks and along the river, with a paved strip behind them, so that the docks do not look like ponds with sloping banks."""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place

# Land won from the river from this year on ends in quays. The older shores of the Ribeira and the Alfama keep their beaches.
FIRST = 1860
# How wide the wall is, how far behind it the ground is paved, and how deep below the water it reaches.
WIDTH, PAVED, FOOT = 3.0, 18.0, -1.5


def quays(geography: dict, water, ground, first: int = FIRST) -> tuple[list[dict], list[tuple]]:
    """Walls along the water in the land won since `first`, and the paved strips behind them with their years."""
    fills = [(place.year(fill["year"]), place.area(fill["area"])) for fill in geography["fills"]]
    return along([(year, area) for year, area in fills if year >= first], water, ground)


def along(fills: list[tuple], water, ground) -> tuple[list[dict], list[tuple]]:
    """The same for pieces of won land that are shapes already, each with its year."""
    walls, paved = [], []
    edge = water.boundary
    for year, area in fills:
        land = area.difference(water)
        if land.is_empty:
            continue
        for piece in shapely.get_parts(shapely.line_merge(edge.intersection(area.buffer(2)))):
            if piece.geom_type != "LineString" or piece.length < 30:
                continue
            points = np.array(piece.simplify(1.0).segmentize(8.0).coords)
            if len(points) < 2:
                continue
            ahead = np.gradient(points, axis=0)
            across = np.column_stack([ahead[:, 1], -ahead[:, 0]]) / np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
            # The ground behind the wall, whichever side the land is on: the water lies at 0.
            behind = np.maximum(ground.at(*(points + across * 12).T), ground.at(*(points - across * 12).T))
            top = np.clip(np.convolve(np.pad(behind, 3, mode="edge"), np.ones(7) / 7, mode="valid"), 2.0, 6.0)
            walls.append({"kind": "wall", "name": "Quay", "from": year + 2, "to": place.NOW, "width": WIDTH,
                          "height": round(float(top.max() - FOOT), 1), "surface": "quartzite",
                          "points": np.round(np.column_stack([points, np.full(len(points), FOOT), top]), 1).tolist()})
            paved.append((piece.buffer(PAVED).intersection(land), year, place.NOW))
    return walls, paved
