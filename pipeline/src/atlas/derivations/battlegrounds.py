"""The ground of the battles that have a file in content/battlefields, whose README says how to write one.

Writes `<release>/battlegrounds/<happening>.json`, `<happening>.webp` and `index.json`, in the format of battlefields.py,
which holds the 15 grounds taken over from World at War. The heights are today's, from Copernicus DEM GLO-30. From
OpenStreetMap comes only what a file names, since most of what stands there now is younger than the battle.

`python -m atlas.derivations.battlegrounds check [id]` reads the files and lists what is wrong with them.
`python -m atlas.derivations.battlegrounds near <id> [word]` lists what OpenStreetMap has in the box of a file, to name in it.
"""

from __future__ import annotations

import io
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Annotated

import numpy as np
import rasterio
import rasterio.features
import rasterio.transform
import shapely
import yaml
from PIL import Image
from pydantic import Field, ValidationError, model_validator
from rasterio.enums import Resampling
from rasterio.merge import merge
from scipy import ndimage
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import Uncertainty, VectorSet, build_catalogue, write_vectors
from atlas.derivations import happenings
from atlas.derivations.battlefields import field
from atlas.derivations.shores import sea
from atlas.fetch import load_lock, raw_path
from atlas.handwritten import Id, Point, Source, Strict, Text
from atlas.importers import DOWNLOADS, copernicus_dem, osm
from atlas.paths import REPO, SOURCES_DIR, data_dir
from atlas.sources import SourceRecord, publication_blockers

SOURCE_ID = "battlegrounds"
CONTENT = REPO / "content" / "battlefields"
METHOD = (
    "Drawn by hand from the works that each battle names, on today's relief. Streams and coasts are mostly today's from OpenStreetMap. "
    "Roads, railways, reservoirs and suburbs of later times are left out."
)
UNCERTAINTY = "Each battle's text says which villages, roads, woods and shores are estimates. The heights are today's."
ATTRIBUTION = (
    "Battlegrounds by Atlas at hand (CC BY-SA 4.0), with relief from Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and "
    "Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved), changed, and shapes from "
    "© OpenStreetMap contributors (ODbL)"
)
RELIEF = "Copernicus DEM GLO-30, a survey by satellite of 2011 to 2015"
# What the map can draw: covers of web/src/happenings/field/field.ts, and features of drawField.ts by the shape they need.
COVERS = {"ploughland", "stubble", "winter-grain", "fallow", "meadow", "pasture", "gardens", "marsh", "heath", "woods", "vineyard", "pond",
          "sand", "bocage", "paddy", "flooded", "camp", "snow", "ice"}
AREAS = {"town", "village", "water", "ice", "marsh", "woods", "shoal", "square", "block", "building", "castle", "church", "burnt"}
LINES = {"road", "track", "railway", "river", "frozen-river", "stream", "ditch", "wall", "earthwork", "hedge", "fence", "moat", "depth"}
POINTS = {"hill", "cape", "sector", "church", "castle", "windmill", "gate", "strongpoint", "battery", "monument", "island", "beach", "town", "village"}
# Areas without heights of their own.
WET = {"water", "ice", "pond"}
# Features of today's map that a file gets only by their number, never by their name.
MODERN = {"motorway", "motorway_link", "trunk", "trunk_link", "construction", "proposed"}
# Metres over which the heights are smoothed: roofs, treetops and road banks go, and hills stay.
SMOOTH = 60.0
# The most pixels a picture of the relief has across.
WIDEST = 1600
# Contours come this many metres apart, and about this many of them.
INTERVALS, MANY = (2, 5, 10, 20, 50, 100), 22

Ring = Annotated[list[Point], Field(min_length=3)]
Line = Annotated[list[Point], Field(min_length=2)]
Box = tuple[float, float, float, float]


