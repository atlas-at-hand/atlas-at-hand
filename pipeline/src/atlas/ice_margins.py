"""Ice margins mapped from evidence, which take the place of ICE-7G_NA's own edges where they cover a slice.

Three sources give the extent of ice sheets as polygons through time: NADI-1 for North America
(every 0.5 ka from 25 to 1 ka), DATED-1 for Britain, Ireland, Scandinavia and the Barents and Kara
Seas (every 1 ka from 25 to 10 ka) and PaleoGrIS 1.0 for Greenland (13 isochrones from 14 to 6.5 ka,
and the extent at the Last Glacial Maximum). Each is drawn on one grid of 5 km in the north polar
Lambert projection, DATED-1's own. Between two of a source's slices the margin moves in a straight
line: the signed distances to the two margins are blended by time, and ice lies where the blend is
inside (`at`). A source speaks for its domain, the land and sea within DOMAIN_KM of any ice it ever
shows, except where the model has ice today, and only for ages within its slices. There its ice
takes the place of the model's; where two domains meet, either source's ice counts. Elsewhere, as in
Iceland, Antarctica, Patagonia and the mountains, the model's edges stay.

PaleoGrIS's isochrones count as the middle of the window their names give (14-13 as 13.5 ka). Its
extent at the Last Glacial Maximum is taken halfway between the minimum and the maximum of its review
of the literature, from 25 to 19 ka, and its last extent, 7-6.5 ka, holds down to 0.5 ka. From 10.5-10 ka on, its polygons are maximum extents joined
with today's ice, as its readme says.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.enums import MergeAlg
from rasterio.features import rasterize
from rasterio.warp import transform as reproject_points
from scipy import ndimage

from atlas.fetch import load_lock, raw_path
from atlas.importers import dated1, nadi1, paleogris
from atlas.paths import SOURCES_DIR

WORK_CRS = dated1.CRS
CELL_M = 5000.0
# How far beyond any ice it shows a source speaks for, in kilometres.
DOMAIN_KM = 150.0
# A slice of the model counts as one of a source's when this close to it, in ka.
NEAR_KA = 0.25
# The ages, in ka, between which PaleoGrIS's extent at the Last Glacial Maximum holds, as far back as NADI-1 and DATED-1 go.
GREENLAND_LGM_KA = (19.0, 25.0)
# PaleoGrIS's last extent, near today's, holds down to this age, in ka. The model's Greenland grows
# again after 6.5 ka, by about 115,000 km² by 6 ka, while the ice lay behind today's margin then.
GREENLAND_LAST_KA = 0.5

SOURCE_IDS = (nadi1.SOURCE_ID, dated1.SOURCE_ID, paleogris.SOURCE_ID)
ATTRIBUTION = ("Ice margins: Dalton et al. 2023 (NADI-1, CC BY 4.0), Hughes et al. 2015 (DATED-1, CC BY 3.0) "
               "and Leger et al. 2024 (PaleoGrIS 1.0, CC BY 4.0), changed")

Record = list[np.ndarray]  # the rings of one shapefile record, in metres in WORK_CRS


def records(raw: Sequence[tuple[np.ndarray, ...]], crs: str) -> list[Record]:
    """The rings of each record, moved to WORK_CRS."""
    out = []
    for rings in raw:
        if crs == WORK_CRS:
            out.append([np.asarray(r[:, :2], float) for r in rings])
            continue
        joined = np.concatenate(rings)
        x, y = reproject_points(crs, WORK_CRS, joined[:, 0].tolist(), joined[:, 1].tolist())
        moved = np.column_stack([x, y])
        out.append(np.split(moved, np.cumsum([len(r) for r in rings])[:-1]))
    return out


@dataclass
class Grid:
    """A window of the 5 km grid, north up."""

    transform: Affine
    shape: tuple[int, int]

    @staticmethod
    def around(layer: Sequence[Record], margin_m: float) -> Grid:
        points = np.concatenate([ring for record in layer for ring in record])
        (x0, y0), (x1, y1) = points.min(axis=0), points.max(axis=0)
        x0, y0 = np.floor((x0 - margin_m) / CELL_M) * CELL_M, np.floor((y0 - margin_m) / CELL_M) * CELL_M
        x1, y1 = np.ceil((x1 + margin_m) / CELL_M) * CELL_M, np.ceil((y1 + margin_m) / CELL_M) * CELL_M
        return Grid(Affine(CELL_M, 0, x0, 0, -CELL_M, y1), (int((y1 - y0) / CELL_M), int((x1 - x0) / CELL_M)))

    def burn(self, layer: Sequence[Record]) -> np.ndarray:
        """Cells whose centres lie inside a record: inside an odd number of its rings, so holes stay open."""
        out = np.zeros(self.shape, bool)
        for record in layer:
            rings = [ring for ring in record if len(ring) >= 4]
            if not rings:
                continue
            points = np.concatenate(rings)
            (c0, r1), (c1, r0) = (~self.transform @ tuple(points.min(axis=0))), (~self.transform @ tuple(points.max(axis=0)))
            r0, c0 = max(int(np.floor(r0)), 0), max(int(np.floor(c0)), 0)
            r1, c1 = min(int(np.ceil(r1)) + 1, self.shape[0]), min(int(np.ceil(c1)) + 1, self.shape[1])
            if r1 <= r0 or c1 <= c0:
                continue
            count = rasterize([({"type": "Polygon", "coordinates": [ring.tolist()]}, 1) for ring in rings],
                              (r1 - r0, c1 - c0), transform=self.transform @ Affine.translation(c0, r0),
                              fill=0, dtype="uint16", merge_alg=MergeAlg.add)
            out[r0:r1, c0:c1] |= (count % 2).astype(bool)
        return out

    def outline(self, layer: Sequence[Record]) -> np.ndarray:
        """Cells inside any ring, holes and all, in one pass."""
        rings = [{"type": "Polygon", "coordinates": [ring.tolist()]} for record in layer for ring in record if len(ring) >= 4]
        return rasterize([(r, 1) for r in rings], self.shape, transform=self.transform, fill=0, dtype="uint8").astype(bool)

    def cells(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The row and column of each point, and whether it lies in the window."""
        col, row = ~self.transform @ (x, y)
        row, col = np.floor(row).astype(int), np.floor(col).astype(int)
        inside = (row >= 0) & (row < self.shape[0]) & (col >= 0) & (col < self.shape[1])
        return np.clip(row, 0, self.shape[0] - 1), np.clip(col, 0, self.shape[1] - 1), inside


