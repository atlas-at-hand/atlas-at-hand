"""Mohenjo-daro on the plain of the Indus, from the village before the city to the ruins, the fields and the villages of
today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the streets and quarters, the courses of the river and the villages of each age are written by
hand in content/mohenjo_daro. The river and the mounds are in river.py, the houses before ours in fabric.py, today's in
modern.py, and the trees in trees.py. Water that came or went and the fields follow the rules of Huế (hue/).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.modern import fields as open_land
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import fabric as hanoi
from atlas.derivations.hanoi.river import relief
from atlas.derivations.hue.water import ages, changes
from atlas.derivations.mohenjo_daro import fabric, modern, river, trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_pakistan
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_pakistan.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. The villages of
# today, which grew from about 1700, count as later.
LATER = 1500
# The codes of the older cover start with the village before the city and have steps of 18 years, so that they reach the villages.
OLD_YEARS = (-2800, 18)
# The river's rise of one summer is not a new river: houses and trees outlast water that came for fewer years than this.
BRIEF = 5
# The year of the barrage at Sukkur, whose canals cross the plain, and how wide they are in metres.
BARRAGE = 1932
CANALS = {"Rice Canal": 70.0, "Dadu Canal": 45.0}
# The Indus Valley State Railway was opened between 1877 and 1879. The year for this stretch is an estimate.
RAILWAY = 1878
# Earth roads between the villages are drawn along today's main roads from this year on. None was tarred before PAVED.
PATHS_FROM, PAVED = 1750, 1945

METHOD = (
    "Landmarks are drawn from the excavators' measurements and descriptions as simple solids: buildings of baked brick on platforms, around "
    "courts, under flat roofs, and the walls that stand open where they were dug. Roofs, upper floors and gates are reconstructions. The mounds "
    "are as high as satellites measured them. The rest of the city is laid out by rule. Long streets cross as in the dug "
    "quarters, lanes divide the blocks between them, and houses of about 50 to 150 square metres stand side by side, as many in each "
    "century as each quarter is thought to have had. In the dug areas their walls stand open from about the year of the digging. Today's "
    "buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs drew from satellite "
    "pictures. They take their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the towns. Roads, canals and "
    "the river of today are OpenStreetMap's. Earlier courses of the river, the villages before our time, and the woods are drawn by hand or laid out by chance."
)
UNCERTAINTY = (
    "Only about a tenth of the mounds is dug, and nothing below the ground water. So most houses and streets of the ancient city are estimates: no "
    "single house outside the landmarks is evidence of a house in that place. How far the city reached beyond the mounds, how full each quarter was and what its "
    "suburbs looked like are guesses. Years of buildings are known to a century or two at best. The excavators dated them by layers, which "
    "are given years here by estimate, and so are the years of the great floods. Buildings in the dug areas are placed from descriptions, and can be wrong by 10 to 40 "
    "metres. What the so-called granary, college, palace and khan were for is debated. Where the Indus ran before the maps of the 19th century is not known, and "
    "its courses here are guesses. The villages before our time are made up, but for the names of Dokri and Badah. The years and heights of most of today's houses are "
    "estimates. The ground is today's: in the city's time the plain lay some seven metres lower, so that the mounds stood higher over it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings (CC BY 4.0) and Microsoft; "
    "heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by "
    "the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def mohenjo_daro(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MOHENJO_DARO):
        return [_mohenjo_daro(record, data_dir, data_dir / "web" / release)]


def paths(roads: list[dict]) -> list[dict]:
    """The roads with their earth years: a cart track runs along each of today's roads before it was built, and no road was
    tarred before PAVED."""
    out = []
    for r in roads:
        if r["surface"] == "rail":
            out.append(r)
            continue
        built = max(r["from"], PAVED)
        out.append({**r, "from": PATHS_FROM, "to": built, "width": min(r["width"], 4), "surface": "earth"})
        out.append({**r, "from": built})
    return out


def _mohenjo_daro(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_pakistan.SOURCE_ID, osm_pakistan.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    site = place.area(geography["site"])
    inland, green, _ = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    rivers, whole = river.today(features, inland, CANALS)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(whole)) if part.area > 300]
    heights = river.relief(surface, relief(surface, terrain.bare(surface, shapely.Polygon()), rivers, whole.difference(rivers)), site)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, rivers)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    made = changes(geography, features, whole)
    earlier = shores.write(folder, ages(whole, made, []))
    lasting = [c for c in made if c.end - c.start >= BRIEF]
    waters = ages(whole, lasting, [])
    # Houses stand on ground that was water once, or will be, only in the years when it is land.
    wet = [(c.shape.buffer(3), c.start, c.end) for c in lasting if c.wet] + [(c.shape.buffer(3), c.end, place.NOW) for c in lasting if not c.wet]
    always = whole.difference(shapely.union_all([c.shape.buffer(1) for c in lasting if not c.wet]))

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, site)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography), [*taken, *squares, *strips, *wet])
    roadways = [(place.line(s["points"]).buffer(s["width"] / 2 + 0.8), place.year(s["from"]), place.year(s["to"])) for s in geography["streets"]]
    ancient = shapely.union_all([shape for shape, _, until in roadways if until < 0])
    town_houses = fabric.towns(geography, shapely.union_all([always, ancient]))
    village_houses = fabric.villages(geography, always.buffer(4))
    town = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    # The walls that the excavators cleared stand for good. The old houses of the villages give way to today's.
    village_houses = hanoi.settled(village_houses, standing, np.random.default_rng(1975))
    before = landmarks.cleared([*town_houses, *village_houses], [*taken, *squares, *strips, *wet])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # The walls in the excavations stand among the ruins for good.
    ground.write_cover(folder / "cover.webp", [b for b in houses if not (b.kind == "harappan" and b.start > LATER)],
                       [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)], later=LATER, old_years=OLD_YEARS)
    # OpenStreetMap has no fields here. All of the ground is plain, so what neither water nor houses cover is farmland.
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    # The river waters the whole plain in every age, and only the mounds stay dry.
    farmland = window.difference(shapely.union_all([always, site]))
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], open_land(farmland, whole, standing),
                      valley=place.polygons(window.difference(site)))
    farmed = city_fields.write(folder, geography, place.polygons(farmland), reach=2_200)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    towns = shapely.prepared.prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    roads = today.ways(features, towns, cKDTree(middles), starts, rail_from=RAILWAY, old_from=1900, motorways_from=2008,
                       water=rivers.buffer(-3), tolerance=1.5, earliest=1900)
    planted = trees.plant(green, geography, waters, houses + city.taken_land(taken), standing, town.buffer(30))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "fields": farmed, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], always), *paths(roads)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Mohenjo-daro", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(town_houses):,} of the ancient city), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": mohenjo_daro}