class Shape(Strict):
    """Something on the ground on the day, with one way of saying where."""

    kind: str
    name: Text | None = None
    named: bool = True
    # The town or village of a block of houses. One of more than 12 blocks gets closed rows, as a town.
    settlement: Text | None = None
    # How it is known that it was there then: the work that says so, or why it is likely.
    basis: Text
    estimate: bool = False
    at: Point | None = None
    # With `at`, an area of this size in metres from west to east and from south to north, turned clockwise by `turn` degrees.
    across_m: tuple[Annotated[float, Field(gt=0)], Annotated[float, Field(gt=0)]] | None = None
    turn: float = 0
    line: Line | None = None
    polygon: Ring | None = None
    # OpenStreetMap's features with these names, or with these numbers such as w123 and r123.
    osm: list[Text] | None = None
    # The sea beside OpenStreetMap's coastline.
    sea: bool = False
    # Pieces of that coastline which the extract lacks, as beyond a border, with the land on their left. Their ends join the nearest loose end.
    coast: list[Line] = []
    # Areas that belong to it too, as sea that is land today, and areas that do not.
    plus: list[Ring] = []
    minus: list[Ring] = []
    width_m: Annotated[float, Field(gt=0)] | None = None
    smooth: bool = True
    # Times as in a happening.
    from_: str | None = Field(None, alias="from")
    until: str | None = None

    @model_validator(mode="after")
    def _one(self) -> Shape:
        if sum((self.at is not None, self.line is not None, self.polygon is not None, self.osm is not None, self.sea)) != 1:
            raise ValueError("it has exactly one of at, line, polygon, osm and sea")
        if self.across_m and self.at is None:
            raise ValueError("across_m needs `at`")
        if (self.plus or self.minus) and not (self.polygon or self.osm or self.sea):
            raise ValueError("plus and minus change an area")
        if self.coast and not self.sea:
            raise ValueError("coast adds to the coastline of the sea")
        if self.sea and self.kind not in WET:
            raise ValueError("the sea is of the kind water, or ice where it is frozen")
        for time in (self.from_, self.until):
            if time is not None:
                happenings._minute(time)
        return self


class Younger(Strict):
    """A heap, a pit or a group of tall roofs that people made since, which the heights of today show."""

    name: Text
    # Its outline, with a little of the old ground around it.
    polygon: Ring


class Ground(Strict):
    id: Id
    # West, south, east and north.
    box: Box
    # What grew on most of it.
    cover: str
    cover_basis: Text
    # The source of today's shapes, such as openstreetmap-greece-2026.
    openstreetmap: str | None = None
    # Metres between contours, where the map should not choose.
    interval: Annotated[int, Field(gt=0)] | None = None
    smooth_m: Annotated[float, Field(gt=0)] = SMOOTH
    # False where today's heights say nothing of that day, as in a city that has dug its hills away. The ground is then flat.
    relief: bool = True
    # What is taken out of today's heights. The ground there then runs on from its rim.
    levelled: list[Younger] = []
    areas: list[Shape] = []
    features: list[Shape]
    # What the panel tells of the ground: how it differs from today's and what is not known. The rest it lists by itself.
    notes: Annotated[list[Text], Field(min_length=1)]
    sources: Annotated[list[Source], Field(min_length=1)]

    @model_validator(mode="after")
    def _together(self) -> Ground:
        wrong = []
        west, south, east, north = self.box
        if not (west < east and south < north):
            wrong.append("box is west, south, east, north")
        wrong += [f"no cover {kind}" for kind in sorted({self.cover, *(a.kind for a in self.areas)} - COVERS)]
        for one in self.features:
            what = LINES if one.line else POINTS if one.at and not one.across_m else AREAS | LINES if one.osm else AREAS
            if one.kind not in what:
                wrong.append(f"{one.name or one.kind}: a {one.kind} cannot have that shape")
        wrong += [f"{one.name or one.kind}: a cover needs an area" for one in self.areas if one.line or (one.at and not one.across_m)]
        if self.openstreetmap is None and any(one.osm or one.sea for one in [*self.areas, *self.features]):
            wrong.append("name the source `openstreetmap`")
        if self.openstreetmap is not None and self.openstreetmap not in DOWNLOADS:
            wrong.append(f"no source {self.openstreetmap}")
        if wrong:
            raise ValueError("; ".join(wrong))
        return self


