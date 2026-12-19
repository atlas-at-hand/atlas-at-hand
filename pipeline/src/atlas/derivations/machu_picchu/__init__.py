"""Machu Picchu, from the forested ridge before the Inca to the ruins and Aguas Calientes today, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the Inca sites, the clearings, the farmers' huts, the water channel and the towns are
written by hand in content/machu_picchu. The houses of the Inca sites are in fabric.py, today's in modern.py, and the
forest in trees.py. The terraces' walls and the walls of the citadel are OpenStreetMap's lines, here.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, terrain
from atlas.derivations.city.buildings import write
from atlas.derivations.machu_picchu import fabric, modern, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_peru
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_peru.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year are the Inca's and the farmers'. What was built later still stands.
LATER = 1920
# The codes of the older cover start in 990 and have steps of 5 years, to reach 2260.
OLD_YEARS = (990, 5)
# The walls of the terraces: how high they stand over the ground at their foot, and how deep they reach into it.
TERRACE, FOOT = 2.4, 1.2
# Ways of earth, gravel or asphalt, and from which year, where their name or kind says nothing else.
ROADS = {"trunk": 7, "primary": 7, "secondary": 6, "tertiary": 6, "unclassified": 5, "residential": 5, "service": 5, "track": 3.5}
PATHS = {"path", "footway", "steps", "pedestrian"}

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids of granite. The houses of the citadel and "
    "of the other Inca sites are OpenStreetMap's outlines, with roofs of thatch while the sites were lived in and as walls without "
    "roofs since; a few that it lacks are drawn by hand. The terraces' and the citadel's walls are OpenStreetMap's lines. The "
    "ground is Copernicus's model of the surface at 30 metres, stored in steps of 6 centimetres so that the river 1,300 metres "
    "up and the peaks above 5,000 metres both fit. The forest covers the slopes up to the tree line, except where the Inca, the "
    "farmers and the archaeologists cleared it, each in their years. Today's buildings are OpenStreetMap's, and take their year "
    "from the growth of the built-up ground since 1975 and their height from the mean of their hectare, as satellites measured them."
)
UNCERTAINTY = (
    "No single house is evidence of a house in that place in a given year. Which houses OpenStreetMap draws, and where, is not a "
    "survey; the places of the buildings it lacks, and of several named ones, are estimated from published plans and can be wrong "
    "by tens of metres. When the roofs fell in, when the forest came back over each site and when each site was cleared again are "
    "estimates. The terraces are walls on the ground of 30 metres, which cannot show the steps between them. The ground is a model "
    "of the surface with the forest in it, so under the trees it can lie 20 metres too high, and narrow ridges and cliffs are "
    "rounded off. The years and heights of most of today's buildings are estimates."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and "
    "Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def machu_picchu(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MACHU_PICCHU):
        return [_machu_picchu(record, data_dir, data_dir / "web" / release)]


def _machu_picchu(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_peru.SOURCE_ID, osm_peru.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    water = shapely.union_all(inland)
    heights = peaked(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), geography["peaks"])
    level = [(place.area(f["area"]), f["height"]) for f in geography["floors"]]
    heights = ground.levelled(heights, [(shape, float(heights.at(*shape.centroid.coords[0])[0]) + z) for shape, z in level])
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    sites = fabric.sites(features, geography)
    inca_land = shapely.union_all([shape for _, shape, _ in sites])
    lines = [*walls(features, heights, sites), *channels(geography, heights)]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 0.5), w["from"], w["to"]) for w in lines]
    named = {e["osm"] for e in entries if "osm" in e}
    old = landmarks.cleared([*fabric.inca(features, geography, named), *fabric.farms(geography)], [*taken, *strips])
    standing = landmarks.cleared(modern.buildings(features, data_dir, geography, prep(inca_land), named), taken)
    houses = [*old, *standing]
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    areas = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    terraced = [shapely.make_valid(areas[t["osm"]]) if "osm" in t else place.area(t["area"]) for t in geography["terraces"]]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS, fields=terraced)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], [f.intersection(window) for f in [*fields, *terraced]])

    roads = [*city.streets(geography["streets"], water), *ways(features, geography, water, inca_land)]
    # Today's towns and fields, and the land along the roads and the railway, are open from their years.
    towns = [{"shape": place.area(t["area"]), "from": t["from"], "to": "now"} for t in geography["towns"]]
    beside = [{"shape": shapely.LineString(w["points"]).buffer(w["width"] / 2 + 4), "from": w["from"], "to": "now"} for w in roads if w["width"] >= 3]
    clearings = [*geography["clearings"], *towns, *beside, *({"shape": shape.buffer(20), "from": year, "to": "now"} for shape, year in _open(geography, fields))]
    planted = trees.plant(heights, {**geography, "clearings": clearings}, water, houses + city.taken_land(taken), [g for g in green if g[1] < 400])
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": [{"name": "Picchu", "until": 1911}], "old_years": OLD_YEARS,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": roads,
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Machu Picchu", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(lines)} walls, {len(tiles)} tiles")
    return product


def peaked(heights: ground.Ground, peaks: list[dict]) -> ground.Ground:
    """The ground with each of `peaks` raised to its surveyed height, as a cone with sides of `slope`, rise over run, where
    that lies above the model. The model of 30 metres cuts the top off a peak as narrow as Huayna Picchu."""
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        out = grid.copy()
        for peak in peaks:
            px, py = place.spot(peak["at"])
            out = np.maximum(out, peak["height"] - peak["slope"] * np.hypot(x - px, y - py))
        grids.append(out)
    return ground.Ground(*grids)


def _open(geography: dict, fields: list) -> list[tuple[BaseGeometry, int]]:
    """Today's fields, open from the year of the town they lie in, or else from 1950."""
    towns = [(place.area(t["area"]), place.year(t["from"])) for t in geography["towns"]]
    return [(f, next((year for town, year in towns if town.intersects(f)), 1950)) for f in fields]


