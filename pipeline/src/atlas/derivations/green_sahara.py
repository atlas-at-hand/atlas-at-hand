"""The green Sahara, which the climate model behind the landscape misses.

From about 11,500 to 5,000 years ago the Sahara had grass, trees and lakes. Here its colours
come from evidence on the ground:

- where: a published map of the plant cover 6,000 years ago (atlas.importers.africa_6k)
- when: how many places north of 18 N have traces of a lake in each period, compared with
  6,000 years ago (atlas.importers.sahara_hydrology)
- what it looked like: the colours of today's places whose pollen shows the same plant cover
  (atlas.importers.biome6000). Each kind of cover runs from its drier to its greener places, in the
  order of the climate model's rain, whose pattern is sound although its amount is too small.

Lake Chad, then the largest lake in Africa, is the ground below its old shore. The renderer
finds that shore in the terrain.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label
from scipy.spatial import cKDTree

from atlas.fetch import load_lock, raw_path
from atlas.importers import africa_6k, beyer, biome6000, sahara_hydrology
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

SOURCES = (africa_6k, sahara_hydrology, biome6000)
# The map's age, in thousands of years before present.
MAP_KA = 6
# Today's places to take colours from: the map's own area, and on to the equator, where its forests and savanna grow now.
SOUTH, NORTH, WEST, EAST = 0, 31, -18, 60
# The plant cover of the map for each biome of BIOME 6000.
COVER = {
    "steppe": "steppe",
    "tropical savanna": "savanna",
    "xerophytic woods/scrub": "dry woods and scrub",
    "temperate xerophytic woods/scrub": "dry woods and scrub",
    "tropical deciduous broadleaf forest and woodland": "tropical deciduous forest",
    "warm-temperate evergreen broadleaf and mixed forest": "tropical mountain forest",
}
# Each cover uses the middle half of today's places, from drier to wetter, without the extremes on both sides.
DRIEST, WETTEST = 0.25, 0.75
# The share of today's places that one colour averages over, as a standard deviation.
BLEND = 0.12
# Lakes north of this count for the timing, with a window of this many years on both sides of a date.
SAHARA = 18
WINDOW = 500
# How far the colours reach north of the map's edge at 31 N, fading out, in rows of half a degree.
FADE = 8
# How much of the difference between a place's own colour and the estimate stays, so that dark rock stays darker than sand.
KEPT = 0.35

# Lake Chad at its largest, from 11,500 to 5,000 years ago (Armitage et al. 2015). A slice stands for 500 years on both
# sides, so the one for 5,000 years ago would keep the lake 500 years too long, into the time of the first states.
CHAD_KA = range(6, 12)
# The height of its shore in metres, which gives the area of lakes that the map has in this basin.
CHAD_SHORE = 325
# The classes that a click on the map names, after those of the climate model (0 to 28): the covers of the map, and the lake.
CLASSES = {30 + n: f"{name[0].upper()}{name[1:]}" for n, name in enumerate(africa_6k.COVERS)} | {39: "Lake"}
LAKE = 39
# A place that lay under it: the Bodélé, its deepest part.
CHAD = (16.8, 17.5)
# Metres of lake level per step of the image that holds it.
LEVEL_STEP = 2.5


def lakes_by_age(samples: list[sahara_hydrology.Sample], ages_ka) -> list[int]:
    """How many half-degree cells north of 18 N have a dated lake around each age."""
    lakes = [s for s in samples if s.status == sahara_hydrology.LAKE and s.latitude >= SAHARA]
    return [len({(round(s.latitude * 2), round(s.longitude * 2)) for s in lakes
                 if s.youngest <= age * 1000 + WINDOW and s.oldest >= age * 1000 - WINDOW}) for age in ages_ka]


def shares(samples: list[sahara_hydrology.Sample]) -> dict[int, float]:
    """For each slice, how far the Sahara was on the way from today (0) to 6,000 years ago (1). Never further, since
    nothing maps the plant cover of greener times."""
    counts = dict(zip(beyer.AGES_KA, lakes_by_age(samples, beyer.AGES_KA)))
    today = counts[0]
    return {age: float(np.clip((count - today) / (counts[MAP_KA] - today), 0, 1)) for age, count in counts.items()}


def cells_at(latitude, longitude) -> tuple[np.ndarray, np.ndarray]:
    """Row and column on the half-degree grid."""
    rows, columns = beyer.SHAPE
    return (np.floor((90 - np.asarray(latitude)) * 2).astype(int).clip(0, rows - 1),
            np.floor((np.asarray(longitude) + 180) * 2).astype(int) % columns)


def colours_of(cover: str, sites: list[biome6000.Site], rain: np.ndarray, colours: np.ndarray, good: np.ndarray):
    """A function from dry (0) to wet (1) to the colour of today's places with this cover."""
    here = [s for s in sites if s.age_ka == 0 and COVER.get(s.biome) == cover
            and SOUTH <= s.latitude < NORTH and WEST < s.longitude < EAST]
    # Many samples share a cell, which counts once.
    cells = sorted({(int(i), int(j)) for i, j in zip(*cells_at([s.latitude for s in here], [s.longitude for s in here])) if good[i, j]},
                   key=lambda cell: rain[cell])
    found = colours[tuple(np.array(cells).T)].astype(np.float64)
    rank = (np.arange(len(cells)) + 0.5) / len(cells)

    def colour(wetness: np.ndarray) -> np.ndarray:
        weight = np.exp(-0.5 * ((np.asarray(wetness)[:, None] - rank) / BLEND) ** 2)
        return weight @ found / weight.sum(axis=1, keepdims=True)

    return colour


