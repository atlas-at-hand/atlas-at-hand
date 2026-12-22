"""The mountains of Petra. Satellites measured the heights of the ground in cells of 30 metres, which turns its cliffs into slopes and
closes its narrowest gorges, so both are drawn again here.

Where OpenStreetMap has the edge of a cliff, the ground falls there from the highest ground close by to the lowest. Its lines have the low
side on their right.
Elsewhere, where the ground rises steeply within some 30 metres, heights move towards the foot or the top of the rise, whichever is nearer. That
stands the cliffs up again without moving them or changing how high they are. The gorges, such as the Siq, are cut along lines from the map
(`gorges` in content/petra/geography.yaml), between walls as high as the highest ground close by.

Behind each front cut into the rock the ground rises like a wall to the height of its cliff, so that the front stands in a mountain.
"""

from __future__ import annotations

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.derivations.city import ground, place
from atlas.derivations.city.place import HALF, INNER

# How wide a rise is looked at, in metres, and from how high a rise in it is a cliff, half and wholly.
RISE, CLIFF = 32.0, (14.0, 34.0)
# How often the slopes are drawn towards their foot and top.
TIMES = 3
# From how far a mapped cliff takes its height, and half the ground its wall takes, in metres.
REACH, THICK = 40.0, 3.0
# From how far the walls of a gorge take their height, and how far from its floor they stand at full height, in metres.
WALLS, LEAN = 40.0, 9.0
# The rock behind a front: how far from the front it begins and stands whole, how far it runs on beside and behind the front's own cliff until it
# has come down to the ground, and how far it keeps from streets and level floors, in metres.
BEGINS, BESIDE, BEHIND, CLEAR = (2.0, 8.0), 60.0, 70.0, 6.0


def cliffs(surface: ground.Ground) -> ground.Ground:
    """The same mountains with their cliffs standing."""
    return ground.Ground(*(_steeper(grid, 2 * half / grid.shape[0]) for grid, half in ((surface.all, HALF), (surface.inner, INNER))))