def walls(features: list[Feature], heights: ground.Ground, sites: list[tuple[str, BaseGeometry, int]]) -> list[dict]:
    """The Inca's walls: the terraces' retaining walls and the free-standing walls inside the sites, from the year each site was built."""
    out = []
    tree = shapely.STRtree([shape.buffer(150) for _, shape, _ in sites])
    for f in features:
        kind = f.tags.get("barrier")
        if f.shape.geom_type != "LineString" or kind not in ("retaining_wall", "wall"):
            continue
        line = place.plane(f.shape)
        hits = tree.query(line.centroid, predicate="within")
        if not len(hits):
            continue
        name, _, start = sites[int(hits[0])]
        points = np.array(line.simplify(0.5).segmentize(8).coords)
        base = heights.at(points[:, 0], points[:, 1])
        tall = TERRACE if kind == "retaining_wall" else 2.6
        out.append({"kind": "wall", "name": f"{'Terrace' if kind == 'retaining_wall' else 'Wall'} of {name}", "from": start, "to": place.NOW,
                    "width": 1.0, "height": tall, "surface": "quartzite",
                    "points": np.round(np.column_stack([points, base - FOOT, base + tall]), 1).tolist()})
    return out


def channels(geography: dict, heights: ground.Ground) -> list[dict]:
    """The Inca's water channels of stone, low walls with a groove on top, from their spring to the fountains."""
    out = []
    for entry in geography["channels"]:
        points = np.array(place.line(entry["points"]).segmentize(10).coords)
        base = heights.at(points[:, 0], points[:, 1])
        out.append({"kind": "wall", "name": entry["name"], "from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": 0.6, "height": 0.5,
                    "surface": "quartzite", "points": np.round(np.column_stack([points, base - 0.3, base + 0.5]), 1).tolist()})
    return out


def ways(features: list[Feature], geography: dict, water: BaseGeometry, inca: BaseGeometry) -> list[dict]:
    """Roads, paths and the railway of OpenStreetMap. Paths near the Inca sites and along the Inca's roads between them
    (`trails`) are the Inca's roads of stone. The other paths, the roads and the railway take their years from `ways` in
    geography.yaml: a road by its name if it is listed, or else the year of all roads."""
    years = geography["ways"]
    near = prep(shapely.union_all([inca.buffer(years["inca_within"]), *(place.line(c).buffer(years["trail_within"]) for c in years["trails"])]))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    groups: dict[tuple, list] = {}
    for f in features:
        kind, rail = f.tags.get("highway"), f.tags.get("railway") in ("narrow_gauge", "rail")
        if f.shape.geom_type != "LineString" or f.tags.get("tunnel") or not (rail or kind in ROADS or kind in PATHS):
            continue
        line = place.plane(f.shape).intersection(window)
        if line.intersects(water):
            line = line.difference(water)
        for piece in shapely.get_parts(line):
            if piece.geom_type != "LineString" or piece.length < 8:
                continue
            middle = piece.interpolate(0.5, normalized=True)
            if rail:
                key = (years["railway"], 3.5, "rail")
            elif kind in PATHS:
                key = (1450, 1.6, "stone") if near.contains(middle) else (years["paths"], 1.2, "earth")
            else:
                start = years["named"].get(f.tags.get("name"), years["roads"])
                surface = "asphalt" if f.tags.get("surface") in ("asphalt", "paved", "concrete") else "earth"
                key = (start, ROADS[kind], surface)
            groups.setdefault(key, []).append(piece)
    out = []
    for (start, width, surface), pieces in sorted(groups.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            out.append({"from": start, "to": place.NOW, "width": width, "surface": surface, "points": np.round(np.array(piece.simplify(1.0).coords), 1).tolist()})
    return out


STEPS = {"city": machu_picchu}
