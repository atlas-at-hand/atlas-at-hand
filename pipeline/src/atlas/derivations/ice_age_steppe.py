"""The open land of ice-age Europe and western Siberia, which the climate model behind the landscape covers in forest.

Pollen says how many trees there were (atlas.importers.glacial_pollen until 15,000 years ago, then
atlas.importers.legacy_vegetation). At the height of the ice age they stood on about 15 % of the land
around its sites, where the model has 60 %. Pollen never shows a full forest, not even 7,000 years ago, when
Europe had the most trees. So each site counts by its share of the trees there were around it then.
That share of the model's forest stays, and the rest becomes cold steppe and tundra, in the colours of
today's open places with the same warmth and rain.

Where that pollen has no sites, the ice-age plant cover of other pollen sites fills in (atlas.importers.biome6000).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, biome6000, glacial_pollen, legacy_vegetation
from atlas.importers.legacy_vegetation import Sample
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

SOURCES = (glacial_pollen, legacy_vegetation)
# The slices to correct. Around 9,000 years ago the forests were nearly as wide as they would get.
AGES_KA = range(10, 23)
# The first age that only the ice-age pollen covers, and the age with the most trees, in thousands of years.
GLACIAL, FOREST = 15, 7
# Years on both sides of an age, in thousands.
WINDOW = 0.5
# Distances in kilometres. A site's weight falls with the first. Its word holds fully up to the second, and ends at the third.
# They reach far, since the sites on both sides of the Urals, which have none of their own for the ice age, agree.
SPREAD, NEAR, FAR = 250, 1000, 2000
# Where even the best times had few trees, small numbers would make large shares.
FEWEST = 0.2
# BIOME 6000 fills in this far, in kilometres, from the nearest site with numbers. Its open places get the share that is usual at those.
APART, OPEN_SHARE = 300, 0.15
OPEN = ("steppe", "tundra", "grassland", "desert")
# The evidence fades out between these longitudes, before the Altai and central Siberia, and to the south before the Sahara.
WEST, WHOLE_EAST, NONE_EAST = -25, 90, 100
NONE_SOUTH, WHOLE_SOUTH = 31, 35
# Where the model has this many trees or more (atlas.derivations.landscape.trees), the missing ones all count. Where it has none, nothing changes.
MODEL_TREES = 0.4
# The mean of the warmest quarter in degrees, below which open land is called tundra.
TUNDRA_BELOW = 12
# The model's classes for open land.
GRASSLAND, STEPPE_TUNDRA = 20, 22
EARTH_RADIUS_KM = 6371.0


def on_globe(latitude, longitude) -> np.ndarray:
    latitude, longitude = np.radians(latitude), np.radians(longitude)
    return np.stack([np.cos(latitude) * np.cos(longitude), np.cos(latitude) * np.sin(longitude), np.sin(latitude)], axis=-1)


def kilometres(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return EARTH_RADIUS_KM * np.arccos(np.clip(a @ b.T, -1, 1))


def spread(distance: np.ndarray, values: np.ndarray) -> np.ndarray:
    """The mean of the values of sites, near ones first, for each row of distances."""
    weight = 1 / (1 + (distance / SPREAD) ** 2) ** 2
    return weight @ values / weight.sum(axis=1)


def at(samples: list[Sample], age_ka: float) -> tuple[np.ndarray, np.ndarray]:
    """Where the sites with pollen around an age are, and the mean share of trees at each."""
    sites: dict[tuple, list[float]] = {}
    for s in samples:
        if abs(s.age_ka - age_ka) <= WINDOW:
            sites.setdefault((s.site, s.latitude, s.longitude), []).append(s.trees)
    places = np.array([key[1:] for key in sites], np.float64).reshape(-1, 2)
    return on_globe(places[:, 0], places[:, 1]), np.array([np.mean(v) for v in sites.values()])


@dataclass(frozen=True)
class Steppe:
    glacial: list[Sample]
    later: list[Sample]
    biomes: list[biome6000.Site]

    def sites(self, age_ka: int) -> tuple[np.ndarray, np.ndarray]:
        """Where the evidence for an age is, and how much of its later forest each site had, from 0 to 1."""
        places, trees = at(self.glacial if age_ka >= GLACIAL else self.later, age_ka)
        full_places, full = at(self.later, FOREST)
        share = np.clip(trees / np.maximum(spread(kilometres(places, full_places), full), FEWEST), 0, 1)
        if age_ka >= GLACIAL:
            more = [s for s in self.biomes if s.age_ka == 21 and WEST < s.longitude < NONE_EAST and s.latitude > NONE_SOUTH]
            if more:
                there = on_globe([s.latitude for s in more], [s.longitude for s in more])
                apart = kilometres(there, places).min(axis=1) > APART
                kind = np.array([OPEN_SHARE if any(word in s.biome for word in OPEN) else 1.0 for s in more])
                places, share = np.concatenate([places, there[apart]]), np.concatenate([share, kind[apart]])
        return places, share

    def opened(self, age_ka: int, trees: np.ndarray) -> np.ndarray:
        """The share of each half-degree cell that was open land where the model has forest. `trees` is the model's."""
        rows, columns = beyer.SHAPE
        latitude, longitude = 90 - (np.arange(rows) + 0.5) / 2, (np.arange(columns) + 0.5) / 2 - 180
        inside = (np.interp(latitude, [NONE_SOUTH, WHOLE_SOUTH], [0, 1])[:, None]
                  * np.interp(longitude, [WHOLE_EAST, NONE_EAST], [1, 0]) * (longitude > WEST))
        row, column = np.nonzero(inside)
        places, share = self.sites(age_ka)
        distance = kilometres(on_globe(latitude[row], longitude[column]), places)
        out = np.zeros(beyer.SHAPE, np.float32)
        out[row, column] = (1 - spread(distance, share)) * np.interp(distance.min(axis=1), [NEAR, FAR], [1, 0])
        return out * inside.astype(np.float32) * np.clip(trees / MODEL_TREES, 0, 1)


def classes(opened: np.ndarray, slice_: beyer.Slice) -> np.ndarray:
    """The model's classes, with open land where most of its forest goes."""
    cold = np.nan_to_num(slice_.climate[..., beyer.CLIMATE.index("BIO10")], nan=0) < TUNDRA_BELOW
    land = (slice_.biome != beyer.WATER) & (slice_.biome != beyer.ICE)
    return np.where(land & (opened > 0.5), np.where(cold, STEPPE_TUNDRA, GRASSLAND), slice_.biome).astype(np.uint8)


def records() -> list[SourceRecord]:
    return [get_source(source.SOURCE_ID) for source in SOURCES]


def load(data_dir: Path) -> Steppe:
    def path(source, name: str) -> Path:
        lock = load_lock(SOURCES_DIR, source.SOURCE_ID)
        if lock is None:
            raise RuntimeError(f"run atlas fetch {source.SOURCE_ID} first")
        return raw_path(data_dir, lock.get(name).sha256)

    later = [s for name in (legacy_vegetation.EUROPE, legacy_vegetation.ASIA) for s in legacy_vegetation.read(path(legacy_vegetation, name))
             if WEST < s.longitude < NONE_EAST and s.latitude > NONE_SOUTH]
    return Steppe(glacial_pollen.read(path(glacial_pollen, glacial_pollen.FILE)), later, biome6000.read(path(biome6000, biome6000.FILE)))