def read(path: Path) -> tuple[Ground | None, list[str]]:
    try:
        found = Ground.model_validate(yaml.load(path.read_text(), happenings.READER))
    except ValidationError as error:
        return None, [f"{path.name}: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
    return found, [] if found.id == path.stem else [f"{path.name}: its id is {found.id}, and the file must be named after it"]


def everything() -> tuple[list[Ground], list[str]]:
    pairs = [read(path) for path in sorted(CONTENT.glob("*.yaml"))]
    grounds = [one for one, _ in pairs if one]
    return grounds, [*(fault for _, faults in pairs for fault in faults),
                     *(f"{one.id}: there is no happening of that name" for one in grounds if not (happenings.CONTENT / f"{one.id}.yaml").exists())]


# --- today's shapes


def today(one: Ground, data: Path) -> list[osm.Feature]:
    """What OpenStreetMap has in the box and may be asked for, kept from the first reading of the large file, or of several, as for New York."""
    if one.openstreetmap is None:
        return []
    # Some sources hold an extract for each of several states.
    files = [file.sha256 for file in load_lock(SOURCES_DIR, one.openstreetmap).files]
    stamp = " ".join(files)
    kept = data / "derived" / SOURCE_ID / f"{one.id}.json"
    if kept.exists():
        found = json.loads(kept.read_text())
        if found["sha256"] == stamp and shapely.box(*found["box"]).covers(shapely.box(*one.box)):
            return [osm.Feature(id, tags, shapely.from_wkt(shape)) for id, tags, shape in found["features"]]
    # What crosses a border is in both states' files.
    read = {(f.id, f.shape.geom_type): f for file in files for f in osm.read(raw_path(data, file), one.box)}
    features = [f for f in read.values() if not {"building", "building:part", "barrier", "amenity"} & f.tags.keys()]
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps({"sha256": stamp, "box": one.box, "features": [(f.id, f.tags, shapely.to_wkt(f.shape, rounding_precision=6)) for f in features]}, ensure_ascii=False))
    return features


def _modern(tags: dict[str, str]) -> bool:
    return tags.get("highway") in MODERN or "railway" in tags or "reservoir" in (tags.get("water"), tags.get("landuse"))


def asked(shape: Shape, features: list[osm.Feature]) -> BaseGeometry:
    """OpenStreetMap's shape of what a file names. Raises if it has no such thing."""
    out, line = [], shape.kind in LINES
    for want in shape.osm or ():
        found = [f.shape for f in features if f.id == want or (want in (f.tags.get("name"), f.tags.get("name:en")) and not _modern(f.tags))]
        found = [s for s in found if s.geom_type.endswith("LineString") == line]
        if not found:
            raise ValueError(f"OpenStreetMap has no {'line' if line else 'area'} {want!r} in the box")
        out += found
    return shapely.union_all(out)


def _uneven(at: Point, across: tuple[float, float], turn: float) -> shapely.Polygon:
    """An area of a size, not quite round, for a village whose outline nobody knows."""
    angle = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    bulge = 1 + 0.12 * np.sin(angle * 3 + at[0] * 997) + 0.08 * np.sin(angle * 5 + at[1] * 991)
    x, y = across[0] / 2 * np.cos(angle) * bulge, across[1] / 2 * np.sin(angle) * bulge
    rad = math.radians(-turn)
    east, north = x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad)
    return shapely.Polygon(np.column_stack([at[0] + east / (111_320 * math.cos(math.radians(at[1]))), at[1] + north / 110_540]))


def _rings(rings: list[Ring]) -> BaseGeometry:
    return shapely.union_all([shapely.make_valid(shapely.Polygon(ring)) for ring in rings])


def _joined(coast: list[shapely.LineString], pieces: list[Line]) -> list[shapely.LineString]:
    """The coastline with the pieces that a file adds, whose ends move to loose ends within some 500 metres."""
    if not pieces:
        return coast
    whole = shapely.get_parts(shapely.line_merge(shapely.union_all(coast), directed=True)).tolist()
    loose = [end for line in whole if not line.is_closed for end in (line.coords[0], line.coords[-1])]
    near = lambda point: next((end for end in sorted(loose, key=lambda end: math.dist(end, point))[:1] if math.dist(end, point) < 0.005), point)
    return [*whole, *(shapely.LineString([near(piece[0]), *piece[1:-1], near(piece[-1])]) for piece in pieces)]


def placed(shape: Shape, box: Box, features: list[osm.Feature]) -> BaseGeometry:
    """Where something lies, cut to the box."""
    window = shapely.box(*box)
    if shape.at:
        return (_uneven(shape.at, shape.across_m, shape.turn) if shape.across_m else shapely.Point(shape.at)).intersection(window)
    if shape.kind in LINES:
        lines = (shapely.LineString(shape.line) if shape.line else asked(shape, features)).intersection(window)
        return shapely.line_merge(lines) if lines.geom_type == "MultiLineString" else lines
    if shape.sea:
        coast = [f.shape for f in features if f.tags.get("natural") == "coastline" and f.shape.geom_type == "LineString"]
        area = sea(_joined(coast, shape.coast), box, narrow=0, simpler=0)
    else:
        area = shapely.Polygon(shape.polygon) if shape.polygon else asked(shape, features)
    # An outline that crosses itself leaves lines and points behind, which are no area.
    return shapely.make_valid(area).union(_rings(shape.plus)).difference(_rings(shape.minus)).intersection(window).buffer(0)


