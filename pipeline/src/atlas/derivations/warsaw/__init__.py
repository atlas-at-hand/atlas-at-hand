"""The city of Warsaw, from the fort at Bródno to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the towns and suburbs before the 18th century, the growth of the city, what the wars
destroyed, the walls, the Vistula before its embankments and the villages are written by hand in content/warsaw.
Today's houses come from OpenStreetMap with their years from rules or from satellites (modern.py), the houses before
them stand along today's streets (fabric.py), and the wars end them and leave their ruins (war.py). The ground is
GUGiK's terrain model, with Copernicus in the corner it does not cover.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import bridges
from atlas.derivations.budapest import waters as budapest_waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.warsaw import fabric, modern, trees, war
from atlas.fetch import raw_path
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, gugik_nmt_warsaw, osm_mazowieckie
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mazowieckie.SOURCE_ID, gugik_nmt_warsaw.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Vistula valley", "until": 1300}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines and floors from OpenStreetMap. As it gives almost no years in Warsaw, a building takes "
    "one by rule from its part of the city, from the growth of the built-up ground that satellites saw since 1975, or from its floors and use. Before the "
    "18th century the forts, towns and suburbs are laid out by rule, with an estimated share of their lots built on in each year. Later houses stand along "
    "today's streets from the year the city reached a place, which is drawn by hand for six dates, and end when today's buildings take their ground or a "
    "war ends them. The great fire of 1607, the Swedish wars, the storming of Praga in 1794, the siege of 1939, the razing of the ghetto in 1943 and the "
    "destruction of 1944 each end an estimated share of the houses in drawn areas, and those of the Second World War leave ruins until the rubble was "
    "cleared. The houses of the Old Town, the New Town and the Royal Route stand before the war and again after their rebuilding, on today's outlines. "
    "The Vistula is drawn wider before its embankments, from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates. OpenStreetMap gives almost no years "
    "in Warsaw, so those of today's buildings come from rules and satellites and can be wrong by decades, and which ones survived the war is a guess by "
    "district. The areas and shares of destruction follow what historians describe for each district, not a survey of each house. The ghetto's edges, "
    "the walls, the ramparts of 1770, the Vistula's old banks and the side arm by Saska Kępa are drawn to within tens of metres or worse. Streets and lanes "
    "that are gone are missing or made up, and the pre-war street grid of Muranów and around the Palace of Culture is not drawn: houses stand along "
    "today's streets instead. The ground is today's, with the rubble on which parts of the city were rebuilt."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); NMT: Główny Urząd Geodezji i Kartografii, opracowano na podstawie materiałów państwowego zasobu geodezyjnego "
    "i kartograficznego (CC BY 4.0); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
    "provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def warsaw(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.WARSAW):
        return [_warsaw(record, data_dir, data_dir / "web" / release)]


def _measured(data_dir: Path) -> ground.Ground:
    files = [rasterio.open(raw_path(data_dir, f.sha256)) for f in city.lock(gugik_nmt_warsaw.SOURCE_ID).files]
    # Most sheets are in PL-1992 and are merged into one grid; the few in a zone of PL-2000 stay apart.
    rasters = []
    for crs in sorted({f.crs.to_string() for f in files}, key=lambda c: c != gugik_nmt_warsaw.CRS):
        data, transform = merge([f for f in files if f.crs.to_string() == crs], nodata=np.nan)
        rasters.append(ground.Raster(data[0].astype(float), transform, crs, gugik_nmt_warsaw.STEP))
    for f in files:
        f.close()
    return ground.heights(rasters, gaps=True)


def _heights(data_dir: Path, water: BaseGeometry) -> ground.Ground:
    """GUGiK's bare ground, and beyond its sheets the bare ground estimated from Copernicus, moved to meet it, with the
    water at its own level."""
    measured = _measured(data_dir)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    estimated = terrain.bare(surface, water)
    grids = []
    for have, fill in ((measured.all, estimated.all), (measured.inner, estimated.inner)):
        missing = np.isnan(have)
        if not missing.any():
            grids.append(have)
            continue
        near = ndimage.binary_dilation(missing, iterations=8) & ~missing
        shift = float(np.median(have[near] - fill[near])) if near.any() else 0.0
        part = np.clip(ndimage.distance_transform_edt(~missing) / 10, 0, 1)
        grids.append(np.where(missing, fill + shift, have * part + (fill + shift) * (1 - part)))
    joined = ground.Ground(*grids)
    return moscow_waters.level(joined, joined, water)


def resolve(geography: dict, features: list[Feature]) -> None:
    """Squares and gardens that take their area from OpenStreetMap get it as points of latitude and longitude."""
    wanted = {e["osm"] for key in ("squares", "gardens") for e in geography[key] if "osm" in e}
    found = {f.id: f.shape for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - found.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    for key in ("squares", "gardens"):
        for entry in geography[key]:
            if "osm" in entry:
                shape = max(shapely.get_parts(found[entry["osm"]]), key=lambda p: p.area)
                entry["area"] = [[lat, lon] for lon, lat in list(shape.exterior.simplify(0.00002).coords)[:-1]]


def _warsaw(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mazowieckie.SOURCE_ID, osm_mazowieckie.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    resolve(geography, features)
    lakes, green, fields = city.land(features)
    river, water = moscow_waters.today(features, lakes)
    # Reading every area of OpenStreetMap for the waters dug later takes seconds, and none are listed yet.
    later = moscow_waters.dug(geography, features) if geography["dug"] else []
    ages = budapest_waters.waters(geography, water, later)
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    zones["rebuilt"] = shapely.union_all([place.area(e["area"]) for e in geography["rebuilt"]])
    zones["ramparts"] = shapely.Polygon(place.line(next(w for w in geography["walls"] if w["name"] == "Lubomirski Ramparts")["points"]).coords).buffer(0)
    prepared = {name: prep(shape) for name, shape in zones.items()}
    growth = Growth(geography["growth"], np.random.default_rng(1770), before=30)
    destruction = war.War(geography["destroyed"])

    heights = _heights(data_dir, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += bridges.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, shapely.union_all([zones["north"], zones["south"]]))
    made, ended = modern.buildings(rows, data_dir, prepared, modern.rebuilt_parts(geography), growth, destruction)
    standing = landmarks.cleared(made, [*taken, *squares, *strips])

    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    old_houses, yards, burned = fabric.lined(features, geography, closed, open_, dry, zones, destruction)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.early(geography, water.buffer(4), dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    kept = {id(b) for b in [*standing, *old_houses]}
    ruins = war.ruins([(b, e) for b, e in [*ended, *burned] if id(b) in kept], [*standing, *old_houses])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)
    houses += ruins

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, zones["rebuilt"], cKDTree(middles), starts, rail_from=1845, old_from=1880, motorways_from=1975, water=water.buffer(-3), tolerance=2.0)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Warsaw", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, {len(ruins):,} ruins), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": warsaw}
