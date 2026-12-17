"""The State of Berlin's maps of the historic middle from 1650 to 1945, read by their colours.

The maps of "Städtebauliche Entwicklung Berlins seit 1650 in Karten" colour each block by its use: houses, shops,
public buildings, the court, industry, gardens and fields, parks and water. Read by colour they give, for each map's
year, the ground that was built on and the water. The map of 1945 colours each building by its damage: destroyed, or
damaged and fit to be rebuilt. Its buildings are those of about 1940, so it gives their outlines too.

The maps cover a window of 3.3 by 3.1 km. Their blocks are blocks, not houses, until the map of 1945.
"""

from __future__ import annotations

import itertools
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import shapely
from affine import Affine
from rasterio.features import shapes as traced
from rasterio.warp import transform
from scipy import ndimage

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.importers import berlin_gdi

# The maps of the land, in their order.
YEARS = (1650, 1690, 1750, 1800, 1850, 1880, 1910, 1940)
DAMAGE = 1945
# Lines of the modern map under the colours, and lettering, are narrower than this many metres.
THIN = 5
# Blocks and buildings smaller than this, in square metres, are scraps of lettering or of lines.
SCRAP = 120
# Colours are averaged over squares of this many metres before they are read.
SMOOTH = 5
# The maps that draw the town wall and the fortress as magenta lines. Pieces shorter than this many metres are lettering
# and the outlines of public buildings.
WALLS, PIECE = (1650, 1690), 120


def _hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hue in degrees, saturation and value from 0 to 1."""
    a = rgb.astype(np.float32) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    high, low = a.max(axis=-1), a.min(axis=-1)
    span = high - low
    hue = np.zeros_like(high)
    some = span > 1e-6
    red = some & (high == r)
    green = some & (high == g) & ~red
    blue = some & ~red & ~green
    hue[red] = ((g - b)[red] / span[red]) % 6
    hue[green] = (b - r)[green] / span[green] + 2
    hue[blue] = (r - g)[blue] / span[blue] + 4
    return hue * 60, np.where(high > 0, span / np.maximum(high, 1e-6), 0), high


def classes(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Which pixels of a map of the land are built on, which are water, and which the map colours at all.

    Built is every colour of a use: the pinks of houses, the browns of shops, the magenta of public buildings and the
    greys of industry. Not built are the white streets, the yellow main roads, the yellow-green gardens and fields, the
    greens of parks and the orange of the court's palaces and gardens, which the landmarks stand for.
    """
    # The scans are grainy, the later ones most: a pixel of water may be nearly white beside a blue one.
    hue, saturation, value = _hsv(ndimage.uniform_filter(rgb.astype(np.float32), size=(SMOOTH, SMOOTH, 1)))
    water = (hue > 185) & (hue < 230) & (saturation > 0.18) & (value > 0.55)
    yellow = (hue >= 40) & (hue < 80) & (saturation > 0.3) & (value > 0.8)
    green = (hue >= 80) & (hue < 175) & (saturation > 0.15)
    court = (hue >= 18) & (hue < 40) & (saturation > 0.55) & (value > 0.85)
    white = (saturation < 0.12) & (value > 0.82)
    built = ~(water | yellow | green | court | white)
    # The early maps colour only the town and the land around it, and leave the modern map bare beyond.
    small = ndimage.zoom((saturation > 0.2).astype(np.float32), 1 / 8, order=1) > 0.5
    small = ndimage.binary_opening(small, structure=_round(1))
    small = ndimage.binary_fill_holes(ndimage.binary_closing(small, structure=_round(5)))
    drawn = np.kron(small, np.ones((8, 8), bool))[: rgb.shape[0], : rgb.shape[1]]
    drawn = np.pad(drawn, ((0, rgb.shape[0] - drawn.shape[0]), (0, rgb.shape[1] - drawn.shape[1])), mode="edge")
    return _clean(built) & drawn, _clean(water, 2) & drawn, drawn


