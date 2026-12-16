"""The city of Paris, from the first Gaulish houses to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the quarters before 1200 and the villages are written by hand in content/paris. Old maps that
historians have drawn again give the blocks, the plots and the walls from 1300 on (survey.py, fabric.py), and the
city's planners give today's houses their years (modern.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
import shapely.prepared
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import (
    ground,
    landmarks,
    lots,
    place,
    quarters,
    shores,
    today,
)
from atlas.derivations.city.buildings import write
from atlas.derivations.paris import fabric, modern, survey, trees
from atlas.fetch import raw_path
from atlas.importers import alpage, apur_buildings, ign_ground, osm_idf
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_idf.SOURCE_ID, alpage.SOURCE_ID, apur_buildings.SOURCE_ID, ign_ground.SOURCE_ID)
NAMES = [{"name": "Lutetia", "until": 360}]
# Houses from before this year belong to the Roman town and the one that followed it.
LATER = 1000
# The banks of the Seine: the last year in which each old map still shows them.
BANKS = ((1356, "1380_hydro", survey.DITCHES), (1610, "1380_hydro", frozenset()), (1806, "Hydro_1791", frozenset()), (1850, "Vasserot_2_Hydro", frozenset()))
# The lakes of the city's woods were dug after the last of them, and these canals before.
CANALS = ("Canal Saint-Martin", "Canal de l'Ourcq", "Canal Saint-Denis", "Bassin de la Villette")
FARMS = (((-60, 150, 250, 450), 130, (14, 30)), ((700, 1200, 1500, 1880), 260, (10, 22)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are those of Apur, the city's planners, with their heights, roofs and years. "
    "Houses before them stand on the plots of the survey of 1810 to 1836, each from the year that the maps of 1300 to 1741, drawn again "
    "in the ALPAGE project, reach it. They end when a new house or street takes their ground. Before about 1200 and in the villages, houses are "
    "laid out by rule, as many in each century as a place is thought to have had."
)
UNCERTAINTY = (
    "Four in five of today's houses in the city have a year, though many of those are rounded, and few of those in the suburbs do. Others take it from "
    "their period or their neighbours. A house from before the survey is evidence of a plot, not of that house: its size, look and years are estimates. "
    "How full the city was before 1200 is a guess. Houses that were built after 1836 and are gone are missing. The ground is today's, and "
    "parts of the old city lay several metres lower."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings © Apur (ODbL); ALPAGE maps (ODbL) by A.-L. Bethe, C. Bourlet, B. Bove, Y. Brault, N. Faucherre, "
    "M. Fernandez, D. Gherdevich, L. Hermenault, E. Lallau, H. Noizet and P. Rouet; ground IGN, RGE ALTI (Licence Ouverte 2.0)"
)


def paris(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PARIS):
        return [_paris(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    with rasterio.open(raw_path(data_dir, city.lock(ign_ground.SOURCE_ID).get(ign_ground.FILE).sha256)) as file:
        data = file.read(1).astype(float)
        return ground.heights([ground.Raster(np.where(data <= ign_ground.NODATA + 1, np.nan, data), file.transform, ign_ground.CRS, ign_ground.STEP)])


def _waters(features: list[Feature], inland: list, maps: survey.Survey) -> shores.Waters:
    """Today's water, and the Seine as each old map drew it, with today's banks where that map ends."""
    rivers = shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("water") == "river" and f.shape.geom_type.endswith("Polygon")])
    courses = shapely.prepared.prep(shapely.union_all(_lines(features, CANALS)))
    canals = shapely.union_all([p for p in inland if courses.intersects(p)])
    ages = []
    for until, layer, without in BANKS:
        # The maps leave out the river under bridges, and streams that are too narrow to see would be lines on the ground.
        old = maps.water(layer, without).buffer(-4.5).buffer(5.5)
        gaps = old.buffer(22).buffer(-22).intersection(rivers)
        whole = shapely.union_all([rivers.difference(shapely.convex_hull(old)), old, gaps, *([canals] if until > 1830 else [])])
        ages.append((until, whole.buffer(8).buffer(-8)))
    return shores.Waters(shapely.union_all(inland), ages)


def _lines(features: list[Feature], names: tuple[str, ...]) -> list[BaseGeometry]:
    return [place.plane(f.shape) for f in features if f.tags.get("waterway") and f.tags.get("name") in names and f.shape.geom_type == "LineString"]


def _walls(geography: dict, features: list[Feature], maps: survey.Survey, water: BaseGeometry) -> None:
    """Give the walls of the geography their lines from the survey and from today's boulevards."""
    for wall in geography["walls"]:
        if "survey" in wall:
            wall["lines"] = maps.strips(wall["survey"], wall.get("part"))
        elif "chain" in wall:
            wall["lines"] = [maps.chain(wall["chain"], wall["gate"])]
        elif wall.get("ring"):
            wall["lines"] = [survey.ring(features, 60)]
        wall["lines"] = [p for line in wall.get("lines", []) for p in shapely.get_parts(line.difference(water.buffer(3))) if p.length > 12]


def _paris(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_idf.SOURCE_ID, osm_idf.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    maps = survey.Survey(data_dir)
    inland, green, fields = city.land(features)
    heights = _heights(data_dir)
    water = _waters(features, inland, maps)
    first = water.before(water.years[0])
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    earlier = shores.write(folder, water)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    _walls(geography, features, maps, first)
    lines = landmarks.lines(geography, features, heights, shapely.union_all(inland))
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    found = modern.houses(data_dir)
    standing = landmarks.cleared(modern.buildings(found, features), [*taken, *squares])
    wet = shapely.union_all([first, water.before(1700)]).buffer(3)
    cut = fabric.new_streets(geography["opened"], features)
    plots = fabric.on_plots(fabric.Plots(maps), maps, geography, shapely.union_all([wet, *(shape for shape, start, _ in squares if start < 1300)]))
    plots = fabric.until([*plots, *fabric.churches(maps)], standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    plots = landmarks.cleared(plots, [*taken, *squares, *strips])

    spots = np.array([h.middle.coords[0] for h in found if h.start < 1870 and np.hypot(*h.middle.coords[0]) > 2500])
    inside = shapely.convex_hull(maps.grown[-1][1]).buffer(100)
    around = fabric.villages(geography["villages"], spots, shapely.union_all([wet, inside]))
    old = fabric.early(geography, wet)
    near = shapely.union_all([inside, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first, near, FARMS)
    # A village church, a street or a plot of the mapped city ends what was laid out by rule.
    old = landmarks.replaced(landmarks.cleared([*old, *around, *countryside], [*taken, *squares, *strips]), [*plots, *standing])
    houses = [*standing, *plots, *old, *fabric.on_bridges(geography["bridge_houses"], shapely.union_all(inland).buffer(6).buffer(-6))]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1846, old_from=1900, motorways_from=1965, water=shapely.union_all(inland).buffer(-3), tolerance=1.8)
    new = [{"from": year, "to": place.NOW, "width": width * 0.55, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line.difference(first)) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1860) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6500]
    avenues += [(place.line(s["points"]), place.year(s["from"]) + 4) for s in geography["streets"] if s["width"] > 20]
    planted = trees.plant(green, avenues, geography, shapely.union_all([first, *inland]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Paris", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(plots):,} on plots, {len(old):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": paris}