def _coordinates(shape: BaseGeometry, tolerance: float) -> dict:
    """A shape as battlefields.field reads it, without points that nobody can see."""
    if shape.geom_type == "Point":
        return {"at": list(shape.coords[0])}
    parts = shapely.get_parts(shape.simplify(tolerance))
    lines = [list(map(list, part.coords)) for part in parts if part.geom_type == "LineString"]
    if lines:
        return {"lines": lines}
    # A ring within another is a hole.
    return {"polygons": [list(map(list, ring.coords)) for part in parts if part.geom_type == "Polygon" for ring in (part.exterior, *part.interiors)]}


# --- the relief


def _square(name: str) -> shapely.Polygon:
    """The square of a tile, from its name such as Copernicus_DSM_COG_10_N49_00_E016_00_DEM.tif."""
    parts = name.split("_")
    lat, lon = (int(parts[i][1:]) * (-1 if parts[i][0] in "SW" else 1) for i in (4, 6))
    return shapely.box(lon, lat, lon + 1, lat + 1)


def heights(box: Box, data: Path) -> np.ndarray:
    """Today's heights in a box, the north first, in at most WIDEST columns."""
    window = shapely.box(*box)
    files = {file.name: file for file in load_lock(SOURCES_DIR, copernicus_dem.SOURCE_ID).files if _square(file.name).intersects(window)}
    if not shapely.union_all([_square(name) for name in files]).covers(window):
        raise ValueError(f"the tiles of {copernicus_dem.SOURCE_ID} do not cover {box}: add them to TILES in its importer")
    west, south, east, north = box
    across = (east - west) * 111_320 * math.cos(math.radians((south + north) / 2))
    step = max(30.0, across / WIDEST)
    tiles = [rasterio.open(raw_path(data, file.sha256)) for file in files.values()]
    out, _ = merge(tiles, bounds=box, res=((east - west) * step / across, step / 110_540), resampling=Resampling.bilinear)
    for tile in tiles:
        tile.close()
    return out[0].astype(float)


def level(z: np.ndarray, box: Box, rings: list[Ring]) -> np.ndarray:
    """The heights with the ground inside each ring drawn on from the heights along its rim."""
    west, south, east, north = box
    grid = rasterio.transform.from_bounds(west, south, east, north, z.shape[1], z.shape[0])
    z = z.copy()
    for ring in rings:
        inside = rasterio.features.rasterize([shapely.Polygon(ring)], z.shape, transform=grid).astype(bool)
        rim = ndimage.binary_dilation(inside, iterations=2) & ~inside
        rows, columns = np.nonzero(inside)
        if rows.size and rim.any():
            where = np.argwhere(rim).astype(float)
            # Each point takes the mean of the rim, the nearer the more.
            for start in range(0, rows.size, 20_000):
                part = slice(start, start + 20_000)
                apart = np.hypot(rows[part, None] - where[:, 0], columns[part, None] - where[:, 1])
                z[rows[part], columns[part]] = np.average(np.broadcast_to(z[rim], apart.shape), axis=1, weights=apart**-2.0)
    return z


def shaded(z: np.ndarray, step: float, water: np.ndarray) -> np.ndarray:
    """Light from the north-west over the heights, as black and white with their strength. Low ground is raised so that it can be seen."""
    down, right = np.gradient(z, step)
    dry = np.hypot(down, right)[~water]
    raised = float(np.clip(0.3 / max(1e-6, np.percentile(dry, 90)), 1, 7)) if dry.size else 1.0
    east, north = right * raised, -down * raised
    light = np.array([-0.5, 0.5, math.sqrt(0.5)])
    lit = (light[2] - east * light[0] - north * light[1]) / np.sqrt(1 + east**2 + north**2) / light[2] - 1
    alpha = np.where(water, 0, np.clip(np.abs(lit) * np.where(lit < 0, 190, 130), 0, 150))
    grey = np.where(lit < 0, 0, 255)
    return np.dstack([grey, grey, grey, alpha]).round().astype(np.uint8)