def damage(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The buildings of the map of 1945: those destroyed, and those damaged but fit to be rebuilt."""
    smooth = ndimage.uniform_filter(rgb.astype(np.float32), size=(3, 3, 1))
    r, b = smooth[..., 0], smooth[..., 2]
    destroyed = (r < 120) & (b > 200)
    damaged = (r >= 120) & (r < 205) & (b > 215) & (b - r > 35)
    return _clean(destroyed, 1), _clean(damaged & ~destroyed, 1)


def lines(rgb: np.ndarray, step: int = 2, reach: float = 250) -> np.ndarray:
    """The magenta lines of a map, one pixel wide, at every `step` metres. Lines drawn double lie close enough to
    become one. Public buildings are magenta too, but none reaches `reach` metres from end to end."""
    hue, saturation, value = _hsv(rgb[::step, ::step])
    magenta = ((hue > 285) | (hue < 5)) & (saturation > 0.4) & (value > 0.35)
    # Lettering and the crossings of streets break the lines for a few metres.
    joined = ndimage.binary_closing(ndimage.binary_dilation(magenta, structure=_round(max(1, 4 // step))), structure=_round(max(2, 14 // step)))
    found, count = ndimage.label(joined, structure=np.ones((3, 3)))
    long = [i + 1 for i, box in enumerate(ndimage.find_objects(found)) if max(box[0].stop - box[0].start, box[1].stop - box[1].start) * step >= reach]
    return _thin(np.isin(found, long))


def _thin(mask: np.ndarray) -> np.ndarray:
    """The middle lines of a mask, by the thinning of Zhang and Suen (1984)."""
    image = np.pad(mask, 1).astype(np.uint8)
    while True:
        changed = False
        for first in (True, False):
            p = [np.roll(np.roll(image, -dy, 0), -dx, 1) for dy, dx in ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
            count = sum(p)
            turns = sum(((p[i] == 0) & (p[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8))
            if first:
                a, b = p[0] * p[2] * p[4], p[2] * p[4] * p[6]
            else:
                a, b = p[0] * p[2] * p[6], p[0] * p[4] * p[6]
            gone = (image == 1) & (count >= 2) & (count <= 6) & (turns == 1) & (a == 0) & (b == 0)
            if gone.any():
                image[gone] = 0
                changed = True
        if not changed:
            return image[1:-1, 1:-1].astype(bool)


def centrelines(thin: np.ndarray, step: int, longest: float = PIECE) -> list[shapely.LineString]:
    """The lines of a thinned mask on the city's plane, without those shorter than `longest` metres."""
    padded = np.pad(thin, 1)
    rows, columns = np.nonzero(thin)

    def at(dy: int, dx: int) -> np.ndarray:
        return padded[rows + 1 + dy, columns + 1 + dx]

    segments = []
    # A step along the diagonal only where no step across and down joins the same pixels, so that no small loops form.
    steps = {(0, 1): at(0, 1), (1, 0): at(1, 0), (1, 1): at(1, 1) & ~at(0, 1) & ~at(1, 0), (1, -1): at(1, -1) & ~at(0, -1) & ~at(1, 0)}
    for (dy, dx), ok in steps.items():
        for r, c in zip(rows[ok].tolist(), columns[ok].tolist(), strict=True):
            segments.append(((c * step, r * step), ((c + dx) * step, (r + dy) * step)))
    merged = shapely.line_merge(shapely.union_all(shapely.linestrings(segments))) if segments else shapely.MultiLineString()
    # Thinning leaves short spurs, which split the lines where they meet them.
    for _ in range(4):
        pieces = list(shapely.get_parts(merged))
        ends = np.array([[p.coords[0], p.coords[-1]] for p in pieces]).reshape(-1, 2)
        keys, counts = np.unique(np.round(ends, 3), axis=0, return_counts=True)
        degree = {tuple(k): c for k, c in zip(keys.tolist(), counts.tolist(), strict=True)}
        kept = [p for p in pieces if p.length > step * 10 or min(degree[tuple(np.round(p.coords[0], 3))], degree[tuple(np.round(p.coords[-1], 3))]) > 1]
        merged = shapely.line_merge(shapely.union_all(kept))
    out = []
    for piece in shapely.get_parts(merged):
        piece = piece.simplify(step * 1.5)
        if piece.length >= longest:
            coords = np.array(piece.coords)
            out.append(shapely.LineString(_to_plane(np.column_stack([TO_MAP.c + coords[:, 0] + step / 2, TO_MAP.f - coords[:, 1] - step / 2]))))
    return out


def _round(radius: int) -> np.ndarray:
    return np.hypot(*np.mgrid[-radius:radius + 1, -radius:radius + 1]) <= radius


def _clean(mask: np.ndarray, thin: int = THIN) -> np.ndarray:
    """Without the thin lines of the modern map on top of the colours, and without the gaps that its lettering leaves."""
    opened = ndimage.binary_opening(mask, structure=_round(thin))
    return ndimage.binary_closing(opened, structure=_round(max(2, thin - 1)))


def _to_plane(coords: np.ndarray) -> np.ndarray:
    """Metres of EPSG:25833 to metres on the city's plane."""
    lon, lat = transform(berlin_gdi.MAP_CRS, "EPSG:4326", coords[:, 0], coords[:, 1])
    return np.column_stack(place.to_plane(np.array(lon), np.array(lat)))


TO_MAP = Affine(1, 0, berlin_gdi.WINDOW[0], 0, -1, berlin_gdi.WINDOW[3])


def areas(mask: np.ndarray, smallest: float = SCRAP, tolerance: float = 1.2) -> shapely.Geometry:
    """The areas of a mask on the city's plane."""
    found = [shapely.geometry.shape(shape) for shape, on in traced(mask.astype(np.uint8), mask=mask, transform=TO_MAP) if on]
    found = [shape.simplify(tolerance) for shape in found if shape.area >= smallest]
    return shapely.transform(shapely.make_valid(shapely.union_all(found)), _to_plane)


@dataclass
class Maps:
    """What the maps give, on the city's plane: the built ground and the water of each map's year, the outlines of
    the buildings of 1945 by their damage, and the window that the maps cover."""

    built: dict[int, shapely.Geometry]
    water: dict[int, shapely.Geometry]
    drawn: dict[int, shapely.Geometry]
    destroyed: shapely.Geometry
    damaged: shapely.Geometry
    window: shapely.Geometry
    # The town wall of 1650 and the fortress of 1690 as lines.
    walls: dict[int, list[shapely.LineString]]

    @classmethod
    def read(cls, data_dir: Path) -> Maps:
        lock = city.lock(berlin_gdi.SOURCE_ID)
        key = "".join(lock.get(f"map-{year}.png").sha256[:6] for year in (*YEARS, DAMAGE))
        return city_kept(data_dir, f"maps3-{key}", lambda: cls._read(lock, data_dir))._filled()

    def _filled(self) -> Maps:
        """Where a map leaves a place out, such as under its labels, the map before it stands in."""
        built, water, drawn = dict(self.built), dict(self.water), dict(self.drawn)
        for before, year in itertools.pairwise(YEARS):
            missing = drawn[before].difference(drawn[year])
            built[year] = shapely.union_all([built[year], built[before].intersection(missing)])
            water[year] = shapely.union_all([water[year], water[before].intersection(missing)])
            drawn[year] = shapely.union_all([drawn[year], drawn[before]])
        return replace(self, built=built, water=water, drawn=drawn)

    @classmethod
    def _read(cls, lock, data_dir: Path) -> Maps:
        with ProcessPoolExecutor(len(YEARS) + 1, mp_context=multiprocessing.get_context("fork")) as pool:
            read = pool.map(_one, [(lock, data_dir, year) for year in YEARS])
            ruins = pool.submit(_ruins, lock, data_dir)
            drawn = {year: pool.submit(_walls, lock, data_dir, year) for year in WALLS}
            found = dict(zip(YEARS, read, strict=True))
            destroyed, damaged = ruins.result()
            walls = {year: done.result() for year, done in drawn.items()}
        built, water, drawn = ({year: parts[i] for year, parts in found.items()} for i in range(3))
        west, south, east, north = berlin_gdi.WINDOW
        window = shapely.transform(shapely.box(west, south, east, north).segmentize(50), _to_plane)
        return cls(built, water, drawn, destroyed, damaged, window, walls)

    def first(self, at: shapely.Point) -> int | None:
        """The first map's year in which a place is built on, or None."""
        return next((year for year in YEARS if self.built[year].contains(at)), None)

    def after(self, at: shapely.Point, since: int) -> int | None:
        """The first map's year after `since` in which a place is no longer built on, or None."""
        return next((year for year in YEARS if year > since and not self.built[year].contains(at)), None)


def _one(task: tuple) -> tuple:
    lock, data_dir, year = task
    with place.visit(place.BERLIN):
        land, wet, coloured = classes(berlin_gdi.picture(lock, data_dir, year))
        return areas(land, 400), areas(wet, 400, 2.0), areas(coloured, 10_000, 5.0)


def _ruins(lock, data_dir: Path) -> tuple:
    with place.visit(place.BERLIN):
        destroyed, damaged = damage(berlin_gdi.picture(lock, data_dir, DAMAGE))
        return areas(destroyed, 25, 0.8), areas(damaged, 25, 0.8)


def _walls(lock, data_dir: Path, year: int, step: int = 2) -> list[shapely.LineString]:
    with place.visit(place.BERLIN):
        return centrelines(lines(berlin_gdi.picture(lock, data_dir, year), step), step)


def city_kept(data_dir: Path, name: str, make):
    """What `make` makes, kept in data/derived under a name of the city."""
    import pickle

    kept = data_dir / "derived" / f"{place.here().id}-{name}.pickle"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    made = make()
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(pickle.dumps(made))
    return made