def signed_distance(mask: np.ndarray) -> np.ndarray:
    """Cells to the margin: positive inside the ice, negative outside."""
    return ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)


@dataclass
class Source:
    """A source's extents at its key ages, in ka before 1950, on its own window of the grid."""

    id: str
    keys: dict[float, Callable[[], np.ndarray]]  # age to a function that gives the mask
    grid: Grid
    domain: np.ndarray
    _masks: dict[float, np.ndarray] = field(default_factory=dict)

    def mask(self, key: float) -> np.ndarray:
        if key not in self._masks:
            self._masks[key] = self.keys[key]()
        return self._masks[key]

    def covers(self, age_ka: float) -> bool:
        return min(self.keys) - NEAR_KA <= age_ka <= max(self.keys) + NEAR_KA

    def at(self, age_ka: float) -> np.ndarray:
        """The extent at an age within the source's range, moved in a straight line between its key ages."""
        ages = sorted(self.keys)
        near = min(ages, key=lambda a: abs(a - age_ka))
        if abs(near - age_ka) <= 1e-6 or age_ka <= ages[0] or age_ka >= ages[-1]:
            return self.mask(near)
        young = max(a for a in ages if a < age_ka)
        old = min(a for a in ages if a > age_ka)
        share = (age_ka - young) / (old - young)
        return (1 - share) * signed_distance(self.mask(young)) + share * signed_distance(self.mask(old)) > 0


def _source(source_id: str, layers: dict[float, list[Record]] | dict[float, Callable[[Grid], np.ndarray]],
            outline: list[Record]) -> Source:
    grid = Grid.around(outline, (DOMAIN_KM + 50) * 1000)
    ever = grid.outline(outline)
    domain = ndimage.distance_transform_edt(~ever) * CELL_M <= DOMAIN_KM * 1000
    keys = {age: (lambda g=geoms: g(grid)) if callable(geoms) else (lambda g=geoms: grid.burn(g)) for age, geoms in layers.items()}
    return Source(source_id, keys, grid, domain)


