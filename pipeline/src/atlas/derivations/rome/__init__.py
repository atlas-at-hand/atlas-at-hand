"""The city of Rome, from hilltop villages to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls and the city's outlines are written by hand in content/rome. Houses of today
are OpenStreetMap's (modern.py), and the ancient ones are laid out by rule (fabric.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import rasterio
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, today
from atlas.derivations.city.buildings import write
from atlas.derivations.rome import fabric, modern, trees
from atlas.fetch import raw_path
from atlas.importers import istat_2011, osm_rome, tinitaly
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_rome.SOURCE_ID, istat_2011.SOURCE_ID, tinitaly.SOURCE_ID)
ROME = 58091

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the ground plan is known, the "
    "rest is a plain reconstruction. Today's buildings are OpenStreetMap's outlines. Most have no known year, so they share out "
    "over the periods that the census of 2011 counted in their neighbourhood. In the old centre, houses take their years from "
    "outlines of the city drawn by hand, and those before about 1450 stand on today's lots. The houses of the ancient city are "
    "laid out by rule inside such outlines, between the known streets. The ground is today's."
)
UNCERTAINTY = (
    "No single ordinary house before 1870 is evidence of a house in that place. Rubble has raised the valleys by 5 to 15 metres since "
    "antiquity, and hills such as the Velia were cut away, which the ground does not show. The river's banks are today's."
)
ATTRIBUTION = "© OpenStreetMap contributors (ODbL); heights TINITALY 1.1 (INGV, CC BY 4.0); Istat census 2011 (CC BY 4.0)"


def rome(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ROME):
        return [_rome(record, data_dir, data_dir / "web" / release)]


def rasters(data_dir: Path, tiles: tuple[str, ...] = tinitaly.ROME) -> Iterator[ground.Raster]:
    """The tiles of TINITALY around a city, Rome unless others are named."""
    for file in city.lock(tinitaly.SOURCE_ID).files:
        if file.name.removesuffix("_s10.zip") not in tiles:
            continue
        with rasterio.open(tinitaly.tile(raw_path(data_dir, file.sha256), file.name)) as source:
            data = source.read(1).astype(float)
            yield ground.Raster(np.where(data == source.nodata, np.nan, data), source.transform, tinitaly.CRS, 10)


def _rome(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_rome.SOURCE_ID, osm_rome.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    heights = ground.heights(rasters(data_dir))
    water, green, fields = city.land(features)
    river = shapely.union_all([s for s in water if s.area > 2500])
    ground.write_land(folder / "land.webp", water, [s for s, _ in green], fields)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # Around the ancient landmarks in the city lay streets and squares of their own.
    widest = lots.outlines(geography["growth"])[-1][1]
    around = [(shape.buffer(8), start, min(end, 600)) for shape, start, end in taken if start < 400 and widest.contains(shape.centroid)]
    taken += squares
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    census = city.lock(istat_2011.SOURCE_ID)
    sections = istat_2011.read(*(raw_path(data_dir, census.get(n).sha256) for n in (istat_2011.COUNTS, istat_2011.BOUNDS)), ROME)
    standing = landmarks.cleared(modern.buildings(features, sections, geography, {e["osm"] for e in entries if "osm" in e}), taken)
    standing += landmarks.cleared(lots.lost_quarters(geography, river), taken)
    ancient = landmarks.cleared(fabric.ancient(geography, heights, river), taken)
    country = landmarks.cleared(fabric.farms(heights, river, widest), taken)
    ancient = landmarks.replaced([*ancient, *country], standing)
    houses = [*standing, *ancient]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *around])

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    old_town = shapely.prepared.prep(lots.outlines(geography["later"])[-1][1])
    roads = today.ways(features, old_town, cKDTree(middles), np.array([b.start for b in standing]), rail_from=1890, old_from=1888, motorways_from=1962)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, geography, river, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)


    parts = {
        "tiles": tiles, "landmarks": marks, "lines": landmarks.lines(geography, features, heights, river), "ways": [*city.streets(geography["streets"]), *roads],
        "lake": city.oval(geography["lake"]), "park": city.oval(geography["lake"]["park"]),
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Rome", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": rome}
