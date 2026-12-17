"""Lake Texcoco around Tenochtitlan in every age, and the level ground of its bed.

The lake's outer shore follows today's ground: where it lies below the height of `shore` in content/mexico_city/
geography.yaml, inside a basin drawn loosely by hand, was lake at its largest. The edges of the valley sank little, so
there the old shore still shows. In the middle the city has sunk by up to about 9 metres since 1900, unevenly, so the bed
of the lake is drawn level. The islands, the withdrawal of the lake to the east and the flood of 1629 are drawn by hand.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from affine import Affine
from PIL import Image
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry.base import BaseGeometry
from shapely.ops import substring

from atlas.derivations import city
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.derivations.mexico_city.work import spread
from atlas.fetch import raw_path
from atlas.importers import inegi_ground

# Pieces of lake smaller than this, in square metres, are hollows in today's ground, and smaller islands are mounds.
POND, MOUND = 400_000, 60_000
# The bed's level ground meets today's over this many metres beyond its edge.
BLEND = 350.0
# Ditches between the beds of the chinampas are one cell of the shore pictures wide, every third cell, so that they show.
DITCH, DITCH_EVERY = 2 * place.HALF / ground.COVER_CELLS, 3
# Land made in the lake before this year stands this many metres above the water.
BUILT, BANK = 1530, 1.2


def bare(data_dir: Path) -> ground.Ground:
    """Today's ground from INEGI's charts, which have neither houses nor trees.

    Putting the charts together takes half a minute, so the result is kept in data/derived, by the checksums of the charts.
    """
    files = city.lock(inegi_ground.SOURCE_ID).files
    kept = data_dir / "derived" / f"{place.here().id}-ground-{hashlib.sha256(''.join(f.sha256 for f in files).encode()).hexdigest()[:12]}.npz"
    if kept.exists():
        with np.load(kept) as saved:
            return ground.Ground(saved["all"], saved["inner"])
    read = spread(lambda i: inegi_ground.read(raw_path(data_dir, files[i].sha256)), len(files))
    found = ground.heights([ground.Raster(heights, corner, inegi_ground.CRS, inegi_ground.STEP) for heights, corner in read])
    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, all=found.all, inner=found.inner)
    return found


def _below(grid: np.ndarray, height: float) -> BaseGeometry:
    """Where a grid of the whole ground lies below a height, as areas on the plane."""
    cell = 2 * place.HALF / grid.shape[0]
    low = ndimage.gaussian_filter(grid, 3) < height
    found = [shapely.geometry.shape(s) for s, value in shapes(low.astype(np.uint8), transform=Affine(cell, 0, -place.HALF, 0, -cell, place.HALF)) if value == 1]
    return shapely.union_all(found)


def _held(shape: BaseGeometry, smallest: float, hole: float) -> BaseGeometry:
    """Without parts smaller than `smallest` and holes smaller than `hole`."""
    parts = []
    for part in place.polygons(shape):
        if part.area >= smallest:
            parts.append(shapely.Polygon(part.exterior, [r for r in part.interiors if shapely.Polygon(r).area >= hole]))
    return shapely.union_all(parts)


# Hand-drawn shores bend in waves of these lengths and heights, in metres, so that they do not look drawn with a ruler.
WAVES = ((2300.0, 110.0), (870.0, 55.0), (330.0, 22.0), (140.0, 9.0))


def _wavy(coords: list[tuple[float, float]], seed: int, scale: float = 1.0) -> list[tuple[float, float]]:
    """A line through `coords`, bent sideways in waves."""
    line = shapely.LineString(coords)
    steps = np.arange(0, line.length, 30.0)
    points = np.array([line.interpolate(s).coords[0] for s in [*steps, line.length]])
    ahead = np.gradient(points, axis=0)
    normal = np.stack([-ahead[:, 1], ahead[:, 0]], axis=1) / np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
    along = np.append(steps, line.length)
    phases = np.random.default_rng(seed).uniform(0, 2 * np.pi, len(WAVES))
    offset = scale * sum(height * np.sin(2 * np.pi * along / length + phase) for (length, height), phase in zip(WAVES, phases))
    # The ends stay where they were drawn.
    offset = offset * np.clip(np.minimum(along, along[-1] - along) / 300.0, 0, 1)
    return [tuple(p) for p in points + normal * offset[:, None]]


def _wavy_area(points: list[list[float]], seed: int, scale: float = 1.0) -> BaseGeometry:
    ring = shapely.LinearRing(place.area(points).exterior)
    return shapely.make_valid(shapely.Polygon(_wavy(list(ring.coords), seed, scale)))


def _rounded(shape: BaseGeometry) -> BaseGeometry:
    """Without the sharp corners of a shape drawn by hand: the smaller the shape, the less rounded."""
    reach = float(np.clip(np.sqrt(shape.area) * 0.08, 6, 90))
    return shape.buffer(-reach).buffer(reach * 1.6).buffer(-reach * 0.6)


def _west_of(points: list[list[float]], seed: int) -> BaseGeometry:
    """The land west of a line from north to south, which reaches beyond the ground at both ends."""
    line = _wavy([place.spot(p) for p in points], seed)
    far = place.HALF * 1.6
    return shapely.make_valid(shapely.Polygon([(line[0][0], far), *line, (line[-1][0], -far), (-far, -far), (-far, far)]))


@dataclass
class Lake:
    """The lake at its largest, the land in it with the year from which each piece was land, and the floods."""

    bed: BaseGeometry
    land: list[tuple[int, BaseGeometry]]
    floods: list[tuple[int, int, BaseGeometry]]
    canals: list[tuple[int, int, BaseGeometry]]
    level: float
    # Ditches too narrow for the rounding of the banks: those between the beds of the chinampas.
    ditches: list[tuple[int, int, BaseGeometry]] = field(default_factory=list)

    def at(self, year: int) -> BaseGeometry:
        """The water in a year."""
        dry = shapely.union_all([shape for since, shape in self.land if since <= year])
        water = self.bed.difference(dry)
        wet = [shape for start, end, shape in [*self.floods, *self.canals] if start <= year < end]
        # Round the corners of the hand-drawn land a little, as banks are.
        rounded = shapely.union_all([water, *wet]).buffer(6).buffer(-14).buffer(8)
        return shapely.union_all([rounded, *(shape for start, end, shape in self.ditches if start <= year < end)])

    @property
    def years(self) -> list[int]:
        return sorted({since for since, _ in self.land} | {y for start, end, _ in [*self.floods, *self.canals, *self.ditches] for y in (start, end)})


def lake(geography: dict, heights: ground.Ground) -> Lake:
    entry = geography["lake"]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    basin = _wavy_area(entry["basin"], 99)
    bed = _held(_below(heights.all, entry["shore"]).intersection(basin), POND, MOUND)
    bed = _held(bed.buffer(60).buffer(-120).buffer(60), POND, MOUND).intersection(window)
    # Islands built of chinampas have uneven edges too, but less so than the open shore.
    pieces = [*entry["islands"], *entry.get("chinampas", [])]
    land = [(place.year(i["from"]), _rounded(_wavy_area(i["area"], 200 + n, min(0.4, place.area(i["area"]).area / 2.5e6)))) for n, i in enumerate(pieces)]
    land += [(place.year(r["year"]), _west_of(r["line"], n)) for n, r in enumerate(entry["retreat"])]
    land += [(place.year(d["year"]), _wavy_area(d["area"], 100 + n)) for n, d in enumerate(entry.get("dried", []))]
    floods = [(place.year(f["from"]), place.year(f["until"]), _flooded(f, bed)) for f in entry["floods"]]
    canals, ditches = [], [(place.year(c["from"]), place.year(c.get("to", 1900)), _ditches(place.area(c["area"]))) for c in entry.get("chinampas", [])]
    for c in entry["canals"]:
        # The rounding of the banks closes water narrower than 16 metres, and the shore pictures lose what is narrower than a cell.
        narrow = c["width"] < 16
        shape = place.line(c["points"]).buffer(max(c["width"], DITCH * 1.05) / 2 if narrow else c["width"] / 2, cap_style="flat")
        for start, end in _open(place.year(c["from"]), place.year(c["to"]), [[place.year(y) for y in gap] for gap in c.get("choked", [])]):
            (ditches if narrow else canals).append((start, end, shape))
    return Lake(bed, land, floods, canals, entry["level"], ditches)


def _open(start: int, end: int, choked: list[list[int]]) -> list[tuple[int, int]]:
    """The years a canal holds water, without those when rubble or mud choked it."""
    spans = [(start, end)]
    for first, last in choked:
        spans = [part for a, b in spans for part in ((a, min(b, first)), (max(a, last), b)) if part[0] < part[1]]
    return spans


def ditches(x0: float, x1: float) -> np.ndarray:
    """The western edges of the ditches between x0 and x1, on the cells of the shore pictures."""
    every = DITCH * DITCH_EVERY
    return np.arange(np.ceil((x0 + place.HALF) / every) * every - place.HALF, x1, every)


def _ditches(shape: BaseGeometry) -> BaseGeometry:
    """Straight ditches from north to south between the beds of chinampas, with willows along both banks (trees.py)."""
    x0, y0, x1, y1 = shape.bounds
    return shapely.union_all([shapely.box(x, y0 - 10, x + DITCH, y1 + 10) for x in ditches(x0, x1)]).intersection(shape.buffer(-4))


def _flooded(flood: dict, bed: BaseGeometry) -> BaseGeometry:
    """A flood's water on the lake's old bed, without the places that stayed dry."""
    kept = shapely.union_all([place.area(a) for a in flood.get("except", [])])
    return place.area(flood["area"]).intersection(bed).difference(kept)


def waters(found: Lake, today: BaseGeometry, until: int) -> Waters:
    """Today's water, and the whole water until each year that something changed, up to the year when the lake is gone.

    Today's ponds and reservoirs outside the old lake count from 1900 on, when most were made.
    """
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ponds = today.difference(found.bed)
    ages, last = [], place.here().first
    for year in [y for y in found.years if y <= until]:
        if year > last:
            water = found.at(last).intersection(window)
            ages.append((year - 1, shapely.union_all([water, ponds]) if last >= 1900 else water))
            last = year
    return Waters(today, ages)


def write(folder: Path, found: Waters) -> list[dict]:
    """The pictures of the earlier shores, three to a file, as city/shores.py writes them, but each age in a process of its own."""
    years = found.years
    layers = spread(lambda i: ground.into(found.before(years[i])), len(years))
    entries = []
    for first in range(0, len(years), 3):
        name = f"shores-{first // 3}.webp"
        group = layers[first:first + 3]
        group += [np.zeros_like(group[0])] * (3 - len(group))
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.dstack(group).astype(np.uint8)).save(path, lossless=True, quality=100, method=4, exact=True)
        entries += [{"until": year, "path": f"{folder.name}/{name}", "channel": i} for i, year in enumerate(years[first:first + 3])]
    return entries


@dataclass
class Dry:
    """Tells from when on a place is land. Floods do not count, since the houses stood in them."""

    found: Lake

    def __post_init__(self) -> None:
        shapely.prepare(self.found.bed)
        for _, shape in self.found.land:
            shapely.prepare(shape)

    def many(self, x: np.ndarray, y: np.ndarray) -> list[int | None]:
        """`since` for many places at once."""
        first = np.full(len(x), place.NOW)
        for year, shape in self.found.land:
            held = shapely.contains_xy(shape, x, y)
            first[held] = np.minimum(first[held], year)
        inside = shapely.contains_xy(self.found.bed, x, y)
        return [int(f) if i else None for f, i in zip(first.tolist(), inside.tolist(), strict=True)]

    def since(self, at: shapely.Point) -> int | None:
        if not self.found.bed.contains(at):
            return None
        return min((year for year, shape in self.found.land if shape.contains(at)), default=place.NOW)


def levelled(heights: ground.Ground, found: Lake) -> ground.Ground:
    """The ground with the lake's bed level, and nowhere lower than it, rising to today's ground beside it.

    The islands and the chinampas of before the conquest rise a little above the water, so that their edges show as banks.
    """
    banks = shapely.union_all([shape for since, shape in found.land if since < BUILT]).intersection(found.bed)
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        cell = 2 * half / grid.shape[0]
        away = ndimage.distance_transform_edt(~_mask(found.bed, half, grid.shape[0])) * cell
        part = np.clip(away / BLEND, 0, 1)
        part = part * part * (3 - 2 * part)
        raised = np.maximum(grid, found.level)
        level = found.level + BANK * np.clip(ndimage.distance_transform_edt(_mask(banks, half, grid.shape[0])) * cell / 30.0, 0, 1)
        grids.append(level + (raised - level) * part)
    return ground.Ground(*grids)


def farmed(found: Lake) -> BaseGeometry:
    """The lake's bed that became fields and town before the lake withdrew far from the city, unlike the salt flats further east."""
    return shapely.union_all([shape for since, shape in found.land if since < 1700]).intersection(found.bed)


