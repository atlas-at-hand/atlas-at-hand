"""The city of Oxford, from the ford and the minster to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the share of each district that was built on through time, what fires, the Civil War and the
clearing of slums destroyed, the walls, the streets' years, the arms of the rivers, the bridges and the villages are written by
hand in content/oxford. Today's houses have their outlines from OpenStreetMap and their heights from England's laser survey,
with their years from a list, from rules or from satellites (modern.py). The houses before them stand along today's streets
(fabric.py), many of which are those of the Saxon burh. The ground is the survey's, at 2 metres.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cologne import without_piers
from atlas.derivations.cologne.fabric import Reached, districts, lined, villages
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.oxford import fabric, lidar, modern, trees, waters, ways
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.warsaw import resolve, war
from atlas.importers import ea_lidar, ghsl_built, osm_oxfordshire
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_oxfordshire.SOURCE_ID, ea_lidar.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "Oxenaforda", "until": 1100}, {"name": "Oxenford", "until": 1450}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates and from laser heights as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap, and their heights and roofs from the laser survey of the "
    "Environment Agency. Some have their years from a list, the colleges' from the time their grounds were built on, and any other by rule from its part of the "
    "city, from the growth of the built-up ground that satellites saw since 1975, or from its size. From about 900 on houses stand along today's streets, in "
    "the share that each part of the town is thought to have had: it rises to the 13th century, falls with the Black Death of 1348 and 1349, and rises again "
    "from about 1580. The fires of 979, 1138, 1190, 1236 and 1644, the sack of 1009, Stephen's army in 1142, the earthworks of the Civil War and the clearing "
    "of St Ebbe's in the 1960s each end an estimated share of the houses in drawn areas. The rivers and their arms are drawn as they run today, without the "
    "canal before 1790 and without the reservoirs and gravel pits before they were dug."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of each part of "
    "the town that had houses. The friaries, the abbeys of Osney and Rewley, the king's palace and the first halls are known from texts, a few old views and "
    "small excavations, so their places are right to within tens of metres and their shapes are estimates. The rampart of the burh follows the wall of the "
    "13th century, and its eastern end is debated. The line of the earthworks of the Civil War is a guess from descriptions of an old plan. Few years of "
    "today's houses are known. Where the rivers' arms lay before they were mapped is known only in places. The ground is today's: people have raised the old "
    "town by up to several metres since Saxon times, and only the embankments of railways and motorways and the mound of the castle before 1071 are taken out."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); © Environment Agency copyright and/or database right 2022, all rights reserved, Open Government Licence v3.0 (heights, changed); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)
# The mound of the castle and the ditch around it were made in this year.
CASTLE = 1071
# Water narrower than twice this many metres is a stream.
NARROW = 6


def oxford(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.OXFORD):
        return [_oxford(record, data_dir, data_dir / "web" / release)]


def joined(entries: list[dict], features: list[Feature]) -> list[Feature]:
    """The buildings that the map has in several pieces, each as one feature with the number that its landmark gives it."""
    shapes = {f.id: f.shape for f in features if f.shape.geom_type.endswith("Polygon")}
    out = []
    for entry in entries:
        if "parts" not in entry:
            continue
        if missing := set(entry["parts"]) - shapes.keys():
            raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
        # The pieces touch, or nearly.
        whole = shapely.union_all([place.plane(shapes[name]).buffer(0.3, join_style="mitre") for name in entry["parts"]]).buffer(-0.3, join_style="mitre")
        lon_lat = shapely.transform(whole, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))
        out.append(Feature(entry["osm"], {"building": "yes"}, lon_lat))
    return out


def _without_mound(heights: ground.Ground, mound: shapely.Geometry) -> ground.Ground:
    """The ground before the castle: level where its mound is now, at the lowest height around its foot."""
    x, y = shapely.get_coordinates(mound.exterior.segmentize(8)).T
    floor = float(np.quantile(heights.at(x, y), 0.3))
    grids = []
    for grid, half in ((heights.all, place.HALF), (heights.inner, place.INNER)):
        across, up = ground.centres(half, grid.shape[0])
        within = shapely.contains_xy(mound, across.ravel(), up.ravel()).reshape(across.shape)
        grids.append(np.where(within, np.minimum(grid, floor), grid))
    return ground.Ground(*grids)


def _oxford(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_oxfordshire.SOURCE_ID, osm_oxfordshire.FILE)
    geography, entries, dated = place.content("geography"), place.content("landmarks"), place.content("dated")
    features = [*features, *joined(entries, features)]
    resolve(geography, features)
    lakes, green, fields = city.land(features)
    # The map draws its water in cells of 13 metres, on which a narrow arm swells. Those are strips of their own (ways.py).
    river, water = (without_piers(w).buffer(-NARROW).buffer(NARROW) for w in moscow_waters.today(features, lakes))
    ages = waters.ages(geography, features, river, water)
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    inner = place.area(geography["old_town"])
    zones = modern.zones(geography)
    suburbs = shapely.union_all([place.area(z["area"]) for z in geography["zones"]])
    found = districts(geography["districts"])
    destruction = war.War(geography["destroyed"])

    heights = moscow_waters.level(*[terrain.without_embankments(lidar.bare(data_dir), features, water)] * 2, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    before = _without_mound(heights, place.area(geography["mound"]))
    ground.write_heights(folder / "ground-before.webp", before.all)
    ground.write_heights(folder / "inner-before.webp", before.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += ways.bridges(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    streams = ways.streams(geography, features, water)
    brooks = [(shapely.LineString(s["points"]).buffer(s["width"] / 2 + 2), s["from"], s["to"]) for s in streams]

    held = shapely.union_all([shape for shape, _, end in taken if end >= place.NOW])
    marked = {e["osm"] for e in entries if "osm" in e} | {name for e in entries for name in e.get("parts", [])}
    rows = modern.outlines(features, marked, held, suburbs)
    made = modern.buildings(rows, data_dir, [*modern.grounds(dated, features), *zones], Reached(found), dated["buildings"])
    standing = landmarks.cleared(made, [*taken, *squares, *strips])

    streets, their = ways.named(geography, features, water.buffer(-5))
    closed = shapely.union_all([water.buffer(4), *(shape for shape, _, end in brooks if end >= place.NOW)])
    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000 and not inner.contains(s.centroid)])
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    old_houses, yards, _ = lined(features, geography, found, closed, open_, dry, inner, destruction, seed=1209, house=fabric.house)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips, *brooks])
    town = shapely.union_all([d.quarter.area for d in found])
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry, house=fabric.village)
    older = landmarks.replaced(landmarks.cleared([*fabric.early(geography, closed, dry), *around], [*taken, *squares, *strips, *brooks]), [*old_houses, *standing])
    houses = [*standing, *old_houses, *older]
    ground.write_cover(folder / "cover.webp", houses, squares)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    shallow, built = water.buffer(-3), cKDTree(middles)
    country, rural = ways.lanes(geography, features, their, suburbs, shallow)
    larger = {"rail_from": geography["railway"], "motorways_from": 1990, "water": shallow, "tolerance": 2.0}
    roads = today.ways([f for f in features if f.id not in their | rural], prep(inner), built, starts, old_from=ways.ASPHALT, **larger)
    # A country road goes on as today's road when its track ends, whenever the houses along it were built.
    roads += today.ways([f for f in features if f.id in rural], prep(window), built, starts, old_from=ways.LANES[1], **larger)
    roads += ways.homes(features, their, rural, inner, built, starts, shallow)
    grass = ways.lawns(geography, features, [*taken, *((b.shape, b.start, b.end) for b in houses)])
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1885) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000
               and not inner.contains(shapely.Point(r["points"][0]))]
    banks = [shapely.LineString(ring.coords) for p in place.polygons(river) for ring in (p.exterior, *p.interiors) if ring.length > 400]
    planted, stands = trees.plant(green, avenues, geography, water, banks, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "shores": earlier,
        "ground_before": {"until": CASTLE, "path": f"{record.id}/ground-before.webp", "inner": f"{record.id}/inner-before.webp"},
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*streams, *city.streets(geography["streets"], water), *country, *streets, *roads, *grass],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Oxford", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(older):,} by rule), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": oxford}