def _steeper(grid: np.ndarray, step: float) -> np.ndarray:
    size = max(3, round(RISE / step) // 2 * 2 + 1)
    out = grid
    for _ in range(TIMES):
        low, high = ndimage.minimum_filter(out, size), ndimage.maximum_filter(out, size)
        # Soft edges, so that the windows leave no squares.
        low, high = (ndimage.gaussian_filter(g, size / 4) for g in (low, high))
        rise = np.maximum(high - low, 1e-3)
        at = np.clip((out - low) / rise, 0, 1)
        wanted = low + rise * at * at * (3 - 2 * at)
        steep = np.clip((rise - CLIFF[0]) / (CLIFF[1] - CLIFF[0]), 0, 1)
        out = out + (wanted - out) * steep
    return out


def edges(surface: ground.Ground, lines: list[shapely.LineString]) -> ground.Ground:
    """The ground with a wall along each mapped cliff: as high as the highest ground within REACH on its left, down to the lowest on its right."""
    grids = []
    for grid, half in ((surface.all, HALF), (surface.inner, INNER)):
        step, out = 2 * half / grid.shape[0], grid.copy()
        window = shapely.box(-half, -half, half, half).buffer(-REACH * 2)
        parts = [part for line in lines for part in shapely.get_parts(line.intersection(window)) if part.length > step]
        if step > REACH or not parts:
            grids.append(grid)
            continue
        size = max(3, round(2 * REACH / step) // 2 * 2 + 1)
        low, high = ndimage.minimum_filter(grid, size), ndimage.maximum_filter(grid, size)
        low, high = (ndimage.gaussian_filter(g, size / 5) for g in (low, high))
        rows, columns, sides = [], [], []
        for line in parts:
            points = shapely.get_coordinates(shapely.segmentize(line, step / 2))
            along = np.gradient(points, axis=0)
            left = np.column_stack([-along[:, 1], along[:, 0]]) / np.maximum(np.hypot(*along.T), 1e-9)[:, None]
            rows.append((half - points[:, 1]) / step - 0.5)
            columns.append((points[:, 0] + half) / step - 0.5)
            sides.append(left)
        rows, columns, sides = np.concatenate(rows), np.concatenate(columns), np.concatenate(sides)
        near = np.zeros(grid.shape, bool)
        near[np.clip(rows.round().astype(int), 0, grid.shape[0] - 1), np.clip(columns.round().astype(int), 0, grid.shape[1] - 1)] = True
        r, c = np.nonzero(ndimage.distance_transform_edt(~near) * step < REACH)
        away, which = cKDTree(np.column_stack([rows, columns])).query(np.column_stack([r, c]))
        side = (c - columns[which]) * sides[which, 0] - (r - rows[which]) * sides[which, 1]
        # From the wall outwards the ground comes back to its own height.
        share = np.clip(1 - away * step / REACH, 0, 1)
        share = share * share * (3 - 2 * share)
        wall = np.clip(0.5 + side * step / (2 * THICK), 0, 1)
        out[r, c] = grid[r, c] + (low[r, c] + (high[r, c] - low[r, c]) * wall - grid[r, c]) * share
        grids.append(out)
    return ground.Ground(*grids)


def cut(surface: ground.Ground, gorges: list[dict]) -> ground.Ground:
    """The ground with each gorge open to its floor, which falls evenly from one end to the other: between its `heights` over the sea, or else
    between the lowest ground close to its ends. A floor with `walls: false`, such as the open ground before the theatre, only lowers what is higher."""
    grids = []
    for grid, half in ((surface.all, HALF), (surface.inner, INNER)):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        found = [f for f in (_gorge(gorge, grid, half, step) for gorge in gorges) if f]
        for window, walls, _ in found:
            if walls is not None:
                out[window] = np.maximum(out[window], walls)
        # The floors come last, so that no gorge fills another.
        for window, _, (away, floor, width) in found:
            lean = np.clip((away - width / 2) / LEAN, 0, 1)
            out[window] = np.where(away < width / 2 + LEAN, np.minimum(out[window], floor + (np.maximum(out[window], floor) - floor) * lean), out[window])
        grids.append(out)
    return ground.Ground(*grids)


def _gorge(gorge: dict, grid: np.ndarray, half: float, step: float) -> tuple | None:
    """The part of the grid around a gorge, the ground there with its walls, and each cell's way to its middle, height of the floor and width."""
    line, width = place.line(gorge["points"]), max(gorge["width"], step * 1.2)
    west, south, east, north = line.buffer(WALLS * 2).bounds
    rows = slice(max(0, int((half - north) / step)), max(0, int((half - south) / step) + 1))
    columns = slice(max(0, int((west + half) / step)), max(0, int((east + half) / step) + 1))
    part = grid[rows, columns]
    if not part.size:
        return None
    y, x = np.mgrid[rows.start:rows.start + part.shape[0], columns.start:columns.start + part.shape[1]]
    spots = shapely.points((x + 0.5) * step - half, half - (y + 0.5) * step)
    away, along = shapely.distance(line, spots), shapely.line_locate_point(line, spots, normalized=True)
    ends = gorge.get("heights") or [part[shapely.distance(shapely.Point(line.coords[i]), spots) < max(WALLS / 2, step)].min(initial=np.inf) for i in (0, -1)]
    if not np.isfinite(ends).all():
        return None
    size = max(3, round(WALLS / step) // 2 * 2 + 1)
    top = ndimage.gaussian_filter(ndimage.maximum_filter(part, size), size / 4)
    near = np.clip(1 - (away - width / 2 - LEAN) / WALLS, 0, 1) * ((along > 0) & (along < 1))
    walls = part + (np.maximum(top, part) - part) * near * near * (3 - 2 * near)
    return (rows, columns), walls if gorge.get("walls", True) else None, (away, ends[0] + (ends[1] - ends[0]) * along, width)


def stand(surface: ground.Ground, fronts: list[tuple[float, float, float, float, dict]], clear: shapely.Geometry) -> ground.Ground:
    """The ground with a mountain behind each front: its place, height and bearing, and the shape of its cliff. None of it covers `clear` land."""
    grids = []
    for grid, half in ((surface.all, HALF), (surface.inner, INNER)):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        for x0, y0, z, turn, shape in fronts:
            reach = shape["width"] / 2 + shape["depth"] + BESIDE + BEHIND
            rows = slice(max(0, int((half - y0 - reach) / step)), max(0, int((half - y0 + reach) / step) + 1))
            columns = slice(max(0, int((x0 - reach + half) / step)), max(0, int((x0 + reach + half) / step) + 1))
            part = out[rows, columns]
            if not part.size:
                continue
            r, c = np.mgrid[rows.start:rows.start + part.shape[0], columns.start:columns.start + part.shape[1]]
            x, y, a = (c + 0.5) * step - half, half - (r + 0.5) * step, np.radians(turn)
            into = -((x - x0) * np.sin(a) + (y - y0) * np.cos(a))
            aside = np.abs((x - x0) * np.cos(a) - (y - y0) * np.sin(a))
            # The niche of the front stays free of it, one cell further in.
            start = np.where(aside < shape["facade"][0] / 2 + 4, BEGINS[1] + step / 2, BEGINS[0])
            share = np.clip((into - start) / (BEGINS[1] - BEGINS[0]), 0, 1)
            for away in ((aside - shape["width"] / 2) / BESIDE, (into - shape["depth"]) / BEHIND):
                left = np.clip(1 - away, 0, 1)
                share = share * left * left * (3 - 2 * left)
            share = share * np.clip((shapely.distance(clear, shapely.points(x, y)) - step / 2) / CLEAR, 0, 1)
            # Only up: rock that is higher already stays, and so does the ground around.
            out[rows, columns] = part + np.maximum(z + shape["height"] * 0.94 - part, 0) * share
        grids.append(out)
    return ground.Ground(*grids)


def town(mountains: ground.Ground, bare: ground.Ground, areas: list[shapely.Geometry], margin: float = 150.0) -> ground.Ground:
    """The mountains, and in today's towns the bare ground under their roofs, one passing into the other over `margin` metres."""
    whole = shapely.union_all(areas)
    shapely.prepare(whole)
    grids = []
    for rock, soil, half in ((mountains.all, bare.all, HALF), (mountains.inner, bare.inner, INNER)):
        x, y = ground.centres(half, rock.shape[0])
        away = shapely.distance(whole, shapely.points(x, y))
        share = np.clip(1 - away / margin, 0, 1)
        grids.append(rock + (soil - rock) * share * share * (3 - 2 * share))
    return ground.Ground(*grids)
