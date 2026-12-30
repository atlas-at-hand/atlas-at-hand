"""What the land looked like: today's satellite picture plus the change in colour since each date.

`atlas derive late-quaternary-environment-4` writes one product. Like the terrain, it
has a modern part that every date shares (a satellite picture without the sea, cut into
tiles) and a small grid per date that the renderer adds to it. The change is the
difference between two estimated colours, one from the climate and vegetation of the
date and one from today's, so the detail of the picture stays. Where farmland and towns came
later than the date, a second grid holds what grew there instead (atlas.derivations.farmland).

Other derivations change the picture by place and time, each with its sources in its own docstring: the green Sahara
(atlas.derivations.green_sahara), the ice-age desert and steppe (atlas.derivations.ice_age_desert and ice_age_steppe),
reservoirs before their dams (atlas.derivations.reservoirs) and farmland (atlas.derivations.farmland).
"""

from __future__ import annotations

import io
import json
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, replace
from itertools import repeat
from pathlib import Path

import numpy as np
from affine import Affine
from PIL import Image, ImageDraw
from rasterio.features import rasterize
from scipy.fft import irfft, rfft
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, gaussian_filter1d, label
from scipy.spatial import cKDTree

from atlas import compressed
from atlas.catalogue import Product, Snapshot, Uncertainty, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations import farmland, green_sahara, ice_age_desert, ice_age_steppe, reservoirs, shores
from atlas.derivations.common import product_common, publish, resolution_m
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.gebco_stream import half_minute_path
from atlas.grids import mean_blocks
from atlas.importers import beyer, blue_marble, hyde
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source
from atlas.surface import write_cog
from atlas.terrain_tiles import BORDER, MIPMAPS, TILE