def ranks(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Where each value stands among all, from 0 to 1, counting each by its weight."""
    order = np.argsort(values, kind="stable")
    total = np.cumsum(weights[order])
    out = np.empty(len(values))
    out[order] = (total - weights[order] / 2) / total[-1]
    return out


def plant_colours(map_: africa_6k.Africa6k, rain_then: np.ndarray, palette: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The colour 6,000 years ago on the half-degree grid, how much it counts (1 inside the map, fading at its edges), and
    the class of the cover that most of a cell has."""
    known = np.isfinite(rain_then)
    nearest = distance_transform_edt(~known, return_distances=False, return_indices=True)
    rain = rain_then[tuple(nearest)]
    top, left = cells_at(map_.latitude + 0.25, map_.longitude - 0.25)
    wet = np.mean([rain[top + i, left + j] for i in (0, 1) for j in (0, 1)], axis=0)
    mixed = np.zeros((len(top), 3))
    for column, cover in enumerate(africa_6k.COVERS):
        share = map_.cover[:, column]
        there = share > 0
        if there.any():
            wetness = DRIEST + (WETTEST - DRIEST) * ranks(wet[there], share[there])
            mixed[there] += share[there, None] * palette[cover](wetness)
    # Where a cell is all lake, its shores have the colour of the nearest land.
    land = np.flatnonzero(map_.cover.sum(axis=1) > 0)
    places = np.stack([top, left], axis=1)
    nearest_land = land[cKDTree(places[land]).query(places)[1]]
    mixed, most = mixed[nearest_land], map_.cover[nearest_land].argmax(axis=1) + min(CLASSES)
    grid, inside, kind = np.zeros((*beyer.SHAPE, 3)), np.zeros(beyer.SHAPE), np.zeros(beyer.SHAPE, np.uint8)
    for i in (0, 1):
        for j in (0, 1):
            grid[top + i, left + j] = mixed
            inside[top + i, left + j] = 1
            kind[top + i, left + j] = most
    # The north was no desert just because the map ends there, so its last row goes on and fades.
    edge = int(top.min())
    for step in range(1, FADE + 1):
        grid[edge - step], inside[edge - step], kind[edge - step] = grid[edge], inside[edge], kind[edge]
    weight = gaussian_filter(inside, 2)
    grid = gaussian_filter(grid * inside[..., None], (2, 2, 0)) / np.maximum(weight, 1e-6)[..., None]
    weight = np.clip(2 * weight - 1, 0, 1)
    weight[: edge + 1] *= np.clip((np.arange(edge + 1) - (edge - FADE)) / FADE, 0, 1)[:, None]
    return grid.astype(np.float32), weight.astype(np.float32), kind


def chad_level(heights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The lake's level in metres on the half-degree grid around its basin, and 0 elsewhere. The margin of one cell lets
    the renderer draw the whole shore, and leaves out low ground that the water did not reach. Also which cells are mostly lake."""
    rows, columns = beyer.SHAPE
    k = heights.shape[0] // rows
    row, column = (int(v) for v in cells_at(*CHAD))
    reach = 30
    part = np.asarray(heights[(row - reach) * k : (row + reach) * k, (column - reach) * k : (column + reach) * k])
    parts, _ = label(part < CHAD_SHORE)
    lake = parts == parts[reach * k + k // 2, reach * k + k // 2]
    if not lake[reach * k + k // 2, reach * k + k // 2] or lake[[0, -1]].any() or lake[:, [0, -1]].any():
        raise ValueError("the basin of Lake Chad does not hold water at its old shore")
    covered = lake.reshape(2 * reach, k, 2 * reach, k).mean(axis=(1, 3))
    out, mostly = np.zeros(beyer.SHAPE, np.float32), np.zeros(beyer.SHAPE, bool)
    around = np.s_[row - reach : row + reach, column - reach : column + reach]
    out[around][binary_dilation(covered > 0, np.ones((3, 3)))] = CHAD_SHORE
    mostly[around] = covered > 0.5
    return out, mostly


@dataclass(frozen=True)
class GreenSahara:
    colour: np.ndarray
    weight: np.ndarray
    kind: np.ndarray
    share: dict[int, float]
    level: np.ndarray
    mostly_lake: np.ndarray

    def share_at(self, age_ka: float) -> float:
        ages = sorted(self.share)
        return float(np.interp(age_ka, ages, [self.share[age] for age in ages]))

    def part(self, age_ka: float) -> np.ndarray:
        """How much the evidence counts in each cell, against the model."""
        return (self.share_at(age_ka) * self.weight)[..., None]

    def change(self, age_ka: float, change: np.ndarray, present: np.ndarray, seen: np.ndarray) -> np.ndarray:
        """The change in colour since a date, with the model's `change` where nothing better is known. `present` is the
        estimate for today, and `seen` today's picture."""
        part = self.part(age_ka)
        own = seen + (present - seen) * KEPT
        return change * (1 - part) + (self.colour - own) * part

    def lake(self, age_ka: int) -> np.ndarray:
        return self.level if age_ka in CHAD_KA else np.zeros_like(self.level)

    def classes(self, age_ka: float, biome: np.ndarray) -> np.ndarray:
        """The model's classes, with those of the map where the evidence counts for at least half of the colour."""
        out = np.where((self.share_at(age_ka) * self.weight >= 0.5) & (biome != beyer.WATER), self.kind, biome)
        return np.where(self.mostly_lake, LAKE, out).astype(np.uint8) if age_ka in CHAD_KA else out.astype(np.uint8)


def records() -> list[SourceRecord]:
    return [get_source(module.SOURCE_ID) for module in SOURCES]


def load(data_dir: Path, now: beyer.Slice, then: beyer.Slice, colours: np.ndarray, good: np.ndarray, heights: np.ndarray) -> GreenSahara:
    """`now` and `then` are the climate model's slices for today and for 6,000 years ago. `colours` is the mean colour
    of today's land in each half-degree cell, and `good` says where there is enough of it."""
    def path(module) -> Path:
        lock = load_lock(SOURCES_DIR, module.SOURCE_ID)
        if lock is None:
            raise RuntimeError(f"run atlas fetch {module.SOURCE_ID} first")
        return raw_path(data_dir, lock.get(module.FILE).sha256)

    sites = biome6000.read(path(biome6000))
    palette = {cover: colours_of(cover, sites, now.climate[..., 0], colours, good) for cover in africa_6k.COVERS}
    return GreenSahara(*plant_colours(africa_6k.read(path(africa_6k)), then.climate[..., 0], palette),
                       shares(sahara_hydrology.read(path(sahara_hydrology))), *chad_level(heights))
