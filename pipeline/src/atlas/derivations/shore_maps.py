"""Water from published maps, for the coasts of content/shores that name one (`map:`), and places that changed at once between two coasts.

Each reader in MAPS gives all water of one map, the sea, bays and lakes together, as a mask of the finer cells of a region's images
(Grid.shape times FINER). It gets the grid and today's water from OpenStreetMap, to use where the map says nothing. BEDS has the
beds of lakes that a map shows as drained.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.derivations import shore_maps_baltic, shore_maps_louisiana
from atlas.fetch import load_lock, raw_path
from atlas.importers import rce_paleogeography as rce
from atlas.paths import SOURCES_DIR, data_dir

if TYPE_CHECKING:
    from atlas.derivations.shores import Grid, Region

Reader = Callable[["Grid", BaseGeometry], np.ndarray]
# Metres. Rivers and creeks narrower than twice this are lines on the map and no water of the images.
THIN = 200.0
# Half the width in metres at which a dam is drawn. It is wider than any real one, since a cell is 280 to 450 metres wide.
DAM = 330.0


def _far(mask: np.ndarray, grid: Grid) -> np.ndarray:
    """Metres from each finer cell to the edge of a mask, above 0 inside it."""
    step = grid.fine_step
    if mask.all() or not mask.any():
        return np.full(mask.shape, 1e6 if mask.all() else -1e6, np.float32)
    return (ndimage.distance_transform_edt(mask, step) - ndimage.distance_transform_edt(~mask, step)).astype(np.float32)


def broad(water: np.ndarray, grid: Grid) -> np.ndarray:
    """Water without its narrow arms."""
    middle = _far(water, grid) > THIN
    return water & (_far(middle, grid) > -THIN) if middle.any() else middle


# --- the Netherlands


def _rce(name: str, classes: tuple[str, ...], grid: Grid, _today: BaseGeometry) -> np.ndarray:
    lock = load_lock(SOURCES_DIR, rce.SOURCE_ID)
    return grid.mask(rce.areas(raw_path(data_dir(), lock.get(f"{name}.json").sha256), classes))


def _rce_water(name: str, grid: Grid, today: BaseGeometry) -> np.ndarray:
    west, south, east, north = rce.SHEET
    beyond = [shapely.box(west - 1e5, south, west, north + 1e5), shapely.box(west - 1e5, north, east, north + 1e5)]
    sea = grid.mask([rce.to_globe(shapely.segmentize(part, 1e4)) for part in beyond])
    return broad(_rce(name, rce.WATER, grid, today) | sea, grid)


def _baltic(year: int, grid: Grid, today: BaseGeometry) -> np.ndarray:
    return broad(shore_maps_baltic.read(year, grid, today), grid)


MAPS: dict[str, Reader] = {
    # All water of today, lakes too.
    "today": lambda grid, today: broad(grid.mask(today), grid),
    **{f"rce-{name}": partial(_rce_water, name) for name in rce.YEARS},
    **shore_maps_louisiana.MAPS,
    **{name: partial(_baltic, year) for name, year in shore_maps_baltic.YEARS.items()},
}
BEDS: dict[str, Reader] = {f"rce-{name}": partial(_rce, name, rce.DRAINED) for name in ("1850nc", "2000nc")}


# --- places that changed at once


def moments(region: Region, coasts: list[tuple[int, np.ndarray]], beds: dict[int, np.ndarray], grid: Grid) -> list[tuple[int, np.ndarray]]:
    """The water of a region's coasts, and of the years around each of its changes and dams, as (year, mask). Between two coasts the shore
    moves evenly but for the areas of the changes. There it is that of the coast before until the year of the change, and from then on
    that of the coast after. A drained lake grows until then from its water on the coast before to its bed on the coast after, by year of
    the coast in `beds`."""
    years = [year for year, _ in coasts]
    out: list[tuple[int, np.ndarray]] = []
    steps = sorted(region.sudden - set(years))
    for (before, old), (after, new) in zip(coasts, [*coasts[1:], (None, None)]):
        out.append((before, old))
        inside = [year for year in steps if year > before and (after is None or year < after)]
        if after is None or not inside:
            out += [(year, old) for year in inside]
            continue
        old_far, new_far = _far(old, grid), _far(new, grid)
        areas = []
        for change in region.changes:
            if not before < change.year <= after:
                continue
            area = grid.mask(shapely.Polygon(change.area))
            full_far = _far(np.where(area, old | new | beds[after], old), grid) if change.drained else old_far
            areas.append((change, area, full_far))
        for year in inside:
            part = (year - before) / (after - before)
            water = old_far * (1 - part) + new_far * part > 0
            for change, area, full_far in areas:
                if year >= change.year:
                    here = new
                else:
                    grown = min(1, (year - before) / max(1, (change.full or change.year - 1) - before))
                    here = old_far * (1 - grown) + full_far * grown > 0
                water = np.where(area, here, water)
            out.append((year, water))
    if region.dams:
        # A dam's line in metres, and back.
        flat = np.array(grid.metres)
        strips = [(dam.year, grid.mask(shapely.transform(shapely.transform(shapely.linestrings(dam.line), lambda p: p * flat).buffer(DAM), lambda p: p / flat)))
                  for dam in region.dams]
        out = [(year, water & ~np.logical_or.reduce([strip for built, strip in strips if built <= year] or [np.zeros_like(water)])) for year, water in out]
    return out
