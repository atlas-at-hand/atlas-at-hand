"""Mycenae, Tiryns, Argos and Nafplio, the towns that led the plain of Argos in turn, from the farmers of Lerna to today, for the
map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores of the old gulf and the towns of each age are written by hand in
content/mycenae. The ground is in relief.py, the water in water.py, the houses before ours in fabric.py, today's in
modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria.waters import Wet, on_land, write as write_waters
from atlas.derivations.city import ground, landmarks, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import outlines
from atlas.derivations.mycenae import fabric, modern, relief, trees, water
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1450
# The codes of the older cover have steps of 18 years, so that they reach from the first towns of the Bronze Age to LATER.
OLD_YEARS = (-3010, 18)
# Water lies at the sea's height below this many metres, and on the plain's own ground above it, where the gulf silted up.
SEA_BELOW = 3.0
# After Mycenae the towns lead in turn, and the plain is known by the largest of them.
NAMES = [{"name": "Mycenae", "until": -1100}, {"name": "Plain of Argos", "until": 9999}]
# Country houses of the Greek and Roman plain: when they began and ended, how many, and the length of their sides.
FARMS = (((-480, -250, 100, 480), 170, (11, 19)),)
# The railway of 1886. The map counts its rails as disused, since the last train ran in 2011.
RAILWAY = 1886

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. The walls of Mycenae follow three plans of Martin Leveneur and its tombs one of UndercoverClassicist (both "
    "CC BY-SA 4.0), and the walls of Tiryns a plan of Napoleon Vier (CC BY-SA 3.0), all on Wikimedia Commons, set on the ground by what "
    "OpenStreetMap's mappers drew. The old shores of the gulf are drawn by hand from the one published distance, about 300 metres from Tiryns to "
    "the sea in the Early Bronze Age, and from the low ground of today. Old roads run along today's roads and lanes, chosen as the "
    "easiest way between two towns. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs "
    "drew from satellite pictures; they take their year from hand-drawn outlines of the towns or from the growth of the built-up ground since 1975, and "
    "their height from the floors that the map knows or by estimate. Earlier houses are laid out by rule in areas drawn by hand, as many in "
    "each century as each is thought to have had. Houses that a fire ended become heaps, and those that the excavators cleared keep their "
    "footings. Trees before today are laid out by chance."
)
UNCERTAINTY = (
    "Nearly every house before about 1975 is an estimate: no single one is evidence of a house in that place. Dates of the Bronze Age are known to "
    "some decades at best, and the causes of the fires of about 1200 BCE are debated. How large and how full the towns around Mycenae and Tiryns "
    "were is not known; published figures for their people differ by five to ten times. The shores of the old gulf can be wrong by a "
    "kilometre. The gulf is drawn on today's ground, which the rivers have raised, so its water lies higher than the sea did. The rivers keep today's "
    "courses in every age but for the stream of Tiryns, and are drawn with water, though they are dry for most of the year. The city wall of "
    "ancient Argos, the lower walls of Nafplio and the old roads and streets can be wrong by tens to hundreds of metres. The ground is "
    "estimated from a model of the surface with cells of 30 metres, so small cliffs and terraces are missing."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; walls of Mycenae after "
    "plans by Martin Leveneur (CC BY-SA 4.0), tombs after a plan by UndercoverClassicist (CC BY-SA 4.0), walls of Tiryns after a plan by Napoleon Vier "
    "(CC BY-SA 3.0), all Wikimedia Commons; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and "
    "Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A (European "
    "Commission, JRC, CC BY 4.0)"
)


def mycenae(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MYCENAE):
        return [_mycenae(record, data_dir, data_dir / "web" / release)]


def railway(features: list) -> list:
    """The features, with the disused line between the towns as the railway that it was. Sidings stay out."""
    return [replace(f, tags={**f.tags, "railway": "rail"}) if f.tags.get("railway") == "disused" and "service" not in f.tags else f for f in features]


def _mycenae(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    # The reserves are wetland and open hills, not parks of trees.
    reserve = shapely.union_all([shapely.make_valid(place.plane(f.shape)) for f in features if f.tags.get("leisure") == "nature_reserve" and f.shape.geom_type.endswith("Polygon")])
    green = [(shape, dense) for shape, dense in green if shape.intersection(reserve).area < 0.5 * shape.area or shape.area < 1e6]
    sea = shores.sea(features, inland, surface)
    flat = shapely.union_all([place.area(geography["old_nafplio"]), outlines(geography["later"])[-1][1]])
    heights = relief.bare(surface, sea, flat)
    waters = water.ages(geography, sea, water.lakes(inland, features, sea), water.beds(features, geography["rivers"]), heights)
    wet = Wet(waters)
    old_bay = shapely.union_all([shape for _, shape in waters.ages]).difference(waters.today)
    heights = water.levelled(heights, old_bay)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(waters.today)) if part.area > 300]
    earlier = write_waters(folder, waters, ([waters.today], [s for s, _ in green], fields))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, waters.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 1), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, modern.sites(geography))
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    old = fabric.towns(geography, heights)
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]]).buffer(40)
    countryside = quarters.farms(waters.today.union(old_bay), town, FARMS)
    made = on_land(landmarks.cleared([*old, *countryside, *fabric.villages(standing, geography)], [*taken, *squares, *strips]), wet)
    houses = [*standing, *landmarks.replaced(made, standing)]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    nafplio = shapely.prepared.prep(place.area(geography["old_nafplio"]))
    roads = today.ways(railway(features), nafplio, cKDTree(middles), starts, rail_from=RAILWAY, old_from=1930, motorways_from=1990,
                       water=sea.buffer(-3), tolerance=1.5, earliest=1930)
    planted = trees.plant(green, orchards(features), waters, houses + city.taken_land(taken), standing, town, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Mycenae", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def orchards(features: list) -> list[shapely.Polygon]:
    shapes = [place.plane(f.shape) for f in features if f.tags.get("landuse") == "orchard" and f.shape.geom_type.endswith("Polygon")]
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    return [p for s in shapes for p in place.polygons(shapely.make_valid(s).intersection(window))]


STEPS = {"city": mycenae}