def contours(z: np.ndarray, box: Box, levels: list[float]) -> dict[float, BaseGeometry]:
    """Lines of equal height. Each square between four neighbours is cut in two triangles, which a line can cross in one way only."""
    rows, columns = z.shape
    west, south, east, north = box
    x = np.tile(west + (np.arange(columns) + 0.5) * (east - west) / columns, rows)
    y = np.repeat(north - (np.arange(rows) + 0.5) * (north - south) / rows, columns)
    index = np.arange(rows * columns).reshape(rows, columns)
    a, b, c, d = index[:-1, :-1].ravel(), index[:-1, 1:].ravel(), index[1:, 1:].ravel(), index[1:, :-1].ravel()
    triangles = np.concatenate([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
    flat = z.ravel()
    out = {}
    for level in levels:
        # A little higher, so that no height lies right on it.
        cut_at = level + 1e-4
        above = flat[triangles] > cut_at
        cut = triangles[above.any(axis=1) & ~above.all(axis=1)]
        if not len(cut):
            continue
        # The same edge gives the same point from both its sides.
        edges = np.sort(np.stack([cut[:, [0, 1]], cut[:, [1, 2]], cut[:, [2, 0]]], axis=1), axis=2)
        first, second = edges[..., 0], edges[..., 1]
        crossed = (flat[first] > cut_at) != (flat[second] > cut_at)
        first, second = first[crossed], second[crossed]
        part = (cut_at - flat[first]) / (flat[second] - flat[first])
        ends = np.column_stack([x[first] + part * (x[second] - x[first]), y[first] + part * (y[second] - y[first])]).round(7)
        # Each triangle that is cut is cut through two of its three edges.
        pairs = ends.reshape(-1, 2, 2)
        out[level] = shapely.line_merge(shapely.multilinestrings(shapely.linestrings(pairs[(pairs[:, 0] != pairs[:, 1]).any(axis=1)])))
    return out


def relief(one: Ground, water: BaseGeometry, data: Path) -> tuple[dict, bytes]:
    """The contours as battlefields.field reads them, and the picture of the shading."""
    west, south, east, north = one.box
    if not one.relief:
        picture = io.BytesIO()
        Image.new("RGBA", (1, 1)).save(picture, "WEBP")
        return {"bbox": one.box, "interval": 1, "resolution_m": 1, "source": "none", "contours": []}, picture.getvalue()
    z = level(heights(one.box, data), one.box, [y.polygon for y in one.levelled])
    step = (north - south) * 110_540 / z.shape[0]
    z = ndimage.gaussian_filter(z, one.smooth_m / step, mode="nearest")
    wet = np.zeros(z.shape, bool) if water.is_empty else rasterio.features.rasterize(
        [water], z.shape, transform=rasterio.transform.from_bounds(west, south, east, north, z.shape[1], z.shape[0])).astype(bool)
    picture = io.BytesIO()
    Image.fromarray(shaded(z, step, wet), "RGBA").save(picture, "WEBP", quality=80, method=4)
    dry = z[~wet] if not wet.all() else z
    low, high = np.percentile(dry, [0.5, 99.5])
    interval = one.interval or next((i for i in INTERVALS if (high - low) / i <= MANY), INTERVALS[-1])
    levels = [float(i * interval) for i in range(math.floor(dry.min() / interval) + 1, math.ceil(dry.max() / interval))]
    # Knolls of a few metres across are treetops.
    least = 600 / 111_000
    lines = {level: line.difference(water) for level, line in contours(z, one.box, levels).items()}
    drawn = [(level, [list(map(list, part.coords)) for part in shapely.get_parts(line) if part.length > least]) for level, line in lines.items()]
    return {"bbox": one.box, "interval": interval, "resolution_m": step * 2, "source": RELIEF,
            "contours": [{"elev": int(level), "lines": parts} for level, parts in drawn if parts]}, picture.getvalue()


# --- one ground


def about(one: Ground) -> list[str]:
    """What the panel tells of the ground, a paragraph each."""
    shapes = [*one.areas, *one.features]
    names = lambda some: ", ".join(dict.fromkeys(s.name or f"the {s.kind}" for s in some))
    guessed, now = [s for s in shapes if s.estimate], [s for s in shapes if s.osm or s.sea]
    return [
        *one.notes,
        *([f"The heights are today's, smoothed ({RELIEF})."] if one.relief else []),
        *([f"Taken out of the heights, since people made them later: {', '.join(y.name for y in one.levelled)}."] if one.levelled else []),
        *([f"Estimated: {names(guessed)}."] if guessed else []),
        *([f"Drawn as today's OpenStreetMap has it: {names(now)}."] if now else []),
    ]


def make(one: Ground, start: int, data: Path) -> tuple[dict, bytes]:
    """The ground as the map reads it, and the picture of its relief. `start` is the happening's first minute."""
    features = today(one, data)
    west, south, east, north = one.box
    center = (round((west + east) / 2, 5), round((south + north) / 2, 5))
    width = (east - west) * 111.32 * math.cos(math.radians(center[1]))
    # A twelve-thousandth of the width, in degrees.
    tolerance = width / 12_000 / 111

    def told(shape: Shape) -> tuple[Shape, BaseGeometry, dict]:
        at = placed(shape, one.box, features)
        if at.is_empty:
            raise ValueError(f"{one.id}: {shape.name or shape.kind} lies outside the box")
        extra = {"name": shape.name, "settlement": shape.settlement, "width_m": shape.width_m, "from": shape.from_, "until": shape.until}
        return shape, at, {"kind": shape.kind, "named": shape.named, "smooth": shape.smooth, **{key: value for key, value in extra.items() if value}, **_coordinates(at, tolerance)}

    areas, things = [told(shape) for shape in one.areas], [told(shape) for shape in one.features]
    drawn, picture = relief(one, shapely.union_all([at for shape, at, _ in [*areas, *things] if shape.kind in WET]), data)
    year, month, day = happenings.date_of(start // happenings.DAY)
    battle = {
        "start": f"{year}-{month:02}-{day:02}" if year > 0 else f"-{1 - year}-{month:02}-{day:02}",
        "view": {"center": center, "size_km": [width, 0]},
        "terrain": {"ground": {"default": {"kind": one.cover}, "areas": [shape for *_, shape in areas]}, "features": [shape for *_, shape in things]},
    }
    return {**field(battle, drawn), "about": about(one), "sources": [source.model_dump(exclude_none=True) for source in one.sources]}, picture


def battlegrounds(record: SourceRecord, _files, data: Path, release: str) -> list[VectorSet]:
    found, faults = everything()
    if faults or not found:
        raise ValueError("content/battlefields has faults:\n" + "\n".join(faults or ["it is empty"]))
    starts = []
    for one in found:
        battle, wrong = happenings.read(happenings.CONTENT / f"{one.id}.yaml")
        if battle is None:
            raise ValueError("\n".join(wrong))
        starts.append(battle.start)
    folder = data / "web" / release / SOURCE_ID
    folder.mkdir(parents=True, exist_ok=True)
    index = {}
    with ProcessPoolExecutor(min(8, len(found))) as pool:
        for one, (out, picture) in zip(found, pool.map(make, found, starts, [data] * len(found))):
            text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
            (folder / f"{one.id}.json").write_text(text)
            (folder / f"{one.id}.webp").write_bytes(picture)
            index[one.id] = {"center": out["center"], "box": out["box"]}
            print(f"{one.id}: {len(text) / 1e3:.0f} kB and {len(picture) / 1e3:.0f} kB, contours every {out['interval']} m")
    (folder / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    for old in folder.iterdir():
        if old.stem not in {"index", *index}:
            old.unlink()
    years = [happenings.date_of(start // happenings.DAY)[0] for start in starts]
    product = VectorSet(
        id=SOURCE_ID, layer="happenings", title="Battlegrounds", source_id=record.id, evidence_class="derived_estimate", method=METHOD,
        uncertainty=Uncertainty(state="qualitative", text=UNCERTAINTY), attribution=ATTRIBUTION, citation=str(record.citation),
        publishable=not publication_blockers(record), first_year=min(years), last_year=max(years), legend=(), index=f"{SOURCE_ID}/index.json",
    )
    write_vectors(data / "web" / release, product)
    build_catalogue(data / "web" / release)
    return [product]


STEPS = {"battlegrounds": battlegrounds}


def main(arguments: list[str]) -> int:
    match arguments:
        case ["check", *ids]:
            found, faults = everything()
            faults = [fault for fault in faults if not ids or fault.startswith(tuple(ids))]
            print("\n".join([*faults, f"{len(found)} grounds, {len(faults)} faults"]))
            return 1 if faults else 0
        case ["near", id, *words]:
            one, faults = read(CONTENT / f"{id}.yaml")
            if one is None:
                print("\n".join(faults))
                return 1
            for f in sorted(today(one, data_dir()), key=lambda f: f.tags.get("name", "")):
                tags = " ".join(f"{key}={value}" for key, value in f.tags.items() if key in {*osm.KEYS, "name", "name:en", "water", "start_date"})
                if f.id in words or (f.tags.get("name") and all(word.lower() in tags.lower() for word in words)):
                    print(f.id, f.shape.geom_type, tags, *(f"{v:.4f}" for v in f.shape.bounds))
            return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
