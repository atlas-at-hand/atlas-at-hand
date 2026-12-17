"""The green Sahara, which the climate model behind the landscape misses.

From about 11,500 to 5,000 years ago the Sahara had grass, trees and lakes. Here its colours come from pollen:

- where: pollen samples of 6,000 years ago (atlas.importers.namphora). Each takes the colour and the plant cover that the
  climate model gives today's places whose pollen is most like it, by the modern analogue technique (Overpeck et al. 1985,
  doi:10.1016/0033-5894(85)90074-2). The sites of BIOME 6000 of that time (atlas.importers.biome6000) add the colour of
  today's sites of the same biome. Between the sites the colour is a weighted mean of theirs that reaches further from
  east to west than from south to north, since the belts of plant cover in northern Africa run along the latitudes. It
  fills the gaps between sites too, but not high mountains, which keep the model's colour.
- never drier than today: within the area and while the Sahara was greener, a date's colour is at most as dry as today's.
- when: how many dated pollen sites in the Sahara north of 18 N have pollen of plants that grow no further north than the
  Sahel or the Sudan, in each period, compared with 6,000 years ago.

Lake Chad, then the largest lake in Africa, is the ground below its old shore. The renderer finds that shore in the terrain.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, label

from atlas.fetch import load_lock, raw_path
from atlas.importers import beyer, biome6000, namphora
from atlas.paths import SOURCES_DIR
from atlas.sources import SourceRecord, get_source

SOURCES = (namphora, biome6000)
# The age of the samples that say where, in thousands of years before present, and the years on both sides of a date that
# count, here and for the timing.
MAP_KA = 6
WINDOW = 500

# The timing counts the sites of the Sahara between these latitudes and longitudes: Africa from the Atlantic to the Red Sea.
SAHARA, SAHARA_NORTH, SAHARA_WEST, SAHARA_EAST = 18, 30, -18, 35
# Percent of pollen below which a type may have blown in from afar, as in BIOME 6000 (Prentice et al. 1996).
NOISE = 0.5
# NAMPHORA's regions from the driest to the wettest. A type counts for the timing when the driest region where its plants
# grow is the Sahel or the Sudan, so that they do not grow in the Sahara today.
ZONES = ("Sahara", "Sahel", "Sudanian", "Guineo-Congolian")
WETTER = ("Sahel", "Sudanian")

# Pollen types that the analogues compare: those of plants on land. Sedges grow in the wetland around a site, and say more
# about the site than about the land around it.
LAND = ("Trees", "Shrubs", "Herbs")
LOCAL = frozenset({"Cyperaceae"})
# How many modern samples a fossil sample takes after, the nearest weighing most.
ANALOGUES = 8
# Squared-chord distances between pollen samples. Up to the first, a sample has a close analogue: 5 percent of all pairs of
# modern samples are as close. From the second on it has none: 95 percent of modern samples have a neighbour at another
# site that is closer. In between it counts for less.
CLOSE, FAR = 0.25, 0.5
# A site with ground higher than this many metres within this many degrees shows the plants of its mountain rather than of
# the plains around, such as those of the Tibesti and the Ethiopian Highlands.
MOUNTAIN, MOUNTAIN_REACH = 2000, 0.25
# Records whose pollen came down the Nile from the tropics.
NILE = frozenset({"Nile_Delta_S2_Egypt", "Nile_Delta_S6_Egypt", "Nile_Delta_S7_Egypt", "Nile_Delta_S8_Egypt", "Saqqara_Egypt"})
# How far a site's class reaches, in degrees, as a standard deviation from south to north and from east to west. Its
# colour reaches WIDE times as far, so that a gap between sites takes a blend of the nearest ones. Within the gap, the
# weight of each site falls with the fourth power of its distance in these units.
SPAN_NORTH, SPAN_EAST = 2.0, 6.0
WIDE = 2.5
# The evidence is that of Africa and Arabia. It fades out across a line along the Gulf, so that Iran keeps the model's
# colour: from 30 N at 48 E to 25 N at 57 E, and over a degree.
GULF = ((48, 30), (57, 25))
# Mean heights in metres of a half-degree cell between which the evidence fades out, as it leaves out the sites in mountains.
UPLAND, HIGHLAND = 1500, 2500
# A share of the timing from which the rule against a drier colour than today's holds in full, and the latitudes in the
# south across which it begins. The Sahel and the savannas south of it were wetter then too, and the climate model has
# some of them drier than today, such as the Sudd.
GUARDED = 0.33
# The share of a cell's land in watered fields from which today's picture shows them more than what the rain grows.
WATERED = 0.1
# Units of colour, out of 255. A drying change much larger than this loses its shift in hue with its drying.
HUE_KEPT = 8.0
GUARD_SOUTH, GUARD_WHOLE = 4, 7
# The evidence fades out between these latitudes in the south and in the north, and holds between them. Further south the
# model is wetter at 6,000 years ago than today, as the pollen is, while most modern samples lie in the Sahel, so the
# analogues of sites there would come from drier places to their north.
SOUTH, WHOLE_SOUTH, WHOLE_NORTH, NORTH = 11, 14, 31, 35
WEST, EAST = -20, 62
# How much of the difference between a place's own colour and the estimate stays, so that dark rock stays darker than sand.
KEPT = 0.35

# The model's class for each biome of BIOME 6000 (beyer.biome_names).
BIOME_CLASSES = {
    "desert": 21,
    "steppe": 19,
    "xerophytic woods/scrub": 13,
    "temperate xerophytic woods/scrub": 13,
    "tropical savanna": 12,
    "tropical deciduous broadleaf forest and woodland": 3,
    "tropical semi-evergreen broadleaf forest": 2,
    "warm-temperate evergreen broadleaf and mixed forest": 6,
}
# BIOME 6000's sites whose colours stand for each biome today: northern Africa and Arabia, and on to the equator.
PALETTE_SOUTH, PALETTE_NORTH = 0, 37

# Lake Chad at its largest, from 11,500 to 5,000 years ago (Armitage et al. 2015, doi:10.1073/pnas.1417655112). A slice stands
# for 500 years on both sides, so the one for 5,000 years ago would keep the lake 500 years too long, into the time of the
# first states.
CHAD_KA = range(6, 12)
# The height of its highest shore in metres, which is also the sill of the Mayo Kebbi, where it spilled towards the Benue:
# 325 ± 5 m (Schuster et al. 2005, doi:10.1016/j.quascirev.2005.02.001; Leblanc et al. 2006,
# doi:10.1016/j.palaeo.2006.01.003). Below it the terrain holds 340,000 km², as Leblanc et al. found. Drake and Bristow (2006,
# doi:10.1191/0959683606hol981rr) put the main shore at 329 m, which in this terrain spills over the sill.
CHAD_SHORE = 325
# The class that a click on the map names for the lake. The model's own classes run from 0 to 28.
LAKE = 39
CLASSES = {LAKE: "Lake"}
# A place that lay under it: the Bodélé, its deepest part.
CHAD = (16.8, 17.5)
# Metres of lake level per step of the image that holds it.
LEVEL_STEP = 2.5


def needs_rain(taxon: namphora.Taxon) -> bool:
    """Whether the plants of a pollen type grow no further north than the Sahel or the Sudan."""
    if taxon.summary in ("Widespread", "Cosmopolitan"):
        return False
    zones = [zone for zone in ZONES if zone in taxon.regions]
    return bool(zones) and zones[0] in WETTER


def in_sahara(sample: namphora.Sample) -> bool:
    return (SAHARA <= sample.latitude <= SAHARA_NORTH and SAHARA_WEST <= sample.longitude <= SAHARA_EAST
            and sample.area in ("Sahara", "Sahel", "Sudanian"))


def wet_sites_by_age(samples: list[namphora.Sample], taxa: dict[str, namphora.Taxon], ages_ka) -> list[int]:
    """How many sites in the Sahara have a dated sample with pollen of the Sahel or the Sudan around each age."""
    wet = defaultdict(list)
    for s in samples:
        if s.age_bp is not None and in_sahara(s):
            wet[s.site].append((s.age_bp, sum(p for name, p in s.pollen.items() if needs_rain(taxa[name])) > NOISE))
    return [sum(any(found and abs(age - age_ka * 1000) <= WINDOW for age, found in ages) for ages in wet.values())
            for age_ka in ages_ka]


def shares(counts: dict[int, int]) -> dict[int, float]:
    """For each slice, how far the Sahara was on the way from today (0) to 6,000 years ago (1). Never further, since the
    colours are those of 6,000 years ago."""
    today = counts[0]
    return {age: float(np.clip((count - today) / max(counts[MAP_KA] - today, 1), 0, 1)) for age, count in counts.items()}


def cells_at(latitude, longitude) -> tuple[np.ndarray, np.ndarray]:
    """Row and column on the half-degree grid."""
    rows, columns = beyer.SHAPE
    return (np.floor((90 - np.asarray(latitude)) * 2).astype(int).clip(0, rows - 1),
            np.floor((np.asarray(longitude) + 180) * 2).astype(int) % columns)


def on_land(grid: np.ndarray, land: np.ndarray) -> np.ndarray:
    """The grid with each cell off the land taking the value of the nearest cell on it."""
    return grid[tuple(distance_transform_edt(~land, return_distances=False, return_indices=True))]


@dataclass(frozen=True)
class Site:
    latitude: float
    longitude: float
    colour: np.ndarray
    kind: int
    # How much it counts, from 0 to 1.
    weight: float


class Analogues:
    """Today's pollen samples, with the colour and the model's class of their places."""

    def __init__(self, data: namphora.Namphora, colours: np.ndarray, kinds: np.ndarray):
        self.taxa = sorted({name for s in data.modern for name in s.pollen if self.on_land(data.taxa[name], name)})
        samples = [(s, v) for s in data.modern if (v := self.vector(s)) is not None]
        self.sites = np.array([s.site for s, _ in samples])
        self.pollen = np.array([v for _, v in samples])
        cells = cells_at([s.latitude for s, _ in samples], [s.longitude for s, _ in samples])
        self.colours, self.kinds = colours[cells], kinds[cells]

    @staticmethod
    def on_land(taxon: namphora.Taxon, name: str) -> bool:
        return name not in LOCAL and any(habit in taxon.habit for habit in LAND)

    def vector(self, sample: namphora.Sample) -> np.ndarray | None:
        """Square roots of the shares of the types compared, which squared-chord distances need."""
        values = np.array([max(0.0, sample.pollen.get(name, 0.0)) for name in self.taxa])
        return np.sqrt(values / values.sum()) if values.sum() > 0 else None

    def nearest(self, pollen: np.ndarray, leave_out: str | None = None) -> tuple[np.ndarray, np.ndarray]:
        """The analogues of a sample, nearest first, and their distances."""
        distance = ((self.pollen - pollen) ** 2).sum(axis=1)
        if leave_out is not None:
            distance[self.sites == leave_out] = np.inf
        order = np.argsort(distance)[:ANALOGUES]
        return order, distance[order]

    def site(self, samples: list[namphora.Sample]) -> Site | None:
        """A fossil site of the map's age: the mean colour of its samples' analogues, and the class most of them have."""
        colours, weights, kinds = [], [], Counter()
        for sample in samples:
            pollen = self.vector(sample)
            if pollen is None:
                continue
            order, distance = self.nearest(pollen)
            near = 1 / (distance + 0.05)
            quality = float(np.clip((FAR - distance[0]) / (FAR - CLOSE), 0, 1))
            colours.append(near @ self.colours[order] / near.sum())
            weights.append(quality)
            for kind, part in zip(self.kinds[order], near / near.sum()):
                kinds[int(kind)] += part * quality
        if not weights or sum(weights) == 0:
            return None
        weights = np.array(weights)
        return Site(samples[0].latitude, samples[0].longitude, weights @ np.array(colours) / weights.sum(),
                    kinds.most_common(1)[0][0], float(weights.mean()))


def palette(sites: list[biome6000.Site], colours: np.ndarray) -> dict[int, np.ndarray]:
    """For each class of BIOME_CLASSES, the mean colour of the places of today's BIOME 6000 sites with a biome of that
    class, each place once."""
    out = {}
    for kind in set(BIOME_CLASSES.values()):
        here = [s for s in sites if s.age_ka == 0 and BIOME_CLASSES.get(s.biome) == kind
                and PALETTE_SOUTH <= s.latitude <= PALETTE_NORTH and WEST <= s.longitude <= EAST]
        if here:
            cells = sorted(set(zip(*(c.tolist() for c in cells_at([s.latitude for s in here], [s.longitude for s in here])))))
            out[kind] = colours[tuple(np.array(cells).T)].mean(axis=0)
    return out


def evidence(data: namphora.Namphora, biomes: list[biome6000.Site], analogues: Analogues, colours: np.ndarray,
             height: callable) -> list[Site]:
    """The sites of the map's age, from pollen and from BIOME 6000, without those in mountains."""
    then = defaultdict(list)
    for s in data.fossil:
        if (s.age_bp is not None and abs(s.age_bp - MAP_KA * 1000) <= WINDOW and s.site not in NILE
                and height(s.latitude, s.longitude) <= MOUNTAIN):
            then[s.site].append(s)
    sites = [site for samples in then.values() if (site := analogues.site(samples)) is not None]
    colour_of = palette(biomes, colours)
    for s in biomes:
        # A site of NAMPHORA with samples of the time stands for the same place.
        if (s.age_ka != MAP_KA or BIOME_CLASSES.get(s.biome) not in colour_of or height(s.latitude, s.longitude) > MOUNTAIN
                or not (SOUTH <= s.latitude <= NORTH and WEST <= s.longitude <= EAST)
                or any(abs(s.latitude - t.latitude) < 0.5 and abs(s.longitude - t.longitude) < 0.5 for t in sites)):
            continue
        kind = BIOME_CLASSES[s.biome]
        # Today's desert sites lie at its edges, where it is darker than in the open Sahara. A site that was desert then
        # takes the colour its own place has today.
        colour = colours[cells_at(s.latitude, s.longitude)] if kind == BIOME_CLASSES["desert"] else colour_of[kind]
        sites.append(Site(s.latitude, s.longitude, colour, kind, 1.0))
    return sites