PRODUCT_ID = "landscape"
INDEX = f"{PRODUCT_ID}/picture.json"
TRANSFORM = Affine(0.5, 0, -180, 0, -0.5, 90)
LEVELS = 3
# Pixels of the picture per pixel of each overview, coarse first.
OVERVIEWS = (20, 10)
QUALITY = 82
# A grid holds the change in a colour as this plus the change.
ZERO = 128
LAKE = (34, 66, 88)
# How much greener than red the shallow water of the Aral Sea is, in bytes.
GREEN = 8
# The fewest pixels of the picture that such a lake has. One covers about 2.4 square kilometres there.
LAKE_PIXELS = 200
# Red, green and blue together, below which a pixel at the shore is partly sea.
DARK = 110
BLACK = 42
# Ground is never this blue on average without snow on part of it.
SNOWY = 115
# The opacity that marks dry land below sea level, which the terrain alone would draw as sea.
DRY = 128
# Every opacity of the picture: full, dry land, and reservoirs by the date of their dam.
OPACITIES = (255, DRY, *(255 - round(short * 255) for short in reservoirs.SHORT.values()))
# Ground behind dikes that the heights join to the ocean: the North Sea coast from Flanders to Jutland, and the Po delta.
# Longitude and latitude along the dikes, closed over higher ground.
DIKED = (
    ((2.55, 51.08), (3.2, 51.34), (3.45, 51.54), (3.7, 51.7), (4.0, 51.95), (4.4, 52.3), (4.6, 52.6), (4.72, 52.95), (5.05, 52.95),
     (5.4, 53.08), (5.4, 53.22), (5.9, 53.39), (6.2, 53.41), (6.85, 53.45), (7.0, 53.3), (7.2, 53.23), (7.1, 53.35), (7.1, 53.6),
     (7.8, 53.7), (8.05, 53.6), (8.1, 53.42), (8.3, 53.4), (8.28, 53.6), (8.5, 53.55), (8.55, 53.85), (8.75, 53.88), (9.0, 53.9),
     (8.85, 54.1), (8.62, 54.3), (8.95, 54.47), (8.8, 54.6), (8.65, 54.8), (8.65, 55.1), (8.62, 55.3), (9.1, 55.3), (9.9, 53.5),
     (7.6, 52.7), (6.0, 51.6), (3.5, 50.7)),
    ((12.25, 44.4), (12.3, 44.8), (12.5, 44.95), (12.35, 45.15), (12.2, 45.25), (12.1, 45.6), (11.6, 45.4), (11.4, 44.7)),
)
# How much each number of beyer.CLIMATE counts when looking for similar places, and how many are averaged.
WEIGHTS = np.array([1.2, 0.6, 1.5, 1.0, 1.0, 0.6], np.float32)
# The same without the plants, for land whose plants the model has wrong.
CLIMATE_ONLY = WEIGHTS * [1, 1, 0, 0, 1, 1]
NEIGHBOURS = 40
# How much trees count, from none (0) over scattered (0.5) to a forest (1), by the model's biomes, and how much distance does, in
# radii of the Earth. Without the first, a forest took the colour of steppe with the same rain, and without the second Pakistan took
# the red of Australia.
TREES = np.zeros(29, np.float32)
TREES[1:12] = 1
TREES[[12, 15, 16, 17, 18]] = 0.5
TREE_WEIGHT, DISTANCE_WEIGHT = 1.5, 1.0
# The model changes from forest to steppe between one cell and the next. Trees thin out over more of them, in rows.
TREE_LINE = 2
# The woods still standing around a cell are the darkest twentieth of its land. They count
# from the first number of `trees`, in full from the second, for the date and for today's climate. Without the second the steppe on the
# Black Sea, where the model has scattered trees 7,000 years ago, took the colour of woods.
WOODS, WOODED, WOODED_NOW = 0.05, (0.1, 0.2), (0.3, 0.45)
ATTRIBUTION = (
    "Satellite picture: NASA Earth Observatory; Vegetation: Beyer et al. 2020 (CC BY 4.0), changed; "
    "Farmland: Klein Goldewijk 2024 (HYDE 3.3, CC BY 4.0), changed; "
    "Dams: Lehner et al. 2024 (CC BY 4.0), changed; "
    "Ice-age edge of the Sahara: Collins et al. 2013 (CC BY 3.0), changed; "
    "Ice-age trees: Kern et al. 2025, Herzschuh et al. 2025 and BIOME 6000 (CC BY 4.0), changed; "
    "Green Sahara: Solano et al. 2026 (NAMPHORA, CC BY 4.0) and BIOME 6000 (CC BY 4.0), changed"
)
METHOD = (
    "A satellite picture of today's land in summer (July in the north, January in the south, blended across the "
    "tropics) plus the change in colour since the date. The colour of a half-degree cell is estimated from its rain, "
    "temperature, leaf area, plant growth and trees, as the mean of the 40 places today, with hardly any farmland, that are "
    "most alike and not too far away. The change is the estimate for the date minus the estimate for the present. "
    "Where less land was farmed or built on than in the picture (HYDE 3.3), the estimate takes the place of the picture, fields and all, by "
    "the share of today's farmland that came later, but where trees grew it is no paler than the woods still standing nearby, and where more was, the colour moves to the colour of farmland. In deserts farmland keeps its colour, since most of it lies on river "
    "plains that were green before. Land that the sea "
    "covers today, by the atlas's terrain, has no picture, so its colour is the estimate, blended with the nearest land. Dry "
    "land below sea level is taken from the picture too. Today's water in the Aral Sea and Lake Sarykamysh, whose shores the atlas draws for every date, gives way to the colour of the ground beside it. Every date shows "
    "the nearest slice, 1,000 years apart, with more of them since 500 CE. Reservoirs give way to the colour of the land around them on dates before their dam (Lehner et al. 2024). Ice comes from the chosen reconstruction, with the corners of its one-degree cells rounded off. Where that ice is still there "
    "today, the satellite picture shows it. "
    "The climate model keeps the southern edge of the Sahara where it is today, so from 22,000 to 15,000 years ago its rain and plants "
    "are moved south between the Atlantic and the Nile, by as much as the dust in sediment cores off West Africa shows (Collins et al. "
    "2013): about 4 degrees at the height of the ice age, and up to 6 degrees 16,000 years ago. "
    "It also covers ice-age Europe and western Siberia in forest, where pollen shows mostly open land. So from 22,000 to 10,000 years ago "
    "only part of its forest stays there: the trees that pollen shows (Kern et al. 2025, Herzschuh et al. 2025), as a share of those around "
    "the same site 7,000 years ago, when forests were widest. The rest takes the colour of today's treeless places with the same warmth and "
    "rain. Where there is no such site, the kind of plant cover at other pollen sites counts (BIOME 6000)."
)
UNCERTAINTY = (
    "This is what the land may have looked like, not a record of it. The vegetation is a model's, and it is "
    "natural. How much land was farmed is itself an estimate, and a rough one before 1700. Where it replaces farmland, the picture has "
    "no detail but the relief. Small reservoirs, and those without a known year or height, show at every date. "
    "The ice-age edge of the Sahara is known to about 3 degrees of latitude, from West Africa only. Old dunes support it as far east as the Nile. "
    "How many trees ice-age Europe had is debated. The pollen figures used here give about 15 percent of the land, and other methods up to a "
    "third. There are few sites in the east of Europe and hardly any near the Urals. "
    "The green Sahara rests on 49 pollen sites of 6,000 years ago (26 from NAMPHORA, 23 from BIOME 6000), most of them in the Sahel, the Senegal, the Acacus "
    "and the Ennedi. Between them the colour is interpolated, across wide gaps with no site: much of Libya, Egypt and Mauritania, "
    "and Sudan between the Nile and the Ethiopian Highlands. Arabia has the timing of the Sahara. At most 10 dated pollen sites in the Sahara count at one time, so the timing is coarse. None is older than 12,000 years, "
    "so before then the Sahara is as the model has it. Of the Sahara's lakes only Lake Chad is drawn."
)
METHOD += (
    " The climate model misses the green Sahara, so northern Africa and Arabia (14 N to 31 N, fading out to 11 N and 35 N) follow "
    "pollen instead. Each pollen sample of 6,000 years ago (NAMPHORA, Solano et al. 2026) takes the colour and the plant cover "
    "of the 8 places today whose pollen is most like it (the modern analogue technique), and counts less when none is close. "
    "Sites of BIOME 6000 of that time add the colour of today's sites of the same biome, or for desert their own colour today. "
    "Between the sites the colour is a mean of theirs weighted by distance, which counts three times as far from east to west "
    "as from south to north. High mountains and Iran keep the model's colour. Other dates are blends with the model's landscape, "
    "and from 7 N northwards none is drier than today while the Sahara was greener. The share is the number of dated pollen sites in the Sahara north of 18 N whose pollen "
    "includes plants of the Sahel or the Sudan, compared with 6,000 years ago, and at most that. From 11,500 to 5,500 years "
    "ago Lake Chad fills its basin up to its highest shore at 325 m (Schuster et al. 2005, Leblanc et al. 2006). The lake fell "
    "about 5,000 years ago (Armitage et al. 2015, doi:10.1073/pnas.1417655112), between two slices."
)


