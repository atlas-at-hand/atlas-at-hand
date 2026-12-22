"""Cahokia and St. Louis, from villages by a creek around 600 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the quarters of the Native city, the edge of the towns through time, the vanished
streets, the old river, creeks and ponds, the floods, fires and walls are written by hand in content/cahokia. Today's
houses come from Overture Maps with years from rules or satellites (modern.py), and the houses before them by rule or
along today's streets (fabric.py). The ground is the USGS's bare earth, without the mounds and landfills that the map
draws as landmarks (relief.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.merge import merge
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cahokia import fabric, modern, relief, roads, trees, waters
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import Building, write
from atlas.derivations.city.lots import Growth
from atlas.derivations.edinburgh import trees_on_land
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.new_orleans.waters import flooded, flood
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, osm_missouri_illinois, usgs_3dep_cahokia
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_missouri_illinois.SOURCE_ID, modern.SOURCE_ID, usgs_3dep_cahokia.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Villages by Cahokia Creek", "until": 1050}, {"name": "Cahokia", "until": 1350}, {"name": "Cahokia, empty", "until": 1764}]
# Metres beyond the drawn outlines of the towns that a street block they reached may reach.
SPILL = 120
# The Native city's ground is the older one in the cover, and what was built from here on the later one.
LATER, OLD_YEARS = 1600, (590, 5)
# No street was paved before the first of these years, and earth roads run along today's main roads from the second.
PAVED, ROADS_FROM = 1870, 1815
STREETS = 1764
# The whole site of Cahokia Mounds as one nature reserve. The map has its woods and lawns of their own too.
RESERVE = "r9637087"

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids. The mounds stand where the ground model or the map still shows them; "
    "those that are gone, and the wooden buildings on them, are plain reconstructions. The houses of the villages and of the three precincts of "
    "Cahokia are laid out by rule, with the share of lots built on in each age drawn by hand so that their number fits the estimates of the city's "
    "people. Today's buildings have their outlines, and some their floors and years, from Overture Maps and OpenStreetMap. Where these give no year, a "
    "building takes one by rule from its part of the city, from the year the towns reached its ground, or from the growth of the built-up ground that "
    "satellites saw since 1975. From 1764 houses stand along today's streets from the year the towns reached a place, and in cleared quarters along "
    "streets laid out by rule. They end when today's buildings take their ground, when the quarter was cleared, or some time after 1950. The old river, "
    "creeks, ponds and floods are drawn by hand or from the height of the ground."
)
UNCERTAINTY = (
    "The people of Cahokia left no writing. Where its mounds stood is known, but the years of most, their first shapes, what stood on them, the edges of the "
    "quarters, every house, the fields, the woods and the western line of the palisade are estimates. The courses of the Mississippi and Cahokia Creek and the "
    "size of the lakes before the 19th century are estimates too, and so is the water of the floods. A house that is gone is evidence of a built-up "
    "place, not of that house. Most of today's buildings have no year in the sources, so theirs come from rules and satellites and can be wrong by "
    "decades. The ground is today's, with its levees, railway banks and road banks in every age."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); Overture Maps Foundation, with buildings by Microsoft (ODbL) and Esri Community Maps contributors (CC BY 4.0); "
    "ground: USGS 3D Elevation Program, 1/3 arc-second DEM (public domain); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def cahokia(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CAHOKIA):
        return [_cahokia(record, data_dir, data_dir / "web" / release)]


def _features(data_dir: Path) -> list[Feature]:
    """OpenStreetMap around the city from both states' extracts. What lies on their border is in both, and the larger piece counts."""
    found: dict[str, Feature] = {}
    for name in osm_missouri_illinois.FILES:
        for f in city.osm(data_dir, osm_missouri_illinois.SOURCE_ID, name):
            if f.id not in found or f.shape.area > found[f.id].shape.area:
                found[f.id] = f
    return list(found.values())


def _heights(data_dir: Path) -> ground.Ground:
    """The USGS's bare ground, from the tiles around the city."""
    lon, lat = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
    window = shapely.box(lon[0], lat[0], lon[1], lat[1]).buffer(city.MARGIN)
    tiles = [rasterio.open(raw_path(data_dir, file.sha256)) for file in city.lock(usgs_3dep_cahokia.SOURCE_ID).files]
    data, transform = merge(tiles, bounds=window.bounds, nodata=np.nan, dtype="float32")
    for tile in tiles:
        tile.close()
    grid = data[0].astype(float)
    grid[(grid < -100) | (grid > 2000)] = np.nan
    return ground.heights([ground.Raster(grid, transform, usgs_3dep_cahokia.CRS, usgs_3dep_cahokia.STEP)])


def _hidden(entries: list[dict], features: list[Feature]) -> list:
    """The ground of the mounds and landfills that are drawn as landmarks, with the earth that has washed off them."""
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in {e.get("osm") for e in entries}}
    out = []
    for e in entries:
        shape = e["shape"]
        if shape["kind"] == "earthwork":
            x, y = outlines[e["osm"]].centroid.coords[0] if "osm" in e else place.spot(e["at"])
            out.append(place.rectangle(x, y, shape["width"], shape["depth"], e["turn"]).buffer(60 if shape["width"] > 400 else 14))
    return out