def spread(sites: list[Site], height: np.ndarray | None = None) -> tuple[np.ndarray, ...]:
    """On the half-degree grid: the colour, how much it counts (0 to 1), the class of the site that counts most there,
    how sure that class is (0 to 1), and the area where no date may be drier than today (0 to 1). `height` is the mean height of each cell."""
    rows, columns = beyer.SHAPE
    latitude = 90 - (np.arange(rows) + 0.5) / 2
    longitude = (np.arange(columns) + 0.5) / 2 - 180
    top, bottom = np.searchsorted(-latitude, [-NORTH - 2 * SPAN_NORTH, -GUARD_SOUTH + 2 * SPAN_NORTH])
    left, right = np.searchsorted(longitude, [WEST - 2 * SPAN_EAST, EAST + 2 * SPAN_EAST])
    lat, lon = np.meshgrid(latitude[top:bottom], longitude[left:right], indexing="ij")
    total, wide, reach, colour = np.zeros(lat.shape), np.zeros(lat.shape), np.zeros(lat.shape), np.zeros((*lat.shape, 3))
    best, kind = np.zeros(lat.shape), np.zeros(lat.shape, np.uint8)
    for site in sites:
        north = (lat - site.latitude) / SPAN_NORTH
        east = (lon - site.longitude) * np.cos(np.radians(site.latitude)) / SPAN_EAST
        apart = north**2 + east**2
        near = site.weight * np.exp(-0.5 * apart)
        far = site.weight / (1 + apart) ** 2
        total += near
        wide += site.weight * np.exp(-0.5 * apart / WIDE**2)
        reach += far
        colour += far[..., None] * site.colour
        kind = np.where(near > best, site.kind, kind)
        best = np.maximum(near, best)
    (west, north), (east, south) = GULF
    beyond = lat - (north + (lon - west) * (south - north) / (east - west))
    africa = ((lon >= WEST) & (lon <= EAST)) * np.clip(0.5 - beyond, 0, 1)
    area = np.interp(lat, [SOUTH, WHOLE_SOUTH, WHOLE_NORTH, NORTH], [0, 1, 1, 0]) * africa
    plains = 1.0 if height is None else np.interp(height[top:bottom, left:right], [UPLAND, HIGHLAND], [1, 0])
    grid, kinds = np.zeros((rows, columns, 3), np.float32), np.zeros(beyer.SHAPE, np.uint8)
    weight, sure, within = (np.zeros(beyer.SHAPE, np.float32) for _ in range(3))
    grid[top:bottom, left:right] = colour / np.maximum(reach, 1e-12)[..., None]
    weight[top:bottom, left:right] = (1 - np.exp(-2 * wide)) * area * plains
    # One site that counts in full gives 86 percent where it lies, and two near each other nearly all.
    sure[top:bottom, left:right] = (1 - np.exp(-2 * total)) * area * plains
    within[top:bottom, left:right] = np.interp(lat, [GUARD_SOUTH, GUARD_WHOLE, WHOLE_NORTH, NORTH], [0, 1, 1, 0]) * africa
    kinds[top:bottom, left:right] = kind
    return grid, weight, kinds, sure, within