def is_water(picture: np.ndarray) -> np.ndarray:
    """Open water is dark and bluer than it is red, or darker than any forest."""
    red, blue = picture[..., 0].astype(np.int16), picture[..., 2].astype(np.int16)
    light = picture.sum(axis=-1, dtype=np.int16)
    return ((blue > red + 4) & (light < DARK)) | (light < BLACK)


def summer(january: np.ndarray, july: np.ndarray) -> np.ndarray:
    """July in the north and January in the south, blended between 8 N and 8 S. In strips, to save memory."""
    height = january.shape[0]
    out = np.empty_like(july)
    for start in range(0, height, 540):
        rows = slice(start, min(start + 540, height))
        latitude = 90 - (np.arange(rows.start, rows.stop) + 0.5) / height * 180
        share = np.clip((latitude + 8) / 16, 0, 1).astype(np.float32)[:, None, None]
        out[rows] = np.rint(july[rows] * share + january[rows] * (1 - share))
    return out


def reduce(picture: np.ndarray, factor: int) -> np.ndarray:
    """The mean of each factor x factor block of a picture of bytes."""
    if factor == 1:
        return picture
    height, width = picture.shape[:2]
    return np.asarray(Image.fromarray(picture).resize((width // factor, height // factor), Image.Resampling.BOX))


def enlarge(grid: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """A smooth, larger version of a grid with three numbers per cell."""
    bands = [Image.fromarray(grid[..., band].astype(np.float32)).resize(shape[::-1], Image.Resampling.BICUBIC) for band in range(3)]
    return np.stack([np.asarray(band) for band in bands], axis=-1)


def smooth(grid: np.ndarray, size: float) -> np.ndarray:
    """Blur a global grid by `size` rows. Columns draw together towards the poles, so there the blur takes in more of them."""
    out = gaussian_filter1d(grid, size, axis=0, mode="nearest")
    height, width = grid.shape[:2]
    frequency = np.fft.rfftfreq(width)
    # In strips, to save memory. A row is a circle, so its blur is a product of transforms.
    for start in range(0, height, 180):
        rows = np.arange(start, min(start + 180, height))
        across = size / np.maximum(np.sin((rows + 0.5) / height * np.pi), 0.05)
        kept = np.exp(-2 * (np.pi * across[:, None] * frequency) ** 2).astype(np.float32)
        out[rows] = irfft(rfft(out[rows], axis=1) * kept[..., None], n=width, axis=1)
    return out


def trees(slice_: beyer.Slice) -> np.ndarray:
    """How wooded the land around each cell is."""
    land = vegetated(slice_).astype(np.float32)[..., None]
    return smooth(TREES[slice_.biome][..., None] * land, TREE_LINE) / np.maximum(smooth(land, TREE_LINE), 1e-6)


@dataclass(frozen=True)
class Palette:
    """Colours of some of today's land by climate, vegetation and place."""

    tree: cKDTree
    mean: np.ndarray
    spread: np.ndarray
    colours: np.ndarray
    weights: np.ndarray
    tree_weight: float

    @staticmethod
    def scaled(climate: np.ndarray) -> np.ndarray:
        # Rain and growth vary over orders of magnitude, so differences between dry places count for more.
        return np.concatenate([np.sqrt(np.maximum(climate[..., :2], 0)), climate[..., 2:3],
                               np.sqrt(np.maximum(climate[..., 3:4], 0)), climate[..., 4:]], axis=-1)

    @staticmethod
    def place(slice_: beyer.Slice, where: np.ndarray, mean: np.ndarray, spread: np.ndarray,
              weights: np.ndarray, tree_weight: float) -> np.ndarray:
        row, column = np.nonzero(where)
        latitude, longitude = np.radians(90 - (row + 0.5) / 2), np.radians((column + 0.5) / 2 - 180)
        on_globe = np.stack([np.cos(latitude) * np.cos(longitude), np.cos(latitude) * np.sin(longitude), np.sin(latitude)], axis=1)
        return np.concatenate([(Palette.scaled(slice_.climate[where]) - mean) / spread * weights,
                               tree_weight * trees(slice_)[where], DISTANCE_WEIGHT * on_globe], axis=1)

    @classmethod
    def learn(cls, slice_: beyer.Slice, colours: np.ndarray, where: np.ndarray,
              weights: np.ndarray = WEIGHTS, tree_weight: float = TREE_WEIGHT) -> "Palette":
        climate = cls.scaled(slice_.climate[where])
        mean, spread = climate.mean(axis=0), np.maximum(climate.std(axis=0), 1e-6)
        return cls(cKDTree(cls.place(slice_, where, mean, spread, weights, tree_weight)), mean, spread, colours[where], weights, tree_weight)

    def colour(self, slice_: beyer.Slice, where: np.ndarray) -> np.ndarray:
        distance, near = self.tree.query(self.place(slice_, where, self.mean, self.spread, self.weights, self.tree_weight), k=min(NEIGHBOURS, len(self.colours)), workers=-1)
        weight = 1 / (distance + 0.15) ** 2
        return (self.colours[near] * weight[..., None]).sum(axis=1) / weight.sum(axis=1)[:, None]


def vegetated(slice_: beyer.Slice) -> np.ndarray:
    return np.isfinite(slice_.climate).all(axis=-1) & (slice_.biome != beyer.WATER) & (slice_.biome != beyer.ICE)


def land_share(picture: np.ndarray) -> np.ndarray:
    """The share of every half-degree cell that is land in the picture."""
    return mean_blocks((~is_water(picture)).astype(np.float32), picture.shape[0] // beyer.SHAPE[0])


def land_colours(now: beyer.Slice, picture: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The mean colour of the land in every half-degree cell, and which cells are mostly land without ice or snow."""
    rows, columns = beyer.SHAPE
    k = picture.shape[0] // rows
    land = ~is_water(picture)
    cells = lambda values: values.reshape(rows, k, columns, k, -1).sum(axis=(1, 3), dtype=np.float64)  # noqa: E731
    count = cells(land)[..., 0]
    colours = cells(picture * land[..., None]) / np.maximum(count, 1)[..., None]
    return colours.astype(np.float32), vegetated(now) & (count > 0.6 * k * k) & (colours.min(axis=-1) < SNOWY)


def woods(picture: np.ndarray, now: beyer.Slice) -> np.ndarray:
    """The colour of the woods that still stand in and around every half-degree cell."""
    rows, columns = beyer.SHAPE
    k = picture.shape[0] // rows
    colour, land = np.zeros((rows, columns, 3), np.float32), np.zeros((rows, columns), np.int32)
    # Row by row, to save memory.
    for row in range(rows):
        cells = picture[row * k : (row + 1) * k].reshape(k, columns, k, 3).transpose(1, 0, 2, 3).reshape(columns, k * k, 3)
        light = np.where(is_water(cells), np.inf, cells.sum(axis=-1, dtype=np.float32))
        land[row] = np.isfinite(light).sum(axis=-1)
        order = light.argsort(axis=-1)[..., None]
        count = np.maximum(np.ceil(land[row] * WOODS), 1)[:, None]
        darkest = np.arange(k * k) < count
        colour[row] = (np.take_along_axis(cells, order, axis=1) * darkest[..., None]).sum(axis=1) / count
    known = (vegetated(now) & (land > 0.6 * k * k)).astype(np.float32)[..., None]
    total, weight = np.zeros_like(colour), np.full(known.shape, 1e-6, np.float32)
    for size, part in ((1.5, 1.0), (5, 0.001)):
        total += part * smooth(colour * known, size)
        weight += part * smooth(known, size)
    return total / weight


def wooded(colour: np.ndarray, slice_: beyer.Slice, now: beyer.Slice, standing: np.ndarray) -> np.ndarray:
    """An estimate that is no paler than the woods `standing` nearby where trees grew. The places without farmland that the
    estimate learns from are often too dry or steep for it, and paler than the woods that farmland replaced."""
    share = 1.0
    for at, (none, full) in ((slice_, WOODED), (now, WOODED_NOW)):
        share = share * np.clip((trees(at) - none) / (full - none), 0, 1)
    paler = colour.sum(axis=-1, keepdims=True) > standing.sum(axis=-1, keepdims=True)
    return np.where(paler, colour + (standing - colour) * share, colour)


def estimate(palette: Palette, slice_: beyer.Slice) -> np.ndarray:
    """The colour of every half-degree cell. Cells without vegetation take a mean of those around them, the near ones first."""
    known = vegetated(slice_)
    out = np.zeros((*beyer.SHAPE, 3), np.float32)
    out[known] = palette.colour(slice_, known)
    nearest = distance_transform_edt(~known, return_distances=False, return_indices=True)
    share = known.astype(np.float32)[..., None]
    total, weight = out[tuple(nearest)] * 1e-6, np.full(share.shape, 1e-6, np.float32)
    for size, part in ((1.5, 1.0), (5, 0.03), (15, 0.001)):
        total += part * smooth(out * share, size)
        weight += part * smooth(share, size)
    return smooth(np.where(share > 0, out, total / weight), 0.7)


def open_land(now: beyer.Slice, colours: np.ndarray, good: np.ndarray) -> Palette:
    """The colours of today's land without trees by its warmth and rain alone, in `good` places."""
    return Palette.learn(now, colours, good & (trees(now)[..., 0] < 0.1), CLIMATE_ONLY, 0)


def below_sea(heights: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Where today's surface, the top of the ice included, lies below the sea, on the picture's grid."""
    factor = heights.shape[0] // shape[0]
    return np.concatenate([mean_blocks(np.asarray(heights[start : start + 540 * factor]), factor) <= 0
                           for start in range(0, heights.shape[0], 540 * factor)])


def hollows(sea: np.ndarray) -> np.ndarray:
    """The parts below sea level that are cut off from the ocean."""
    parts, _ = label(sea)
    sizes = np.bincount(parts.ravel())
    sizes[0] = 0
    return sea & (parts != sizes.argmax())


def diked(shape: tuple[int, int]) -> np.ndarray:
    image = Image.new("1", shape[::-1])
    scale = shape[0] / 180
    for ring in DIKED:
        ImageDraw.Draw(image).polygon([((x + 180) * scale, (90 - y) * scale) for x, y in ring], fill=1)
    return np.asarray(image)


def dry_land(picture: np.ndarray, sea: np.ndarray) -> np.ndarray:
    """Ground below sea level that is dry in the picture, such as the Qattara Depression and the Dutch polders.

    Land is never bluer than red or green, and clear water always is. Muddy water at a river's mouth is as brown as
    land, so ground joined to the ocean counts only where dikes are known. Strips along the shore are left out,
    since there the picture and the terrain only differ in where the coast runs.
    """
    out = np.zeros(sea.shape, bool)
    low, behind = hollows(sea), diked(sea.shape)
    for start in range(0, sea.shape[0], 720):
        top, bottom = max(0, start - 8), min(sea.shape[0], start + 728)
        here = picture[top:bottom].astype(np.int16)
        ground = (here[..., 2] < here[..., 0]) & (here[..., 2] < here[..., 1]) & (here.sum(axis=-1) > 2 * BLACK)
        under = low[top:bottom]
        found = binary_opening(ground & under, np.ones((3, 3)), iterations=3)
        # Back out to the rim of the hollow, over ground that is not water.
        found = binary_dilation(found, np.ones((3, 3)), iterations=6, mask=under & (here[..., 2] < here[..., 0]))
        # Behind a dike all is ground that is not plainly water. The terrain is finer than the picture and
        # dips below the sea within pixels that do not.
        found |= behind[top:bottom] & ~is_water(picture[top:bottom])
        out[start : start + 720] = found[start - top :][: min(720, sea.shape[0] - start)]
    return out


def lake_beds(picture: np.ndarray, heights: np.ndarray, regions: list[shores.Region]) -> np.ndarray:
    """The water of today in lakes whose shores the atlas draws for every date (`content/shores/`), such as the Aral Sea. The picture needs the
    ground there, since the lake was larger, smaller or elsewhere on other dates."""
    out = np.zeros(picture.shape[:2], bool)
    size = 180 / picture.shape[0]
    factor = heights.shape[0] // picture.shape[0]
    for region in regions:
        if region.natural_earth is None or region.natural_earth.lakes is None:
            continue
        west, south, east, north = region.box
        rows = slice(round((90 - north) / size), round((90 - south) / size))
        columns = slice(round((west + 180) / size), round((east + 180) / size))
        here = picture[rows, columns].astype(np.int16)
        height = mean_blocks(np.asarray(heights[rows.start * factor : rows.stop * factor, columns.start * factor : columns.stop * factor]), factor)
        transform = Affine(size, 0, columns.start * size - 180, 0, -size, 90 - rows.start * size)
        inside = lambda ring: rasterize([{"type": "Polygon", "coordinates": [[*ring, ring[0]]]}], height.shape, transform=transform) > 0  # noqa: E731, B023
        bed = np.zeros(height.shape, bool)
        for lake in region.levels:
            highest = max((level for _, level in lake.levels if not isinstance(level, str)), default=None)
            if highest is not None:
                bed |= inside(lake.area) & (height <= highest)
        # Shallow water is green in the picture, more so than any plants that grow there.
        water = is_water(picture[rows, columns]) | (here[..., 1] > here[..., 0] + GREEN)
        parts, _ = label(water & bed & inside(region.natural_earth.lakes))
        # The small lakes of a delta stay.
        large = np.bincount(parts.ravel()) >= LAKE_PIXELS
        large[0] = False
        out[rows, columns] |= binary_dilation(large[parts], np.ones((3, 3)), iterations=3) & bed
    return out


def without_sea(picture: np.ndarray, sea: np.ndarray, present: np.ndarray) -> np.ndarray:
    """Replace the sea with the land that would be there: the colour of land nearby, and further out the estimate."""
    height, width = picture.shape[:2]
    repeat = 4
    small = reduce(picture, repeat)
    wet = reduce(sea.astype(np.uint8) * 255, repeat) > 0
    # Pixels at the shore mix land and sea, so they say nothing about the land.
    # Snow on an island's hills says nothing about the plain around it.
    land = (~(binary_dilation(wet) | is_water(small) | (small.min(axis=-1) >= SNOWY))).astype(np.float32)[..., None]
    nearby, weight = np.zeros(small.shape, np.float32), np.zeros(land.shape, np.float32)
    for size, share in ((3, 1.0), (12, 0.05)):
        nearby += share * smooth(small * land, size)
        weight += share * smooth(land, size)
    part = weight / (weight + 0.02)
    fill = nearby / np.maximum(weight, 1e-6) * part + enlarge(present, small.shape[:2]) * (1 - part)

    out = np.empty_like(picture)
    edge = 2
    for start in range(0, height, 720):
        stop = min(start + 720, height)
        # A few rows more on both sides, so that strips meet without a seam.
        top, bottom = max(0, start - edge * repeat), min(height, stop + edge * repeat)
        here, under = picture[top:bottom], sea[top:bottom]
        shore = binary_dilation(under, np.ones((3, 3)), iterations=edge) & (here.sum(axis=-1, dtype=np.int16) < DARK)
        filled = enlarge(fill[top // repeat : bottom // repeat], here.shape[:2])
        strip = np.where((under | shore)[..., None], np.clip(np.rint(filled), 0, 255).astype(np.uint8), here)
        strip[is_water(here) & ~under & ~shore] = LAKE
        out[start:stop] = strip[start - top : stop - top]
    return out


def with_dry(picture: np.ndarray, dry: np.ndarray, short: np.ndarray | int = 0) -> np.ndarray:
    """The picture with its opacity: how far it falls short of full marks dry land below the sea, and above it reservoirs."""
    return np.dstack([picture, np.where(dry, DRY, 255 - short).astype(np.uint8)])


def webp(picture: np.ndarray, **options) -> bytes:
    out = io.BytesIO()
    Image.fromarray(picture).save(out, "WEBP", method=6, **options)
    return out.getvalue()


def write_picture(release_dir: Path, picture: np.ndarray, *, tile: int = TILE, border: int = BORDER, levels: int = LEVELS,
                  overviews: tuple[int, ...] = OVERVIEWS, quality: int | None = QUALITY, name: str = PRODUCT_ID) -> str:
    """Overviews, tiles and index of a picture, laid out as atlas.terrain_tiles does. Without a quality they
    are lossless. Each tile is also written as ASTC and EAC with its mipmap levels, for phones that keep it
    compressed (atlas.compressed). Returns the index's path."""
    folder = f"{name}/picture"
    options = {"lossless": True} if quality is None else {"quality": quality}

    def save(path: str, body: bytes) -> None:
        (release_dir / path).parent.mkdir(parents=True, exist_ok=True)
        (release_dir / path).write_bytes(body)

    views = []
    for factor in overviews:
        view = reduce(picture, factor)
        path = f"{folder}/overview-{view.shape[0]}.webp"
        save(path, webp(view, **options))
        views.append({"path": path, "width": view.shape[1], "height": view.shape[0]})
    # The compressed tiles' encoders hold Python's lock, so they run in processes, started without fork, which threads
    # make unsafe.
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("forkserver")) as squeeze:
        for level in range(levels):
            here = reduce(picture, 2 ** (levels - 1 - level))
            height, width = here.shape[:2]
            for row in range(height // tile):
                rows = np.clip(np.arange(row * tile - border, (row + 1) * tile + border), 0, height - 1)
                strip = here[rows[0] : rows[-1] + 1][rows - rows[0]]

                def write(column: int) -> np.ndarray:
                    columns = np.arange(column * tile - border, (column + 1) * tile + border) % width
                    cells = strip[:, columns]
                    save(f"{folder}/{level}/{row}/{column}.webp", webp(cells, **options))
                    return cells

                # Nearly all the time goes to compression, which runs outside Python's lock.
                with ThreadPoolExecutor() as pool:
                    cells = list(pool.map(write, range(width // tile)))
                squeezed = squeeze.map(compressed.picture_tile, cells, repeat(MIPMAPS), repeat(OPACITIES))
                for column, body in enumerate(squeezed):
                    save(f"{folder}/{level}/{row}/{column}.astc.gz", body)
    index = {"tile": tile, "border": border, "rows": picture.shape[0] // 2 ** (levels - 1) // tile, "levels": levels,
             "overviews": views, "tiles": f"{folder}/{{z}}/{{y}}/{{x}}.webp", "own_tiles": None, "own": [],
             "compressed_tiles": f"{folder}/{{z}}/{{y}}/{{x}}.astc.gz"}
    save(f"{name}/picture.json", (json.dumps(index, separators=(",", ":")) + "\n").encode())
    return f"{name}/picture.json"


def change_image(change: np.ndarray, level: np.ndarray | None = None) -> bytes:
    """The change in red, green and blue since present, as a lossless image. The level of a lake of the date, in metres,
    is how much its opacity falls short of full, in steps of green_sahara.LEVEL_STEP."""
    colour = np.clip(np.rint(change) + ZERO, 0, 255).astype(np.uint8)
    if level is None or not level.any():
        return webp(colour, lossless=True, quality=100)
    opacity = 255 - np.rint(level / green_sahara.LEVEL_STEP).astype(np.uint8)
    return webp(np.dstack([colour, opacity]), lossless=True, quality=100, exact=True)


def wild_image(colour: np.ndarray, share: np.ndarray, quality: int | None = 90) -> bytes:
    """What grew where the picture shows later farmland. Its opacity is how much of the picture it replaces."""
    options = {"lossless": True, "quality": 100} if quality is None else {"quality": quality}
    return webp(np.clip(np.rint(np.dstack([colour, share * 255])), 0, 255).astype(np.uint8), exact=True, **options)


@dataclass(frozen=True)
class Date:
    year: int
    # Thousands of years before present, for the climate.
    age_ka: float
    label: str
    unit: str
    folder: str


def dates(epoch: int) -> list[Date]:
    """The slices of the climate model, and more dates since farmland began to spread quickly. Oldest first."""
    slices = [Date(bp_to_astronomical(age, epoch=epoch, unit="ka"), age, str(age), "ka BP", f"{age}ka") for age in beyer.AGES_KA]
    # After the model's present the climate stays as it is.
    more = [Date(year, max(0.0, (epoch - year) / 1000), str(year), "CE", f"{year}ce") for year in farmland.YEARS]
    return sorted(slices + more, key=lambda date: date.year)


def derive(record: SourceRecord, lock: SourceLock, data_dir: Path, release: str) -> list[Product]:
    marble = get_source(blue_marble.SOURCE_ID)
    marble_lock = load_lock(SOURCES_DIR, marble.id)
    if marble_lock is None:
        raise RuntimeError(f"run atlas fetch {marble.id} first")
    root = data_dir / "web" / release
    pictures = [blue_marble.read_picture(raw_path(data_dir, marble_lock.get(name).sha256))
                for name in (blue_marble.JANUARY, blue_marble.JULY)]
    picture = summer(*pictures)
    del pictures
    picture, short = reservoirs.take_out(picture, is_water, reservoirs.load(data_dir))
    source = raw_path(data_dir, lock.get(beyer.FILE).sha256)
    now = beyer.read_slice(source, 0)
    small = reduce(picture, 5)
    colours, good = land_colours(now, small)
    farms = farmland.load(data_dir, land_share(small))
    standing = woods(reduce(picture, 2), now)
    in_use = farms.share(farmland.PICTURE_YEAR)
    palette = Palette.learn(now, colours, good & (in_use < farmland.NATURAL))
    farmed = estimate(Palette.learn(now, colours, good & (in_use > farmland.FARMED)), now)
    present = estimate(palette, now)
    seen = smooth(np.where(good[..., None], colours, present), 0.7)
    heights = np.load(half_minute_path(data_dir, "surface"), mmap_mode="r")
    sea = below_sea(heights, picture.shape[:2])
    dry = dry_land(picture, sea)
    gone = (sea & ~dry) | lake_beds(picture, heights, shores.regions())
    index = write_picture(root, with_dry(without_sea(picture, gone, present), dry, short))
    del picture, short
    sahara = green_sahara.load(data_dir, now, present, heights, farms.share(farmland.PICTURE_YEAR, hyde.IRRIGATED))

    southward = ice_age_desert.load(data_dir)
    steppe = ice_age_steppe.load(data_dir)
    treeless = open_land(now, colours, good & (in_use < farmland.NATURAL))

    names = beyer.biome_names(source) | farmland.CLASSES | green_sahara.CLASSES
    epoch = record.conversion_epoch()
    slices, natural, grew = {}, {}, {}
    for age in beyer.AGES_KA:
        slices[age] = beyer.read_slice(source, age)
        if age in southward:
            slices[age] = ice_age_desert.moved(slices[age], southward[age])
        colour = estimate(palette, slices[age])
        wild = wooded(colour, slices[age], now, standing)
        if age in ice_age_steppe.AGES_KA:
            opened = steppe.opened(age, trees(slices[age])[..., 0])
            share, bare = smooth(opened[..., None], 0.7), estimate(treeless, slices[age])
            colour, wild = (forest + (bare - forest) * share for forest in (colour, wild))
            slices[age] = replace(slices[age], biome=ice_age_steppe.classes(opened, slices[age]))
        natural[age], grew[age] = colour - present, wild
    snapshots = []
    for date in dates(epoch):
        # The climate between two slices lies on a line between them.
        older, newer = math.ceil(date.age_ka), math.floor(date.age_ka)
        part = date.age_ka - newer
        change = natural[newer] * (1 - part) + natural[older] * part
        nearest = round(date.age_ka)
        gone, grown = farms.since(date.year, now.climate[..., 0])
        evened = ice_age_desert.evened() if nearest in southward else np.zeros_like(gone)
        # As smooth as `seen`.
        gone, grown, evened = (smooth(share[..., None].astype(np.float32), 0.7) for share in (gone, grown, evened))
        wild = grew[newer] * (1 - part) + grew[older] * part
        change = change + evened * (present - seen) + grown * (farmed - seen)
        level, classes = None, farms.classes(date.year, slices[nearest].biome)
        gone = gone * (1 - sahara.part(date.age_ka))
        change, level, classes = sahara.change(date.age_ka, change, present, seen), sahara.lake(nearest), sahara.classes(date.age_ka, classes)
        out = root / PRODUCT_ID / date.folder
        out.mkdir(parents=True, exist_ok=True)
        (out / "change.webp").write_bytes(change_image(change, level))
        (out / "wild.webp").write_bytes(wild_image(wild, gone))
        write_cog(out / "biome.tif", classes, TRANSFORM, {
            "source_id": record.id, "classes": ", ".join(f"{value} {name}" for value, name in sorted(names.items()))})
        snapshots.append(Snapshot(year=date.year, original_date=date.label, original_unit=date.unit,
                                  grid=f"{PRODUCT_ID}/{date.folder}/change.webp",
                                  wild=f"{PRODUCT_ID}/{date.folder}/wild.webp", dams=reservoirs.window(date.year), values=f"{PRODUCT_ID}/{date.folder}/biome.tif"))
    sources = [record, marble, ice_age_desert.record(), farmland.record(), reservoirs.record(), *ice_age_steppe.records(), *green_sahara.records()]
    common = product_common(sources, "Beyer et al. 2020, HYDE 3.3, pollen and Blue Marble", PRODUCT_ID, ATTRIBUTION, resolution_m(0.5))
    return publish(root, [Product(
        id=PRODUCT_ID, layer="biome", method=METHOD, legend=(), picture=index,
        values=Values(quantity="surface_class", classes=tuple(ValueClass(value=v, label=n) for v, n in sorted(names.items()))),
        snapshots=tuple(snapshots),
        **common | {"uncertainty": Uncertainty(state="qualitative", text=UNCERTAINTY)},
    )])


STEPS = {"landscape": derive}
