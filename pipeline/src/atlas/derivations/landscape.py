"""What the land looked like: today's satellite picture plus the change in colour since each date.

`atlas derive late-quaternary-environment-4` writes one product. Like the terrain, it
has a modern part that every date shares (a satellite picture without the sea, cut into
tiles) and a small grid per date that the renderer adds to it. The change is the
difference between two estimated colours, one from the climate and vegetation of the
date and one from today's, so the detail of the picture stays.
"""

from __future__ import annotations

import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from affine import Affine
from PIL import Image, ImageDraw
from scipy.fft import irfft, rfft
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, gaussian_filter1d, label
from scipy.spatial import cKDTree

from atlas.catalogue import Product, Snapshot, Uncertainty, ValueClass, Values
from atlas.chronology import bp_to_astronomical
from atlas.derivations import green_sahara, ice_age_desert
from atlas.derivations.common import product_common, publish, resolution_m
from atlas.fetch import SourceLock, load_lock, raw_path
from atlas.gebco_stream import half_minute_path
from atlas.grids import mean_blocks
from atlas.importers import beyer, blue_marble
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source
from atlas.surface import write_cog
from atlas.terrain_tiles import BORDER, TILE

PRODUCT_ID = "landscape"
# Two of its sources state no licence. Without it every source of the landscape allows publishing, and the Sahara stays a desert.
GREEN_SAHARA = True
INDEX = f"{PRODUCT_ID}/picture.json"
TRANSFORM = Affine(0.5, 0, -180, 0, -0.5, 90)
LEVELS = 3
# Pixels of the picture per pixel of each overview, coarse first.
OVERVIEWS = (20, 10)
QUALITY = 82
# A grid holds the change in a colour as this plus the change.
ZERO = 128
LAKE = (34, 66, 88)
# Red, green and blue together, below which a pixel at the shore is partly sea.
DARK = 110
BLACK = 42
# Ground is never this blue on average without snow on part of it.
SNOWY = 115
# The opacity that marks dry land below sea level, which the terrain alone would draw as sea.
DRY = 128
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
NEIGHBOURS = 40
ATTRIBUTION = (
    "Satellite picture: NASA Earth Observatory; Vegetation: Beyer et al. 2020 (CC BY 4.0), changed; "
    "Ice-age edge of the Sahara: Collins et al. 2013 (CC BY 3.0), changed"
)
if GREEN_SAHARA:
    ATTRIBUTION += "; Green Sahara: Hoelzmann et al. 1998, Lézine et al. 2011 and BIOME 6000 (CC BY 4.0), changed"
METHOD = (
    "A satellite picture of today's land in summer (July in the north, January in the south, blended across the "
    "tropics) plus the change in colour since the date. The colour of a half-degree cell is estimated from its rain, "
    "temperature, leaf area and plant growth, as the mean of the 40 places today whose climate and vegetation are "
    "most alike. The change is the estimate for the date minus the estimate for the present. Land that the sea "
    "covers today, by the atlas's terrain, has no picture, so its colour is the estimate, blended with the nearest land. Dry "
    "land below sea level is taken from the picture too. Every date shows "
    "the nearest slice, 1,000 years apart. Ice comes from the chosen reconstruction, with the corners of its one-degree cells rounded off. Where that ice is still there "
    "today, the satellite picture shows it. "
    "The climate model keeps the southern edge of the Sahara where it is today, so from 22,000 to 15,000 years ago its rain and plants "
    "are moved south between the Atlantic and the Nile, by as much as the dust in sediment cores off West Africa shows (Collins et al. "
    "2013): about 4 degrees at the height of the ice age, and up to 6 degrees 16,000 years ago."
)
UNCERTAINTY = (
    "This is what the land may have looked like, not a record of it. The vegetation is a model's, and it is "
    "natural: past farming is not shown, while the picture still holds today's fields, towns and reservoirs. "
    "The ice-age edge of the Sahara is known to about 3 degrees of latitude, from West Africa only. Old dunes support it as far east as the Nile. "
)
if GREEN_SAHARA:
    METHOD += (
        " The climate model misses the green Sahara, so northern Africa and Arabia (10 N to 31 N, fading out to 35 N) follow "
        "evidence instead: a published map of the plant cover 6,000 years ago (Hoelzmann et al. 1998). Each kind of cover has the "
        "colours of today's places whose pollen shows the same cover (BIOME 6000), from drier to wetter in the order of the model's rain. "
        "Other dates are blends with the model's landscape. The share is the number of places north of 18 N with a dated lake "
        "(Lézine et al. 2011) compared with 6,000 years ago, and at most that. From 11,500 to 5,500 years ago Lake Chad fills its basin up "
        "to 325 m, the height that gives the area of that map's lakes there. The lake fell about 5,000 years ago (Armitage et al. 2015, "
        "doi:10.1073/pnas.1417655112), between two slices."
    )
    UNCERTAINTY += (
        "The green Sahara rests on scattered pollen and lake sites. Much of it lies far from any, and Arabia has the timing of the "
        "Sahara. It may have been greener 9,000 years ago than shown. Of its lakes only Lake Chad is drawn."
    )