def _years(roads_: list[dict]) -> list[dict]:
    """The roads with their earth years, so that no village lies without a way to it."""
    out = []
    for r in roads_:
        if r["surface"] == "rail":
            out.append(r)
            continue
        if r["from"] < PAVED:
            out.append({**r, "to": PAVED, "width": min(r["width"], 8), "surface": "earth"})
        elif r["width"] >= 9:
            out.append({**r, "from": ROADS_FROM, "to": r["from"], "width": 4, "surface": "earth"})
        out.append({**r, "from": max(r["from"], PAVED)})
    return out


def _estates(entries: list[dict], rng: np.random.Generator) -> list[Building]:
    """Blocks of flats that are gone, in rows between four corners."""
    out = []
    for e in entries:
        nw, ne, se, sw = (np.array(place.spot(p)) for p in e["corners"])
        (wide, deep, high), turn = e["size"], e["turn"]
        for row in range(e["rows"]):
            for column in range(e["columns"]):
                u, v = (column + 0.5) / e["columns"], (row + 0.5) / e["rows"]
                x, y = (nw * (1 - u) + ne * u) * (1 - v) + (sw * (1 - u) + se * u) * v
                shape = shapely.geometry.polygon.orient(place.rectangle(x, y, wide, deep, turn))
                out.append(Building(shape, e["style"], high, place.year(e["from"]) + int(rng.integers(0, 2)), place.year(e["to"]) + int(rng.integers(-2, 2)), seed=int(rng.integers(1, 32000))))
    return out


def _cahokia(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = _features(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land([f for f in features if f.id != RESERVE])
    rivers, water = moscow_waters.today(features, lakes)
    shapely.prepare(water)
    green = [(piece, dense) for shape, dense in green for piece in place.polygons(shape.difference(water) if water.intersects(shape) else shape) if piece.area > 300]

    natural = relief.without(_heights(data_dir), _hidden(entries, features))
    *_, floors = landmarks.landmarks(entries, features, natural)
    heights = ground.levelled(natural, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    known = {f.id: place.plane(f.shape) for f in features if f.id in geography["natural"]}
    old_water = shapely.union_all([known[name].buffer(3) for name in geography["natural"]])
    dug = [*moscow_waters.dug(geography, features)]
    pits = water.difference(shapely.union_all([old_water, *(shape for _, shape in dug)]))
    ages = waters.waters(geography, water, [*dug, (geography["pits_from"], pits.buffer(1))], heights)
    earlier = shores.write(folder, flooded(ages, flood(geography, heights, water)))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    prepared = {name: prep(shape) for name, shape in zones.items()}
    growth = Growth(geography["growth"], np.random.default_rng(1764), before=2)
    last = place.year(geography["growth"][-1]["year"])
    town = shapely.union_all([place.area(points) for entry in geography["growth"] for points in entry["areas"]])

    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    kept = [*squares, *((place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["open"])]
    lines = landmarks.lines(geography, features, heights, rivers)
    kept += [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    drawn_streets = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    found = fabric.street_blocks(features, town.buffer(SPILL), shapely.union_all([water.buffer(4), drawn_streets]))
    standing = landmarks.cleared(modern.buildings(rows, data_dir, prepared, growth, last, found), [*taken, *kept])
    freeways, cleared = roads.interstates(features)

    parks = shapely.union_all([s for s, _ in green if s.area > 15_000])
    lost, lost_streets = fabric.lost_blocks(geography["lost"])
    lined, yards = fabric.lined(found, lost, geography, growth, parks, dry, prepared, cKDTree([b.shape.centroid.coords[0] for b in standing]))
    lined += _estates(geography["estates"], np.random.default_rng(1954))
    lined = landmarks.replaced(landmarks.cleared(lined, [*taken, *kept, *cleared]), standing)
    early = fabric.early(geography, water.buffer(4), dry)
    around = fabric.villages(geography["villages"], shapely.union_all([water.buffer(4), drawn_streets]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *kept, *cleared]), [*lined, *standing])
    houses = [*standing, *lined, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS, gaps=9, neighbours=40)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    slow = [f for f in features if f.tags.get("highway") not in ("motorway", "motorway_link")]
    first_town = prep(place.area(geography["growth"][1]["areas"][0]))
    ways = today.ways(slow, first_town, cKDTree(middles), starts, rail_from=1868, old_from=STREETS, motorways_from=1962, water=water.buffer(-3),
                      tolerance=3.0, earliest=1830)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 12) for r in ways if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 11_000]
    planted, stands = trees.plant(green, avenues, geography, water, rivers, houses + city.taken_land(taken), yards, heights)
    planted = trees_on_land(planted, dry)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    gone = [{**s, "width": 9.0, "surface": surface, "from": a, "to": b} for s in lost_streets
            for a, b, surface in ((s["from"], PAVED, "earth"), (PAVED, s["to"], "stone")) if a < b]
    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], rivers), *gone, *_years(ways), *freeways],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Cahokia and St. Louis", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    native = sum(b.start < 1110 < b.end for b in before)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(lined):,} along the streets, {len(before):,} by rule, {native:,} of them in 1110), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": cahokia}
