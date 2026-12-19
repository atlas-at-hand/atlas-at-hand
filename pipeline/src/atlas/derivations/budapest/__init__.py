"""The city of Budapest, from the Bronze Age villages by the Danube to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the towns before 1725, the edge of the city through time, the walls, the Danube before
its quays and the villages are written by hand in content/budapest. Today's houses come from OpenStreetMap with their
years from the map, from rules or from satellites (modern.py), and the houses before them stand along today's streets
(fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import bridges, fabric, modern, trees, waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_hungary
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_hungary.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The Danube at the Buda hills", "until": 89}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines, and some their floors and years, from OpenStreetMap. Where it gives no year, a building "
    "takes one by rule from its part of the city, from the growth of the built-up ground that satellites saw since 1975, or from its floors and use. "
    "Before 1725 the villages, Aquincum and the medieval towns are laid out by rule, with an estimated share of their lots built on in each century. "
    "From 1725 houses stand along today's streets from the year the town reached a place, which is drawn by hand for seven dates, with gaps for yards, and "
    "end when today's buildings take their ground. Before the quays of the 1850s to 1880s the Danube is drawn wider along both banks, Margaret Island "
    "as three islands until the 1870s and the Lágymányos lake until 1900, from general knowledge of published maps."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of the towns "
    "before 1725 and the area of the flood of 1838. Most of today's buildings have no year in the map, so theirs come from rules and satellites and can be "
    "wrong by decades. Streets and lanes that are gone are missing or made up, and so are the yards and gardens behind the houses. The walls of Pest and of "
    "the Water Town, the gates, the Ottoman mosque and the Roman headquarters are placed from general knowledge to within tens of metres, and the river's "
    "old banks are estimated. The ground is today's, estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def budapest(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.BUDAPEST):
        return [_budapest(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: shapely.Geometry) -> ground.Ground:
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    return moscow_waters.level(surface, terrain.bare(surface, water), water)


def rings(geography: dict, features: list[Feature], water: BaseGeometry) -> dict[str, BaseGeometry]:
    """The areas that today's boulevards of each name enclose with the Danube."""
    lines: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(place.plane(f.shape))
    out = {}
    for name, entry in geography["rings"].items():
        if missing := [n for n in entry["names"] if n not in lines]:
            raise ValueError(f"OpenStreetMap has no street {', '.join(missing)}")
        inside = shapely.Point(place.spot(entry["at"]))
        streets = shapely.union_all([*(s for n in entry["names"] for s in lines[n] if s.distance(inside) < 6000), *(place.line(points) for points in entry.get("close", []))])
        for width in (20, 35, 60):
            closed = shapely.union_all([streets.buffer(width), water.buffer(width)])
            holes = [shapely.Polygon(ring) for p in place.polygons(closed) for ring in p.interiors]
            found = [h for h in holes if h.contains(inside)]
            if found:
                out[name] = found[0].buffer(width)
                break
        else:
            raise ValueError(f"the streets of {name} enclose nothing")
    return out


def _walls(geography: dict, areas: dict[str, BaseGeometry]) -> None:
    """Walls around an area of the map take its edge."""
    for entry in geography["walls"]:
        if "outline" in entry:
            entry["lines"] = [shapely.LineString(max(place.polygons(areas[name]), key=lambda p: p.area).buffer(-entry["width"] / 2, join_style="mitre").exterior.coords).simplify(2)
                              for name in entry["outline"]]


def _areas(geography: dict, features: list[Feature]) -> dict[str, BaseGeometry]:
    wanted = {e["osm"] for e in geography["early"] if "osm" in e} | {name for w in geography["walls"] for name in w.get("outline", [])}
    found = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - found.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    return found


def _growth(geography: dict, zones: dict[str, BaseGeometry]) -> list[dict]:
    """The growth with the areas of the rings it names, as points of latitude and longitude."""
    out = []
    for entry in geography["growth"]:
        areas = list(entry.get("areas", []))
        for name in entry.get("rings", []):
            for part in place.polygons(zones[name]):
                lon, lat = place.to_globe(*np.array(part.exterior.coords).T)
                areas.append(np.column_stack([lat, lon]).tolist())
        out.append({"year": entry["year"], "areas": areas})
    return out


def _budapest(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_hungary.SOURCE_ID, osm_hungary.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    areas = _areas(geography, features)
    _walls(geography, areas)
    lakes, green, fields = city.land(features)
    river, water = moscow_waters.today(features, lakes)
    ages = waters.waters(geography, water, moscow_waters.dug(geography, features))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    zones = rings(geography, features, river)
    zones["castle"] = place.area(geography["castle"])
    growth = _growth(geography, zones)
    prepared = {name: prep(shape) for name, shape in zones.items()}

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

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, zones["hungaria"])
    standing = landmarks.cleared(modern.buildings(rows, data_dir, prepared, Growth(growth, np.random.default_rng(1873), before=30)), [*taken, *squares, *strips])

    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000])
    old_houses, yards = fabric.lined(features, geography, growth, closed, open_, dry, prepared)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in growth for a in g["areas"]])
    early = fabric.early(geography, areas, water.buffer(4), dry)
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, prepared["belvaros"], cKDTree(middles), starts, rail_from=1846, old_from=1880, motorways_from=1970, water=water.buffer(-3), tolerance=2.0)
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
    product = city.publish(root, records, parts, title="Budapest", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": budapest}
