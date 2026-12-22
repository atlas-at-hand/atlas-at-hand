"""Petra, the capital of the Nabataeans in the mountains of Jordan, from the first farmers of Beidha to the visitors and the town of Wadi
Musa today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the gorges and the quarters of each age are written by hand in content/petra. The mountains'
cliffs are in relief.py, the houses before ours in fabric.py, today's in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city, jerusalem
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.petra import fabric, modern, relief, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_jordan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_jordan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood.
LATER = 1500
# The codes of the older cover start before the Edomites and have steps of 16 years, so that they reach the villages of the Middle Ages.
OLD_YEARS = (-2520, 16)
# The name of the place in each age: Raqmu of the Nabataeans, Petra of the Greeks and Romans, and Wadi Musa, the valley of Moses, of the
# Arabs and the Franks until Burckhardt knew it again in 1812. No name from before the Nabataeans is known: the Sela of the Bible lay elsewhere.
NAMES = [{"name": "Petra", "until": -400}, {"name": "Raqmu", "until": 106}, {"name": "Petra", "until": 700}, {"name": "Wadi Musa", "until": 1812}]

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids. A front cut into the rock stands in a rough piece of cliff of "
    "its own, because heights of the ground in cells of 30 metres do not show the real cliff. The places of the tombs, temples, "
    "churches and paths are OpenStreetMap's where it has them. The mountains are today's, from a model of the surface: where the ground rises steeply, heights are "
    "drawn towards the foot or the top of the slope, so that cliffs stand again, and the Siq and other gorges are cut along the paths that run through "
    "them. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that Microsoft's programs drew from "
    "satellite pictures; most take their year from the growth of the built-up ground since 1975. Earlier houses and tents are laid out by rule in "
    "quarters drawn by hand, as many in each century as each quarter is thought to have had, and fewer on steep ground. Houses that fell lie as "
    "heaps of stones. Trees are laid out by chance."
)
UNCERTAINTY = (
    "Every house and tent before about 1975 is an estimate: no single one is evidence of a house in that place. The cliffs and gorges have the right "
    "place and height within some tens of metres, but their shapes are estimates, and so is the cliff around each tomb. Only some of the more than 600 "
    "carved tombs are drawn. The dates of most tombs are debated by decades, because few have an inscription. The lines of the city walls between the "
    "excavated stretches, the streets away from the colonnaded street, how full each quarter was, and how many people lived here are "
    "estimates. Upper walls and roofs of the temples are reconstructions. The pool is drawn full."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced "
    "using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European "
    "Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def petra(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PETRA):
        return [_petra(record, data_dir, data_dir / "web" / release)]


def _petra(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_jordan.SOURCE_ID, osm_jordan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    site = place.area(geography["site"])
    inland, green, _ = city.land(features)
    # The archaeological park is desert, not a park of trees.
    green = [(shape, dense) for shape, dense in green if shape.area < 2e6 and not site.contains(shape.centroid)]
    water = jerusalem.waters(geography, inland)
    earlier = shores.write(folder, water)

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    built_up = [place.area(v["area"]) for v in geography["villages"]]
    walls = [line for f in features if f.tags.get("natural") == "cliff" and f.shape.geom_type == "LineString" for line in shapely.get_parts(place.plane(f.shape))]
    heights = relief.town(relief.cut(relief.edges(relief.cliffs(surface), walls), geography["gorges"]), terrain.bare(surface, shapely.Polygon()), built_up)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors, margin=12)
    fronts = [(*(float(v) for v in place.to_plane(entry["at"][1], entry["at"][0])), entry["turn"], entry["shape"]) for entry in entries
              if entry["shape"]["kind"] == "rockcut" and not entry["shape"].get("free")]
    trodden = [place.line(s["points"]).buffer(s["width"] / 2 + 2) for s in [*geography["streets"], *geography["gorges"], *geography["beds"]]]
    # The level ground before each front stays open, but not the few metres of it that reach into the cliff.
    before_fronts = [landmarks.forecourt(shape, x, y, turn).difference(landmarks.footprint(shape | {"terrace": None, "width": 400}, "whole", x, y, turn, None)) for x, y, turn, shape in fronts]
    level = [floor for floor, _ in floors if not any(floor.equals(landmarks.forecourt(shape, x, y, turn)) for x, y, turn, shape in fronts)]
    clear = shapely.union_all([*trodden, *before_fronts, *level])
    heights = relief.stand(heights, [(x, y, float(heights.at(np.array([x]), np.array([y]))[0]), turn, shape) for x, y, turn, shape in fronts], clear)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, site)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *strips])
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    beds = [place.line(b["points"]).buffer(b["width"] / 2) for b in geography["beds"]]
    closed = shapely.union_all([*(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]), *beds])
    old = fabric.towns(geography, closed, heights)
    before = landmarks.cleared([*old, *fabric.villages(standing, site, geography)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", [b for b in houses if b.kind != "tent"], squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water.today], [s for s, _ in green], [])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.union_all(built_up)), cKDTree(middles), starts, rail_from=9999, old_from=1950,
                       motorways_from=1990, water=water.today.buffer(-3), tolerance=1.5, earliest=1930)
    planted = trees.plant(green, water, houses + city.taken_land(taken), standing, geography, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Petra", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": petra}
