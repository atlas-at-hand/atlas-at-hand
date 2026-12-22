"""Monte Albán and Oaxaca, from the first villages of the valley to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the levels of the great plaza, the hills with their homes, the quarters and the villages
through time are written by hand in content/monte_alban. The rivers are in waters.py, the houses before ours in
fabric.py, today's in modern.py, and the trees in trees.py. The ground is Copernicus's, with the humps that the great
buildings of the hill make in it taken off, because they are drawn as landmarks.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.chichen_itza import _strips
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cusco import terraces
from atlas.derivations.mexico_city.modern import fields as open_land
from atlas.derivations.monte_alban import fabric, modern, trees, waters
from atlas.derivations.tikal import relief
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_mexico
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Monte Albán", "until": 1484}, {"name": "Huaxyacac", "until": 1522}, {"name": "Antequera", "until": 1821}]
# Houses from before the Spanish town belong to the city on the hill and the villages of its valley.
LATER = 1521
# The codes of the older cover start in 1470 BCE and have steps of 14 years, to reach 2060.
OLD_YEARS = (-1470, 14)
# The middle of the main plaza, whose ground is the zero of the hand-made levels.
PLAZA = (-2960.0, -300.0)
# The land that people tilled lies below this height, in metres over the sea.
VALLEY = 1650.0
# The first train came in 1892. The line to the south-east is a guess of the years after.
RAIL, BRANCH = 1892, 1908
JUNCTION = (1169.0, 718.0)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The ground is estimated from Copernicus's model of the surface at 30 metres, made level by hand "
    "under the great plaza of Monte Albán and the plazas of Atzompa. Today's buildings are the outlines of Overture Maps, almost all drawn by computers "
    "from satellite pictures. They take their height from the mean of their hectare as satellites measured it in 2018, with most houses kept to one or two floors, and their year from the growth "
    "of the built-up ground since 1975, or from hand-drawn outlines of the older city. Earlier houses are laid out by rule: homes around small courts on "
    "terraces along the slopes, as many in each age as the counts of people suggest, hamlets on the valley floor, and after 1521 houses around patios "
    "between the streets of the Spanish grid. The villages and quarters are drawn by hand."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The survey map of the terraces of Monte Albán is not open to copy, so the homes and the walls of the terraces on its slopes are laid out by rule. So are "
    "the places of the hamlets in the valley, which stand for hundreds that surveys found. The line of the city's wall, the buildings of Atzompa, the size and "
    "shape of every village and of the Aztec garrison, and most roads before 1900 are estimates. The rivers keep today's beds in every age, and the year "
    "when the Jalatlaco was covered is a guess. The ground is today's, estimated from a model of roofs and treetops, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings (CC BY 4.0) and "
    "Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 "
    "provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def monte_alban(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MONTE_ALBAN):
        return [_monte_alban(record, data_dir, data_dir / "web" / release)]


def railways(features: list[Feature]) -> list[dict]:
    """The lines to Mexico City and to the south and east. No train runs on them now, so OpenStreetMap has them as disused."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    lines = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("railway") in ("rail", "disused", "abandoned")]
    out = []
    for line in shapely.get_parts(shapely.line_merge(shapely.union_all(lines).intersection(window))):
        if line.length < 300:
            continue
        # North of the station lies the line of 1892, and beyond it to the south and east the later ones.
        first = RAIL if line.centroid.y > JUNCTION[1] and line.centroid.x < JUNCTION[0] else BRANCH
        out.append({"from": first, "to": place.NOW, "width": 5.0, "surface": "rail", "points": np.round(np.array(line.simplify(1.0).coords), 1).tolist()})
    return out


def _monte_alban(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _, green, _ = city.land(features)
    now = waters.today(features)
    water = waters.waters(features, now)
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    earlier = shores.write(folder, water)

    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    heights = relief.levelled(heights, geography["levels"], [], PLAZA)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors, margin=8.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    steps, _ = terraces.walls(geography, heights, features)
    lines = [*landmarks.lines({**geography, "walls": [*geography["walls"], *_strips(geography["plazas"])]}, features, heights, now), *steps]
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines[:len(lines) - len(steps)]]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips])

    closed = shapely.union_all([every_water.buffer(5), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"])])
    levels = shapely.union_all([place.area(entry["area"]) for entry in geography["levels"]])
    hills = fabric.hills(geography, heights, shapely.union_all([closed, levels, *(shape for shape, start, _ in taken if start < 1000)]))
    towns = fabric.towns(geography, features, closed)
    hamlets = fabric.hamlets(geography, heights, every_water, closed)
    villages = fabric.villages(geography, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"] if t["name"] == "Centre")]))
    before = landmarks.cleared([*towns, *villages, *hamlets, *hills], [*taken, *squares, *strips])
    # The Spanish town took the ground of the garrison, and today's houses that of all before them.
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], open_land(window.difference(trees.high(heights, VALLEY)), every_water, standing))

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=RAIL, old_from=1529, motorways_from=1994,
                       water=now.buffer(-3), tolerance=1.5)
    planted, stands = trees.plant(green, geography, every_water, houses + city.taken_land([*taken, *(s for s in squares if s[1] < LATER)]), heights)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], now), *railways(features), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Monte Albán and Oaxaca", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(hills):,} on the hills, {len(hamlets):,} in hamlets, {len(villages):,} in villages, {len(towns):,} in the town), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": monte_alban}