def _files(data_dir: Path, source_id: str) -> dict[str, Path]:
    lock = load_lock(SOURCES_DIR, source_id)
    files = {f.name: raw_path(data_dir, f.sha256) for f in lock.files} if lock else {}
    if not files or not all(path.exists() for path in files.values()):
        raise RuntimeError(f"run atlas fetch {source_id} first")
    return files


def load(data_dir: Path) -> list[Source]:
    """The three sources, each on its own window of the grid."""
    path = _files(data_dir, nadi1.SOURCE_ID)[nadi1.FILE]
    layers = {age: records(nadi1.read(path, age), nadi1.CRS) for age in nadi1.AGES_KA}
    sources = [_source(nadi1.SOURCE_ID, layers, [r for rs in layers.values() for r in rs])]

    path = _files(data_dir, dated1.SOURCE_ID)[dated1.FILE]
    layers = {age: records(dated1.read(path, age), dated1.CRS) for age in dated1.AGES_KA}
    sources.append(_source(dated1.SOURCE_ID, layers, [r for rs in layers.values() for r in rs]))

    files = _files(data_dir, paleogris.SOURCE_ID)
    greenland: dict[float, object] = {
        (old + young) / 2: records(paleogris.read(files, paleogris.window_name(name)), paleogris.CRS)
        for name, (old, young) in paleogris.WINDOWS.items()}
    greenland[GREENLAND_LAST_KA] = greenland[min(greenland)]
    least, most = (records(paleogris.read(files, name), paleogris.CRS) for name in paleogris.LGM)
    for age in GREENLAND_LGM_KA:
        # Halfway between the least and the most extent of the review.
        greenland[age] = lambda grid: signed_distance(grid.burn(least)) + signed_distance(grid.burn(most)) > 0
    outline = [r for rs in greenland.values() if not callable(rs) for r in rs] + most
    sources.append(_source(paleogris.SOURCE_ID, greenland, outline))
    return sources


@dataclass
class Margins:
    """The sources, and where the cells of a north-up grid from 180°W lie on each source's window."""

    sources: list[Source]
    cells: list[tuple[np.ndarray, np.ndarray, np.ndarray]]  # per source: row, column, inside, for every grid cell

    @staticmethod
    def on(sources: list[Source], shape: tuple[int, int]) -> Margins:
        lat = 90 - (np.arange(shape[0]) + 0.5) * 180 / shape[0]
        lon = -180 + (np.arange(shape[1]) + 0.5) * 360 / shape[1]
        rows = lat > 30
        lons, lats = np.meshgrid(lon, lat[rows])
        x, y = reproject_points("EPSG:4326", WORK_CRS, lons.ravel().tolist(), lats.ravel().tolist())
        x, y = np.asarray(x), np.asarray(y)
        cells = []
        for source in sources:
            row, col, inside = source.grid.cells(x, y)
            full = np.zeros(shape, bool)
            full[: rows.sum()] = inside.reshape(lons.shape)
            r, c = np.zeros(shape, int), np.zeros(shape, int)
            r[: rows.sum()], c[: rows.sum()] = row.reshape(lons.shape), col.reshape(lons.shape)
            cells.append((r, c, full))
        return Margins(sources, cells)

    def apply(self, ice: np.ndarray, age_ka: float | None, today: np.ndarray) -> np.ndarray:
        """The model's ice with the evidence's in its place, wherever a source covers the age. `today` is the model's ice of today."""
        if age_ka is None:
            return ice
        spoken = np.zeros(ice.shape, bool)
        evidence = np.zeros(ice.shape, bool)
        for source, (row, col, inside) in zip(self.sources, self.cells, strict=True):
            if not source.covers(age_ka):
                continue
            here = inside & source.domain[row, col] & ~today
            spoken |= here
            evidence |= here & source.at(age_ka)[row, col]
        return np.where(spoken, evidence, ice)
