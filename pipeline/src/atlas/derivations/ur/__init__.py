"""Ur, from a village among the marshes to the ruins beside an air base, with Tell al-Ubaid and the city of Nasiriyah, for the
map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the canals and the quarters of each age are written by hand in content/ur. The
river in its old and its new bed is in river.py, the houses before ours in fabric.py, today's in modern.py, and the palms in
trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import baghdad, city
from atlas.derivations.babylon import river as babylon_river
from atlas.derivations.baghdad.river import valley as watered
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.river import relief
from atlas.derivations.city import ground, landmarks, lots, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.ur import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_iraq
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_iraq.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into
# today's Nasiriyah and its villages.
LATER = 1700
# The codes of the older cover start before the first village and have steps of 25 years, so that they reach LATER.
OLD_YEARS = (-4520, 25)
# The model of heights has the ziggurat as a hill, which its landmark draws. This many metres around it are taken as part of that hill.
AROUND_TOWER = 14.0
# How far from the Euphrates and from the canals that run today the land is under crops, in metres. An estimate: the rest is dry.
FIELDS_BY_RIVER, FIELDS_BY_CANAL = 1900.0, 260.0
# The larger streets of old Nasiriyah are lanes of earth from the first year until they get asphalt in the second.
LANES = (1875, 1935)
TOWER = "w1060285722"

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids: a temple tower in stages with three stairs, walls of "
    "mud brick or baked brick with buttresses around courts, graves as open pits, and halls and boats of reeds. Where only the place or a "
    "description is known, the rest is a plain reconstruction. The places of the ziggurat, the Giparu, Ganunmah, E-hursag, the royal graves "
    "and some houses are OpenStreetMap's. The city wall, the harbours, the holy quarter and other buildings follow a plan by Zunkir on "
    "Wikimedia Commons (CC BY-SA 3.0) after Leonard Woolley, set on the ground by those places. Today's buildings are the outlines of Overture "
    "Maps, which joins OpenStreetMap's with those that programs drew from satellite pictures; they take their height from the mean of their "
    "hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines "
    "of the older town. Earlier houses are laid out by rule, small ones on narrow lanes like those that Woolley dug, and as many in each century "
    "as the articles' sizes of the city allow. The houses that ended when the city was sacked, emptied or left become low heaps of clay, and "
    "those that the excavators cleared keep the feet of their walls. Palms are laid out by chance, thickest near the water of their age."
)
UNCERTAINTY = (
    "Every house before about 1975 is an estimate: no single one is evidence of a house in that place, except the few that are landmarks. Years "
    "before 1000 BCE follow the middle chronology and can be up to a century too early, and those before 2300 BCE can be wrong by more. The line "
    "of the city wall is Woolley's guess, of which almost nothing is left, and whether the two hollows were harbours is not proved. The bed of the "
    "old Euphrates, the canals, the suburbs, the villages and most streets are estimates, and so is the year when the river left, drawn here at "
    "300 BCE. How high the ziggurat was, whether it had a temple on top and how Nabonidus finished it are not known. Estimates of how many "
    "people lived in the city go from 17,000 to 250,000. Around 4000 BCE the coast of the Gulf is thought to have come as far as Ur; the "
    "atlas's models of the sea do not show that, since they do not know the silt laid down since, so the map draws marsh lakes whose places are "
    "guesses, and no sea. The ground is today's, with its mounds at all dates, estimated from a model of the surface, and can be wrong by several "
    "metres. Graves that were cut into the ground are drawn with banks around them, because the map's ground has no holes."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; city plan "
    "after Zunkir (Wikimedia Commons, CC BY-SA 3.0); heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def _straight(points: list) -> bool:
    line = shapely.LineString(points)
    return line.length > 40 and np.hypot(*np.subtract(points[-1], points[0])) > 0.95 * line.length


def ur(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.UR):
        return [_ur(record, data_dir, data_dir / "web" / release)]


def _ur(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_iraq.SOURCE_ID, osm_iraq.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    euphrates, water = babylon_river.today(features, inland)
    waters, valley = river.waters(geography, euphrates, water), watered(geography)
    ancient, whole = waters.before(place.year("1900 BCE")), waters.today
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    tower = next(place.plane(f.shape) for f in features if f.id == TOWER)
    heights = relief(surface, terrain.bare(surface, euphrates), euphrates, tower.buffer(AROUND_TOWER, join_style="mitre"))
    heights = ground.levelled(heights, river.floors(geography, heights))
    earlier = baghdad._shores(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, shapely.union_all([ancient, euphrates]))
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, geography)
    old_bed = waters.before(place.year("1600 BCE"))
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares])
    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, waters, closed)
    quarters = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    near = shapely.union_all([quarters.buffer(60), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    villages = fabric.villages(geography, waters, closed)
    before = landmarks.cleared([*towns, *villages, *fabric.farms(valley, near, waters)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    canals = [place.plane(f.shape) for f in features if f.tags.get("waterway") in ("canal", "ditch") and f.shape.geom_type == "LineString"]
    watered_today = shapely.union_all([euphrates.buffer(FIELDS_BY_RIVER), *(c.buffer(FIELDS_BY_CANAL) for c in canals)])
    crops = shapely.intersection(valley, watered_today).difference(place.area(geography["site"]).buffer(150))
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], cairo_modern.fields(crops, whole, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1920, old_from=LANES[1], motorways_from=1985, water=whole.buffer(-3), tolerance=1.5)
    # Roundabouts and ramps came with the cars.
    lanes = [{**r, "from": LANES[0], "to": LANES[1], "surface": "earth", "width": 5.0} for r in roads if r["from"] == LANES[1] and _straight(r["points"]) and old.contains(shapely.LineString(r["points"]))]
    # A street ends at the river of its own age, and crosses the small canals.
    gone = [s for s in geography["streets"] if place.year(s["to"]) <= place.year(geography["river"]["old"]["until"])]
    streets = [*city.streets(gone, old_bed), *city.streets([s for s in geography["streets"] if s not in gone], whole)]
    planted = trees.plant(green, geography, valley, waters, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*streets, *lanes, *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Ur", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": ur}