def highest(heights: np.ndarray, latitude: float, longitude: float) -> float:
    """The highest ground within MOUNTAIN_REACH of a place, in metres."""
    per_degree = heights.shape[0] // 180
    row, column = int((90 - latitude) * per_degree), int((longitude + 180) * per_degree)
    reach = int(MOUNTAIN_REACH * per_degree)
    return float(np.max(heights[max(row - reach, 0) : row + reach + 1, column - reach : column + reach + 1]))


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
    # How sure the class is, and the area where no date may be drier than today.
    sure: np.ndarray
    area: np.ndarray
    share: dict[int, float]
    level: np.ndarray
    mostly_lake: np.ndarray
    # A unit vector in colour from plant cover towards bare desert.
    drier: np.ndarray
    # The share of each cell where today's picture shows watered fields rather than what the rain grows, from 0 to 1.
    watered: np.ndarray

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
        out = change * (1 - part) + (self.colour - own) * part
        # Every source has the Sahara and the Sahel wetter then than today, so no date may be drier than today's picture.
        # Where fields are watered today, the estimate of what the rain grows takes the picture's place, if it is drier.
        guard = self.area * min(1.0, self.share_at(age_ka) / GUARDED)
        today = seen @ self.drier + np.maximum(present @ self.drier - seen @ self.drier, 0) * self.watered
        excess = np.maximum((seen + out) @ self.drier - today, 0) * guard
        # A change that is mostly towards desert also loses most of its shift in hue, which would otherwise leave a haze of
        # olive over greener ground. A small change keeps its hue.
        fading = excess / (np.linalg.norm(out, axis=-1) + HUE_KEPT)
        return (out - excess[..., None] * self.drier) * (1 - fading)[..., None]

    def lake(self, age_ka: int) -> np.ndarray:
        return self.level if age_ka in CHAD_KA else np.zeros_like(self.level)

    def classes(self, age_ka: float, biome: np.ndarray) -> np.ndarray:
        """The model's classes, with those of the evidence where it counts for at least half of the colour."""
        out = np.where((self.share_at(age_ka) * self.sure >= 0.5) & (biome != beyer.WATER), self.kind, biome)
        return np.where(self.mostly_lake, LAKE, out).astype(np.uint8) if age_ka in CHAD_KA else out.astype(np.uint8)


