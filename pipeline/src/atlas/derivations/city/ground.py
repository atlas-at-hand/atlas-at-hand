"""The ground of the city: its heights, the river, today's green land, and what was built on in each year."""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from affine import Affine
from PIL import Image
from rasterio.features import rasterize
from rasterio.warp import transform
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.derivations.city.place import HALF, INNER, here, to_globe

# Cells across the whole ground (20 m) and the finer middle (6.3 m, from a 10 m source), and of the covers (13 m).
CELLS, INNER_CELLS, COVER_CELLS = 1300, 1024, 2048
# Heights in steps of this many metres above LOW, or of the city's own `step` above its own `low` (place.py).
STEP, LOW = 0.02, -20.0
# Years of the cover in one byte each, as (first, step): the ancient city's and the later one's. web/src/gl/cityLayer.ts has the same.
OLD_YEARS, NEW_YEARS = (-1010, 10), (890, 5)
# In the copies at half size, a distance into the water may stay this many half metres below the deepest of its four
# cells (write_half).
KEEP_NARROW = 8
# Ground counts as paved where this many houses stand close together.
CROWD = 5


def year_code(years: np.ndarray, scale: tuple[int, int]) -> np.ndarray:
    first, step = scale
    return np.clip((np.asarray(years) - first) // step, 1, 255).astype(np.uint8)


@dataclass
class Ground:
    """Heights on a grid of cell centres from the north-west, over a square of 2 * half metres."""

    all: np.ndarray
    inner: np.ndarray
    # The middle of the finer grid, for a city that has it off its own middle (place.py).
    fine: tuple[float, float] = (0.0, 0.0)

    def at(self, x, y) -> np.ndarray:
        """Metres above the sea, between cell centres as the map draws them."""
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        out = _sample(self.all, HALF, x, y)
        beside = x - self.fine[0], y - self.fine[1]
        near = np.maximum(np.abs(beside[0]), np.abs(beside[1])) / INNER
        if (near < 1).any():
            part = np.clip((near - 0.92) / 0.08, 0, 1)
            part = part * part * (3 - 2 * part)
            fine = _sample(self.inner, INNER, *beside)
            out = np.where(near < 1, fine * (1 - part) + out * part, out)
        return out


def _sample(grid: np.ndarray, half: float, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    cell = 2 * half / grid.shape[0]
    return ndimage.map_coordinates(grid, [(half - y) / cell - 0.5, (x + half) / cell - 0.5], order=1, mode="nearest")


def centres(half: float, cells: int, middle: tuple[float, float] = (0.0, 0.0)) -> tuple[np.ndarray, np.ndarray]:
    step = 2 * half / cells
    x = -half + (np.arange(cells) + 0.5) * step
    east, north = np.meshgrid(x, -x)
    return (east + middle[0], north + middle[1]) if middle != (0.0, 0.0) else (east, north)


@dataclass
class Raster:
    """Heights of a source as it gives them, north-up, with NaN where it has none."""

    heights: np.ndarray
    transform: Affine
    crs: str
    # Metres per cell.
    step: float


def heights(rasters: Iterable[Raster], gaps: bool = False) -> Ground:
    """A source's heights at the cell centres of both grids. Where its tiles overlap, the first one counts. With `gaps`,
    cells that no tile covers stay NaN, for a city that fills them from another source."""
    sizes = ((HALF, CELLS, (0.0, 0.0)), (INNER, INNER_CELLS, here().fine))
    grids = [np.full((cells, cells), np.nan) for _, cells, _ in sizes]
    for raster in rasters:
        for i, (half, cells, middle) in enumerate(sizes):
            x, y = centres(half, cells, middle)
            lon, lat = to_globe(x, y)
            east, north = (np.array(v).reshape(x.shape) for v in transform("EPSG:4326", raster.crs, lon.ravel(), lat.ravel()))
            data = raster.heights
            # Averaging first keeps the coarser grid from picking single cells.
            size = max(1, round(2 * half / cells / raster.step))
            if size > 1:
                # The sea has no heights, and one gap would spread along the whole row of a running mean.
                known = ~np.isnan(data)
                data = ndimage.uniform_filter(np.where(known, data, 0), size, mode="nearest")
                share = ndimage.uniform_filter(known.astype(float), size, mode="nearest")
                data = np.where(share > 0.5, data / np.maximum(share, 1e-6), np.nan)
            to_cell = ~raster.transform
            column = to_cell.a * east + to_cell.b * north + to_cell.c
            row = to_cell.d * east + to_cell.e * north + to_cell.f
            values = ndimage.map_coordinates(data, [row - 0.5, column - 0.5], order=1, cval=np.nan)
            grids[i] = np.where(np.isnan(grids[i]), values, grids[i])
    if not gaps and any(np.isnan(grid).any() for grid in grids):
        raise ValueError("the source's tiles do not cover the city")
    return Ground(*grids, here().fine)


def levelled(ground: Ground, floors: list[tuple], margin: float = 24.0) -> Ground:
    """The same ground made flat under buildings with a level floor, such as a circus, and sloping back beside them.

    `floors` has areas and their heights. Where two meet, the later one counts.
    """
    grids = []
    for grid, half, middle in ((ground.all, HALF, (0.0, 0.0)), (ground.inner, INNER, ground.fine)):
        out, step = grid.copy(), 2 * half / grid.shape[0]
        for shape, z in floors:
            if middle != (0.0, 0.0):
                shape = shapely.affinity.translate(shape, -middle[0], -middle[1])
            west, south, east, north = shape.buffer(margin + step).bounds
            rows = slice(max(0, int((half - north) / step)), max(0, int((half - south) / step) + 1))
            columns = slice(max(0, int((west + half) / step)), max(0, int((east + half) / step) + 1))
            part = out[rows, columns]
            if not part.size:
                continue
            y, x = np.mgrid[rows.start:rows.start + part.shape[0], columns.start:columns.start + part.shape[1]]
            away = shapely.distance(shape, shapely.points((x + 0.5) * step - half, half - (y + 0.5) * step))
            beside = np.clip((away - step) / margin, 0, 1)
            beside = beside * beside * (3 - 2 * beside)
            out[rows, columns] = part * beside + z * (1 - beside)
        grids.append(out)
    return Ground(*grids, ground.fine)


def write_heights(path: Path, grid: np.ndarray) -> None:
    """16 bits in red (high) and green (low), lossless."""
    code = np.clip(np.rint((grid - here().low) / here().step), 0, 65535).astype(np.uint16)
    _save(path, np.dstack([code >> 8, code & 255, np.zeros_like(code)]).astype(np.uint8))


def read_heights(folder: Path) -> Ground:
    """The heights of a city as its files hold them, which write_heights rounded to the city's steps."""
    def grid(name: str) -> np.ndarray:
        high, low, _ = np.moveaxis(np.asarray(Image.open(folder / name).convert("RGB")).astype(int), 2, 0)
        return (high * 256 + low) * here().step + here().low

    return Ground(grid("ground.webp"), grid("inner.webp"), here().fine)


def mask(shapes: list, cells: int = COVER_CELLS, touched: bool = False) -> np.ndarray:
    """Cells whose middle lies in one of the areas, from the north-west."""
    shapes = [s for s in shapes if not s.is_empty]
    if not shapes:
        return np.zeros((cells, cells), bool)
    step = 2 * HALF / cells
    return rasterize(shapes, (cells, cells), transform=Affine(step, 0, -HALF, 0, -step, HALF), all_touched=touched).astype(bool)


def into(water: shapely.Geometry) -> np.ndarray:
    """The distance into the water in half metres as a byte per cell, 128 at its bank."""
    cells, fine = COVER_CELLS, 2
    water = mask([water], cells * fine)
    step = 2 * HALF / (cells * fine)
    depth = (ndimage.distance_transform_edt(water) - ndimage.distance_transform_edt(~water)) * step
    depth -= np.sign(depth) * step / 2
    depth = depth.reshape(cells, fine, cells, fine).mean(axis=(1, 3))
    return np.clip(np.rint(depth * 2 + 128), 0, 255)


def write_land(path: Path, river: list, green: list, fields: list, valley: list | np.ndarray | None = None, strips: np.ndarray | None = None,
               silt: list | None = None) -> None:
    """Red: distance into the water in half metres, 128 at its bank. Green: parks and woods. Blue: fields.

    Around a city in the desert, `valley` is the land that the river waters. There blue is half for the valley and full
    for its fields of today, and nothing for the desert. Around an oasis (`oasis` in ages.ts) `valley` is instead how near
    to its springs each cell of the picture lies, from 0 to 1, which is all that blue then says.

    `strips` is an alpha of its own, for land cut into strips by ditches (polders): 0 on a ditch, a shade of each strip
    from 100 to 250, and 255 where there are none. Without it the picture has no alpha, which the map reads as 255.

    Where a river is heavy with silt, `silt` holds its courses of all ages, and the alpha falls to half there, so that
    the map draws its water brown. The city must then set `silt` in ages.ts, and cannot have strips too.
    """
    if strips is not None and silt is not None:
        raise ValueError("strips and silt share the alpha of the land picture; a city can have one of them")
    # The map cuts the river at bridges and at its own tiles, and those cuts are no banks.
    red = into(shapely.union_all(river).buffer(3).buffer(-3))
    soft = [ndimage.gaussian_filter(mask(s).astype(float), 0.7) * 255 for s in (green, fields)]
    if isinstance(valley, np.ndarray):
        soft[1] = valley * 255
    elif valley is not None:
        soft[1] = (soft[1] + ndimage.gaussian_filter(mask(valley).astype(float), 0.7) * 255) / 2
    layers = [red, *(np.rint(s) for s in soft)]
    if strips is not None:
        layers.append(strips)
    if silt is not None:
        # Never below half, so that the colours under it keep their precision.
        layers.append(255 - np.rint(ndimage.gaussian_filter(mask(silt).astype(float), 1.0) * 127))
    _save(path, np.dstack(layers).astype(np.uint8))


def write_shores(path: Path, waters: list) -> None:
    """The water of up to three other ages, one in each colour, as in write_land's red."""
    with ThreadPoolExecutor(3) as pool:
        layers = list(pool.map(into, waters))
    layers += [np.zeros_like(layers[0])] * (3 - len(layers))
    _save(path, np.dstack(layers).astype(np.uint8))


def write_cover(path: Path, buildings: list, squares: list[tuple], later: int = 900, old_years: tuple[int, int] = OLD_YEARS, gaps: int = 11,
                neighbours: int = CROWD * 4, fields: list = ()) -> None:
    """From when the ground around a cell was built on, until when, and from when again: red, green, blue as codes of years.

    The first pair is the ancient city's, and the last the one that grew after it and still stands, which is what began
    in the year `later` or after it. `squares` are paved too, each an area with its years. A city that is older than
    OLD_YEARS reach gives its own, and tells the map so in its index. Gaps between the later houses narrower than `gaps`
    cells are paved too. A house counts the `neighbours` nearest houses of its age, which in a city of many ages on the
    same lots must be more, since most of them are its own lot's. `fields`, such as terraces, stay unbuilt in the older
    city up to their edge.
    """
    step = 2 * HALF / COVER_CELLS
    grids = {"old": np.full((COVER_CELLS, COVER_CELLS), np.inf), "end": np.full((COVER_CELLS, COVER_CELLS), -np.inf),
             "new": np.full((COVER_CELLS, COVER_CELLS), np.inf)}
    buildings = [b for b in buildings if b.paved]
    middles = np.array([b.shape.centroid.coords[0] for b in buildings])
    # A farm or a tomb by the road stands in the grass, and paved ground needs neighbours of the same age.
    starts, ends = np.array([b.start for b in buildings]), np.array([b.end for b in buildings])
    old_age = starts < later
    crowded = np.zeros((len(buildings), 2))
    for age in (old_age, ~old_age):
        if not age.any():
            continue
        tree = cKDTree(middles[age])
        away, near = tree.query(middles[age], k=min(neighbours, int(age.sum())))
        first = np.where(away <= 45, starts[age][near], np.inf)
        last = np.where(away <= 45, ends[age][near], -np.inf)
        crowded[age] = np.column_stack([np.sort(first, axis=1)[:, CROWD - 1], -np.sort(-last, axis=1)[:, CROWD - 1]])
    for b, (x, y), (first, last) in zip(buildings, middles, crowded, strict=True):
        column, row = int((x + HALF) // step), int((HALF - y) // step)
        if not np.isfinite(first) or not (0 <= column < COVER_CELLS and 0 <= row < COVER_CELLS):
            continue
        start, end = max(b.start, first), min(b.end, last)
        if b.start < later:
            if b.kind != "ruin":
                grids["old"][row, column] = min(grids["old"][row, column], start)
                grids["end"][row, column] = max(grids["end"][row, column], end)
        else:
            grids["new"][row, column] = min(grids["new"][row, column], start)
    # Yards and streets belong to the houses around them, up to about 25 metres.
    reach = np.hypot(*np.mgrid[-2:3, -2:3]) <= 2.3
    old = ndimage.minimum_filter(grids["old"], footprint=reach, mode="nearest")
    end = ndimage.maximum_filter(grids["end"], footprint=reach, mode="nearest")
    new = ndimage.minimum_filter(grids["new"], footprint=reach, mode="nearest")
    # Squares between the houses are paved too. Parks come from the map's green land, which the page draws over this.
    old, new = (_closed(g, size) for g, size in ((old, 7), (new, gaps)))
    end = -_closed(-end, 7)
    for shape, start, finish in squares:
        inside = mask([shape])
        if start < later:
            old[inside] = np.minimum(old[inside], start)
            end[inside] = np.maximum(end[inside], finish)
        else:
            new[inside] = np.minimum(new[inside], start)
    if fields:
        inside = mask(list(fields))
        old[inside], end[inside] = np.inf, -np.inf
    codes = [np.where(np.isfinite(g), year_code(np.where(np.isfinite(g), g, 0), scale), 0) for g, scale in ((old, old_years), (end, old_years), (new, NEW_YEARS))]
    _save(path, np.dstack(codes).astype(np.uint8))


def write_half(root: Path, path: str, kind: str) -> str:
    """A copy of a picture with half its cells each way, for phones, beside it as `<name>-half.webp`. Gives its path.

    Each cell of the copy covers four of the picture's. Codes are picked, never averaged: a cell of `cover` takes the
    codes that most of its four share, or the first in reading order where they are even. Soft masks are averaged. A
    distance into the water is the average too, which is its value at the middle of the copy's cell, so a straight bank
    stays where it was; but where the deepest of the four less KEEP_NARROW is more, it takes that, so that a canal
    narrower than two cells stays whole instead of breaking into dashes. The alpha of `land` holds the strips of polders
    as codes, and is picked.
    """
    if kind not in ("codes", "land", "distances"):
        raise ValueError(f"no way to halve a picture of {kind}")
    pixels = np.asarray(Image.open(root / path))
    rows, columns, channels = pixels.shape
    blocks = pixels.reshape(rows // 2, 2, columns // 2, 2, channels).transpose(0, 2, 1, 3, 4).reshape(rows // 2, columns // 2, 4, channels)

    def picked(parts: np.ndarray) -> np.ndarray:
        votes = (parts[:, :, :, None, :] == parts[:, :, None, :, :]).all(axis=-1).sum(axis=-1)
        return np.take_along_axis(parts, votes.argmax(axis=-1)[:, :, None, None], axis=2)[:, :, 0]

    def averaged(parts: np.ndarray) -> np.ndarray:
        return np.rint(parts.astype(float).mean(axis=2))

    def distances(parts: np.ndarray) -> np.ndarray:
        return np.maximum(averaged(parts), parts.max(axis=2).astype(float) - KEEP_NARROW)

    if kind == "codes":
        half = picked(blocks)
    elif kind == "land":
        half = np.dstack([distances(blocks[..., :1]), averaged(blocks[..., 1:3]), *([picked(blocks[..., 3:])] if channels == 4 else [])])
    else:
        half = distances(blocks)
    named = path.removesuffix(".webp") + "-half.webp"
    _save(root / named, half.astype(np.uint8))
    return named


def _closed(grid: np.ndarray, size: int) -> np.ndarray:
    """Years with the gaps filled that are narrower than `size` cells. Infinity is a place without a year."""
    round_ = np.hypot(*np.mgrid[-size // 2 + 1:size // 2 + 1, -size // 2 + 1:size // 2 + 1]) <= size / 2
    return ndimage.maximum_filter(ndimage.minimum_filter(grid, footprint=round_, mode="nearest"), footprint=round_, mode="nearest")


def _save(path: Path, pixels: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels).save(path, lossless=True, quality=100, method=4, exact=True)
