"""Reservoirs, which the satellite picture of today holds and dates before their dams did not.

The picture gets the colour of the land around it in place of each reservoir. Its opacity says where the
water was and when the dam was built, so that the renderer can draw the water on the dates that had it.

Many lakes in the database are natural and only got a dam at their outlet, such as Lake Victoria. Those stay
at every date: the ones the database marks, and those with a low dam, which hold no more than a lake had.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.features import rasterize
from scipy.ndimage import binary_dilation

from atlas.fetch import load_lock, raw_path
from atlas.importers import dams
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

# The dates of the landscape that can have reservoirs, and how far the picture's opacity falls short of full, from 0 to 1,
# where a dam was built by then but not by the date before. Earlier dams fall shorter, so each date shows all above a threshold.
# The opacities 0, 83 and 158, with full (255) and landscape.DRY (128), are levels of one block of EAC R11 (base 128,
# table 13, multiplier 15 in atlas.compressed), so the compressed tiles hold them side by side to within 0.4 of a step.
SHORT = {1900: 1.0, 1950: 172 / 255, 2004: 97 / 255}
# Where a date's water begins, for the latest of them. For the others it is where the next date's is whole.
FIRST = 0.1
# Dams before this year stay, such as the old tanks of Sri Lanka.
SINCE = 1850
# Square kilometres. The picture's pixels have up to 3.4.
SMALLEST = 2
# Metres. Nearly every reservoir in the database with a lower dam is a natural lake.
LOW_DAM = 10
# Countries full of natural lakes with dams, where one without a known height says too little.
LAKE_LAND = {"Canada", "Finland", "Norway", "Sweden"}
# Large natural lakes with a higher dam or weir that regulates them, which the database does not mark. It marks Lake
# Victoria (Owen Falls), Ontario, Baikal, Onega, Vänern, Saimaa and Winnipeg, and has no outline for Lake Tana, so they stay
# anyway. The names from Flathead Lake on were checked among the removed reservoirs of more than 100 km² with dams up to
# 35 m, and among those named as lakes. Jackson Lake in Wyoming is one too, but the name also belongs to two reservoirs elsewhere in the United States.
NATURAL = {"Arrow", "Cedar", "Hongze", "Kempt", "Kovdozero", "Lac-Walker", "Menihek", "Ondozero", "Preissac",
           "Flathead Lake", "Pend Oreille Lake", "Coeur d'Alene Lake", "Lake Chelan", "Lake Kissimmee", "Great Lake",
           "Red Indian", "Storuman", "Torrojen", "Altevatn", "Pyhajarvi"}
# Lakes that spilled from reservoirs and are not in the database: west, south, east and north of a box around them, and their
# year. The Toshka Lakes took the overflow of Lake Nasser, and Aydar that of Chardara.
SPILLED = (((29.8, 22.6, 31.45, 23.75), 1998), ((65.9, 40.45, 67.9, 41.3), 1969))
# In bytes, red, green and blue together. Ground darker than the first in those boxes is water, since around it lies desert, and
# darker than the second is wet or grew with the lakes.
DARK_WATER, DARK_GROUND = 170, 230
# Most dams without a year stand in countries that built theirs after 1950, and half of those with one are from after 1971.
USUAL_YEAR = 1971


def flooded(reservoirs: list[dams.Reservoir]) -> list[tuple[dams.Reservoir, float]]:
    """The reservoirs that a dam made, with how far the opacity falls short there."""
    out = []
    for r in reservoirs:
        if r.natural_lake or r.name in NATURAL or r.area_km2 < SMALLEST or (r.dam_height is None and (r.year is None or r.country in LAKE_LAND)):
            continue
        if r.dam_height is not None and r.dam_height <= LOW_DAM:
            continue
        year = r.year or USUAL_YEAR
        step = next((date for date in SHORT if year <= date), None)
        if year >= SINCE and step:
            out.append((r, SHORT[step]))
    return out


def window(year: int) -> tuple[float, float] | None:
    """Between which shares the water of a date of the landscape goes from none to whole. None before the first dams."""
    if year not in SHORT:
        return None
    later = [short for date, short in SHORT.items() if date > year]
    return (max(later, default=FIRST), SHORT[year])


def take_out(picture: np.ndarray, is_water, found: list[tuple[dams.Reservoir, float]]) -> tuple[np.ndarray, np.ndarray]:
    """The picture with land in place of reservoirs, and how far its opacity falls short of full, in bytes."""
    from atlas.derivations.landscape import enlarge, smooth

    height, width = picture.shape[:2]
    transform = Affine(360 / width, 0, -180, 0, -180 / height, 90)
    # Dams of one river meet, so the earlier one wins where they touch.
    burn = [({"type": "Polygon", "coordinates": [ring.tolist() for ring in r.rings]}, round(short * 255))
            for r, short in sorted(found, key=lambda item: item[1])]
    if not burn:
        return picture, np.zeros((height, width), np.uint8)
    touched = rasterize(burn, (height, width), transform=transform, all_touched=True, dtype=np.uint8)
    inside = rasterize(burn, (height, width), transform=transform, dtype=np.uint8) > 0
    spilled = np.zeros((height, width), np.uint8)
    for (west, south, east, north), year in SPILLED:
        short_there = next(s for date, s in SHORT.items() if year <= date)
        spilled[round((90 - north) / 180 * height) : round((90 - south) / 180 * height),
                round((west + 180) / 360 * width) : round((east + 180) / 360 * width)] = round(short_there * 255)
    out, short = picture.copy(), np.zeros((height, width), np.uint8)
    repeat, edge = 4, 3
    total, count = np.zeros((height // repeat, width // repeat, 3), np.float32), np.zeros((height // repeat, width // repeat, 1), np.float32)
    gone = np.zeros((height, width), bool)
    for start in range(0, height, 720):
        stop = min(start + 720, height)
        top, bottom = max(0, start - edge), min(height, stop + edge)
        water, code = is_water(picture[top:bottom]), touched[top:bottom]
        # The shore in the picture and in the database differ by a pixel.
        near = code
        for shift in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near = np.maximum(near, np.roll(code, shift, axis=(0, 1)))
        # The database knows muddy water, which the picture's colours do not show as water.
        wet = (water & (near > 0)) | inside[top:bottom]
        box = spilled[top:bottom]
        light = picture[top:bottom].sum(axis=-1, dtype=np.int16)
        overflow = (box > 0) & (water | (light < DARK_WATER))
        dark = binary_dilation((box > 0) & (light < DARK_GROUND), np.ones((3, 3)), iterations=2)
        # Pixels beside the water mix it with land.
        filled = wet | overflow | dark | (binary_dilation(wet | overflow, np.ones((3, 3))) & ~water)
        rows = np.s_[start - top : stop - top]
        short[start:stop] = np.where(wet, near, np.where(overflow, box, 0))[rows]
        gone[start:stop] = filled[rows]
        keep = (~(filled | water))[rows][..., None]
        shape = ((stop - start) // repeat, repeat, width // repeat, repeat, -1)
        total[start // repeat : stop // repeat] = (picture[start:stop] * keep).reshape(shape).sum(axis=(1, 3))
        count[start // repeat : stop // repeat] = keep.reshape(shape).sum(axis=(1, 3))
    around, weight = np.zeros_like(total), np.full_like(count, 1e-9)
    for size, share in ((1.5, 1.0), (6, 0.02), (25, 0.0005)):
        around += share * smooth(total, size)
        weight += share * smooth(count, size)
    around /= weight
    for start in range(0, height, 720):
        stop = min(start + 720, height)
        here = gone[start:stop]
        if here.any():
            # A few rows more on both sides, so that strips meet without a seam.
            top, bottom = max(0, start - 2 * repeat), min(height, stop + 2 * repeat)
            land = enlarge(around[top // repeat : bottom // repeat], (bottom - top, width))[start - top : stop - top]
            out[start:stop][here] = np.clip(np.rint(land[here]), 0, 255)
    return out, short


def record() -> SourceRecord:
    return get_source(dams.SOURCE_ID)


def load(data_dir: Path) -> list[tuple[dams.Reservoir, float]]:
    lock = load_lock(SOURCES_DIR, dams.SOURCE_ID)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {dams.SOURCE_ID} first")
    return flooded(dams.read(raw_path(data_dir, lock.get(dams.FILE).sha256)))