def records() -> list[SourceRecord]:
    return [get_source(module.SOURCE_ID) for module in SOURCES]


def stored(data_dir: Path, source_id: str):
    """A function from a file's name to where it is stored."""
    lock = load_lock(SOURCES_DIR, source_id)
    if lock is None:
        raise RuntimeError(f"run atlas fetch {source_id} first")
    return lambda name: raw_path(data_dir, lock.get(name).sha256)


def read(data_dir: Path) -> tuple[namphora.Namphora, list[biome6000.Site]]:
    return namphora.read(stored(data_dir, namphora.SOURCE_ID)), biome6000.read(stored(data_dir, biome6000.SOURCE_ID)(biome6000.FILE))


def load(data_dir: Path, now: beyer.Slice, natural: np.ndarray, heights: np.ndarray, irrigated: np.ndarray) -> GreenSahara:
    """`now` is the climate model's slice for today, `natural` the estimated colour of today's land without farms in each
    half-degree cell, `heights` the terrain, and `irrigated` the share of each cell's land that is watered fields today."""
    data, biomes = read(data_dir)
    land = now.biome != beyer.WATER
    analogues = Analogues(data, on_land(natural, land), on_land(now.biome, land))
    colours = on_land(natural, land)
    sites = evidence(data, biomes, analogues, colours, lambda latitude, longitude: highest(heights, latitude, longitude))
    counts = dict(zip(beyer.AGES_KA, wet_sites_by_age(data.fossil, data.taxa, beyer.AGES_KA)))
    return GreenSahara(*spread(sites, mean_heights(heights)), shares(counts), *chad_level(heights), drier(palette(biomes, colours)),
                       np.clip(irrigated / WATERED, 0, 1))


def drier(colour_of: dict[int, np.ndarray]) -> np.ndarray:
    """The direction in colour from today's savanna to today's desert."""
    towards = colour_of[BIOME_CLASSES["desert"]] - colour_of[BIOME_CLASSES["tropical savanna"]]
    return towards / np.linalg.norm(towards)


def mean_heights(heights: np.ndarray) -> np.ndarray:
    """The mean height of each half-degree cell between the latitudes and longitudes of the evidence, and 0 elsewhere."""
    rows, columns = beyer.SHAPE
    k = heights.shape[0] // rows
    top, bottom = (int(v) for v in cells_at([NORTH + 5, SOUTH - 5], 0)[0])
    out = np.zeros(beyer.SHAPE, np.float32)
    for row in range(top, bottom):
        out[row] = np.asarray(heights[row * k : (row + 1) * k], np.float32).reshape(k, columns, k).mean(axis=(0, 2))
    return out