else:
    UNCERTAINTY += (
        "The model keeps the Sahara a desert 11,000 to 5,000 years ago, when pollen, lakes and archaeology show grassland there."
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


@dataclass(frozen=True)
class Palette:
    """Colours of today's land by climate and vegetation."""

    tree: cKDTree
    mean: np.ndarray
    spread: np.ndarray
    colours: np.ndarray

    @staticmethod
    def place(climate: np.ndarray) -> np.ndarray:
        # Rain and growth vary over orders of magnitude, so differences between dry places count for more.
        return np.concatenate([np.sqrt(np.maximum(climate[..., :2], 0)), climate[..., 2:3],
                               np.sqrt(np.maximum(climate[..., 3:4], 0)), climate[..., 4:]], axis=-1)

    @classmethod
    def learn(cls, climate: np.ndarray, colours: np.ndarray) -> "Palette":
        places = cls.place(climate)
        mean, spread = places.mean(axis=0), np.maximum(places.std(axis=0), 1e-6)
        return cls(cKDTree((places - mean) / spread * WEIGHTS), mean, spread, colours)

    def colour(self, climate: np.ndarray) -> np.ndarray:
        distance, near = self.tree.query((self.place(climate) - self.mean) / self.spread * WEIGHTS,
                                         k=min(NEIGHBOURS, len(self.colours)))
        weight = 1 / (distance + 0.15) ** 2
        return (self.colours[near] * weight[..., None]).sum(axis=1) / weight.sum(axis=1)[:, None]


def vegetated(slice_: beyer.Slice) -> np.ndarray:
    return np.isfinite(slice_.climate).all(axis=-1) & (slice_.biome != beyer.WATER) & (slice_.biome != beyer.ICE)


def land_colours(now: beyer.Slice, picture: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The mean colour of the land in every half-degree cell, and which cells are mostly land without ice or snow."""
    rows, columns = beyer.SHAPE
    k = picture.shape[0] // rows
    land = ~is_water(picture)
    cells = lambda values: values.reshape(rows, k, columns, k, -1).sum(axis=(1, 3), dtype=np.float64)  # noqa: E731
    count = cells(land)[..., 0]
    colours = cells(picture * land[..., None]) / np.maximum(count, 1)[..., None]
    return colours.astype(np.float32), vegetated(now) & (count > 0.6 * k * k) & (colours.min(axis=-1) < SNOWY)


def learn(now: beyer.Slice, colours: np.ndarray, good: np.ndarray) -> Palette:
    return Palette.learn(now.climate[good], colours[good])


def estimate(palette: Palette, slice_: beyer.Slice) -> np.ndarray:
    """The colour of every half-degree cell. Cells without vegetation take a mean of those around them, the near ones first."""
    known = vegetated(slice_)
    out = np.zeros((*beyer.SHAPE, 3), np.float32)
    out[known] = palette.colour(slice_.climate[known])
    nearest = distance_transform_edt(~known, return_distances=False, return_indices=True)
    share = known.astype(np.float32)[..., None]
    total, weight = out[tuple(nearest)] * 1e-6, np.full(share.shape, 1e-6, np.float32)
    for size, part in ((1.5, 1.0), (5, 0.03), (15, 0.001)):
        total += part * smooth(out * share, size)
        weight += part * smooth(share, size)
    return smooth(np.where(share > 0, out, total / weight), 0.7)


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


def with_dry(picture: np.ndarray, dry: np.ndarray) -> np.ndarray:
    return np.dstack([picture, np.where(dry, DRY, 255).astype(np.uint8)])


def webp(picture: np.ndarray, **options) -> bytes:
    out = io.BytesIO()
    Image.fromarray(picture).save(out, "WEBP", method=6, **options)
    return out.getvalue()


def write_picture(release_dir: Path, picture: np.ndarray, *, tile: int = TILE, border: int = BORDER, levels: int = LEVELS,
                  overviews: tuple[int, ...] = OVERVIEWS, quality: int | None = QUALITY, name: str = PRODUCT_ID) -> str:
    """Overviews, tiles and index of a picture, laid out as atlas.terrain_tiles does. Without a quality they
    are lossless. Returns the index's path."""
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
    for level in range(levels):
        here = reduce(picture, 2 ** (levels - 1 - level))
        height, width = here.shape[:2]
        for row in range(height // tile):
            rows = np.clip(np.arange(row * tile - border, (row + 1) * tile + border), 0, height - 1)
            strip = here[rows[0] : rows[-1] + 1][rows - rows[0]]

            def write(column: int) -> None:
                columns = np.arange(column * tile - border, (column + 1) * tile + border) % width
                save(f"{folder}/{level}/{row}/{column}.webp", webp(strip[:, columns], **options))

            # Nearly all the time goes to compression, which runs outside Python's lock.
            with ThreadPoolExecutor() as pool:
                list(pool.map(write, range(width // tile)))
    index = {"tile": tile, "border": border, "rows": picture.shape[0] // 2 ** (levels - 1) // tile, "levels": levels,
             "overviews": views, "tiles": f"{folder}/{{z}}/{{y}}/{{x}}.webp", "own_tiles": None, "own": []}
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
    source = raw_path(data_dir, lock.get(beyer.FILE).sha256)
    now = beyer.read_slice(source, 0)
    colours, good = land_colours(now, reduce(picture, 5))
    palette = learn(now, colours, good)
    present = estimate(palette, now)
    seen = smooth(np.where(good[..., None], colours, present), 0.7)
    heights = np.load(half_minute_path(data_dir, "surface"), mmap_mode="r")
    sea = below_sea(heights, picture.shape[:2])
    dry = dry_land(picture, sea)
    index = write_picture(root, with_dry(without_sea(picture, sea & ~dry, present), dry))
    del picture
    sahara = green_sahara.load(data_dir, now, beyer.read_slice(source, green_sahara.MAP_KA), colours, good, heights) if GREEN_SAHARA else None

    southward = ice_age_desert.load(data_dir)

    names = beyer.biome_names(source) | (green_sahara.CLASSES if sahara else {})
    epoch = record.conversion_epoch()
    snapshots = []
    for age in beyer.AGES_KA:
        slice_ = beyer.read_slice(source, age)
        if age in southward:
            slice_ = ice_age_desert.moved(slice_, southward[age])
        out = root / PRODUCT_ID / f"{age}ka"
        out.mkdir(parents=True, exist_ok=True)
        change, level, classes = estimate(palette, slice_) - present, None, slice_.biome
        if age in southward:
            change = ice_age_desert.evened(change, present, seen)
        if sahara:
            change, level, classes = sahara.change(age, change, present, seen), sahara.lake(age), sahara.classes(age, classes)
        (out / "change.webp").write_bytes(change_image(change, level))
        write_cog(out / "biome.tif", classes, TRANSFORM, {
            "source_id": record.id, "classes": ", ".join(f"{value} {name}" for value, name in sorted(names.items()))})
        snapshots.append(Snapshot(year=bp_to_astronomical(age, epoch=epoch, unit="ka"), original_date=str(age), original_unit="ka BP",
                                  grid=f"{PRODUCT_ID}/{age}ka/change.webp", values=f"{PRODUCT_ID}/{age}ka/biome.tif"))
    common = product_common([record, marble, ice_age_desert.record(), *(green_sahara.records() if GREEN_SAHARA else [])], "Beyer et al. 2020 and Blue Marble", PRODUCT_ID, ATTRIBUTION, resolution_m(0.5))
    return publish(root, [Product(
        id=PRODUCT_ID, layer="biome", method=METHOD, legend=(), picture=index,
        values=Values(quantity="surface_class", classes=tuple(ValueClass(value=v, label=n) for v, n in sorted(names.items()))),
        snapshots=tuple(snapshots),
        **common | {"uncertainty": Uncertainty(state="qualitative", text=UNCERTAINTY)},
    )])


STEPS = {"landscape": derive}