def _mask(shape: BaseGeometry, half: float, cells: int) -> np.ndarray:
    from rasterio.features import rasterize

    cell = 2 * half / cells
    return rasterize([shape], (cells, cells), transform=Affine(cell, 0, -half, 0, -cell, half)).astype(bool)


def bridged(walls: list[dict], found: Lake, every: float = 700.0, gap: float = 10.0) -> tuple[list[dict], list[dict]]:
    """The causeways with cuts through them where they cross open water, and a wooden bridge over each cut. The cuts let the
    water through and could be opened against an enemy. How many there were on each causeway is not known."""
    out, bridges = [], []
    for wall in walls:
        if not wall["name"].startswith("Causeway"):
            out.append(wall)
            continue
        line = place.line(wall["points"])
        # Water from the causeway's first year until the conquest, when it mattered most.
        start, end = place.year(wall["from"]), place.year(wall["to"])
        water = found.at(start + 1).intersection(found.at(min(end - 1, 1519)))
        shapely.prepare(water)
        cuts = [d for d in np.arange(every / 2, line.length - 150, every) if d > 150 and water.contains(line.interpolate(d).buffer(gap * 2))]
        ends = [0.0, *(d for cut in cuts for d in (cut - gap / 2, cut + gap / 2)), line.length]
        out.append({**{k: v for k, v in wall.items() if k != "points"}, "lines": [substring(line, a, b) for a, b in zip(ends[::2], ends[1::2], strict=True)]})
        bridges += [{"name": f"Bridge on the {wall['name']}", "from": wall["from"], "to": wall["to"], "width": wall["width"] - 1, "surface": "wood",
                     "shape": substring(line, cut - gap, cut + gap), "clear": 2.6, "span": gap * 2} for cut in cuts]
    return out, bridges


def banks(geography: dict) -> list[dict]:
    """The banks of earth dug out of the Gran Canal, along both its sides."""
    out = []
    for canal in geography["lake"]["canals"]:
        if canal.get("banks"):
            line, reach = place.line(canal["points"]), canal["width"] / 2 + canal["banks"] / 2 + 2
            out.append({"name": f"Banks of the {canal['name']}", "from": canal["from"], "to": canal["to"], "width": canal["banks"], "height": 2.5,
                        "surface": "causeway", "lines": [line.offset_curve(reach), line.offset_curve(-reach)]})
    return out
