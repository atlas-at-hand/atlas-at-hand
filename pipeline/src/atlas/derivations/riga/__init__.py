"""The city of Riga, from the villages on the Rīdzene before the bishop's town to today, for the map close up
(atlas/derivations/city).

The ground is Latvia's model of the bare ground (relief.py). Two old plans say where the Daugava, its arms and its
islands lay before the harbour works (waters.py). The landmarks' dates and sizes, the walls and ramparts, the edge of
the town through time, the fires and the villages are written by hand in content/riga. Today's houses have their outlines
from OpenStreetMap and their years from the cadastre (modern.py), and the houses before them stand along today's
streets (fabric.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.copenhagen import inland
from atlas.derivations.moscow import _walls
from atlas.derivations.moscow.fabric import villages
from atlas.derivations.moscow.waters import level
from atlas.derivations.paris.fabric import until
from atlas.derivations.riga import fabric, modern, relief, waters
from atlas.derivations.st_petersburg import bridges
from atlas.derivations.st_petersburg import waters as petersburg_waters
from atlas.derivations.st_petersburg.trees import on_land
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.vienna import _squares
from atlas.derivations.vilnius import trees
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, lgia_dtm, osm_latvia, vzd_cadastre
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_latvia.SOURCE_ID, vzd_cadastre.SOURCE_ID, lgia_dtm.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "The villages on the Rīdzene", "until": 1201}]
# Houses from before this year pave the ground from their first year to their last: the huts of the villages before the town.
LATER = 1201

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap, and in the city of Riga their "
    "years, floors and walls from the state's cadastre. The cadastre's round years for older houses are spread over the years around them. "
    "A house it does not know takes its year from its part of the town, from the growth of the built-up ground that satellites saw since "
    "1975, or from rules for its floors and its use. Houses before today's stand along today's streets from the year that the town "
    "reached a place, which is drawn by hand for several dates with an edge made ragged by chance, with storehouses, sheds and gardens in "
    "the yards. They are of timber until brick was usual or required in each part of the town. Fires end some of them, and the open "
    "ground before the ramparts all of them. The villages are laid out by rule. The Daugava and its islands come from a survey of 1843, "
    "read by eye, and from a plan of the town in 1939, traced by script; the walls, ramparts and moats from plans of 1400, 1718 and 1802."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the areas "
    "of the fires. Before 1843 the river is drawn as it was then, although its banks and islands moved with every spring flood, and its "
    "state between the plans changes at one estimated year. Streets that are gone are missing, and the sheds and gardens behind the houses "
    "are made up. The villages before the town and around it are placed where finds, old maps and later names put them, and their sizes "
    "are estimates. The lines of walls, ramparts and moats can be wrong by some tens of metres. The ground is today's, so the sand hills "
    "that were levelled before the ramparts in the 18th century are missing."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings of the cadastre © State Land Service of Latvia (CC BY 4.0); digital terrain model © Latvian "
    "Geospatial Information Agency (CC BY 4.0); the river in 1939 traced from the plan \"Rīgas plāns par 1939. gadu\" by Miksteips, Wikimedia "
    "Commons (CC BY-SA 4.0); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)
# The first railway, to Daugavpils, opened in 1861.
RAILWAY = 1861
CANAL, CANAL_BANKS = "w84910407", 45
# A house on ground that is empty today ended with the first new ones beside it of these years, when the suburbs were built anew.
CLEARED = (1944, 1992)
# Cells of about 13 m: gaps between houses up to this many are paved.
GAPS = 4


def riga(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.RIGA):
        return [_riga(record, data_dir, data_dir / "web" / release)]


def _riga(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_latvia.SOURCE_ID, osm_latvia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    _walls(geography, features)
    bare = relief.bare(data_dir)
    lakes, green, fields = city.land(features)
    sea = shores.sea(features, lakes, bare)
    # The map's shores have points every few decimetres, which makes buffers take minutes; a metre is finer than the masks.
    water = petersburg_waters.today(features, lakes, sea).simplify(1.0)
    ages = waters.waters(geography, features, water, inland(lakes, sea), place.here().content)
    dry = Dry(ages)
    closed = water.buffer(4)
    late = shapely.union_all([place.area(g["area"]) for g in geography["gardens"] if place.year(g["from"]) > 1900] or [shapely.Polygon()])
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000]).difference(late)
    # Today's houses and the houses before them take a minute or two each, so forked copies of this process make them beside
    # the rest. They fork before any thread starts, and read what they need from SHARED rather than having it sent.
    SHARED.update(data_dir=data_dir, features=features, geography=geography, water=water, dry=dry, closed=closed, open_=open_,
                  taken={e["osm"] for e in entries if "osm" in e})
    making = ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("fork"))
    made_today, made_lined = making.submit(_today), making.submit(_lined)
    drawing = ThreadPoolExecutor(1)
    earlier = drawing.submit(shores.write, folder, ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)

    # The banks of the canal, dug in 1861 out of the old moat, would lie as a trench across the fields of earlier ages.
    trench = shapely.union_all([place.plane(f.shape) for f in features if f.id == CANAL]).buffer(CANAL_BANKS)
    bare = terrain.filled_in(terrain.without_embankments(bare, features, water), trench)
    heights = level(bare, bare, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, water)
    lines += bridges.lines(geography, features, heights, water, ages)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    standing = landmarks.cleared(made_today.result(), [*taken, *squares, *strips])
    old_houses, yards = made_lined.result()
    making.shutdown()
    SHARED.clear()
    old_houses = until(old_houses, standing, [], young=CLEARED)
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    early = fabric.early(geography, closed, dry)
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    # One hut of each camp is its landmark.
    huts = [b for b in fabric.camps(geography) if not any(b.shape.intersects(shape) for shape, _, _ in taken)]
    houses = [*standing, *old_houses, *before, *huts]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, gaps=GAPS)

    # A street takes its year from the houses along it, those before today's too.
    along = [*standing, *old_houses]
    middles = np.array([b.shape.centroid.coords[0] for b in along])
    starts = np.array([b.start for b in along])
    roads = today.ways(features, shapely.prepared.prep(place.area(geography["old"])), cKDTree(middles), starts, rail_from=RAILWAY, old_from=1230,
                       motorways_from=1970, water=water.buffer(-3), tolerance=2.0, earliest=1500)
    later = [(place.year(r["from"]), place.area(r["area"]), place.year(r["trees"])) for r in geography["later_roads"]]
    for road in roads:
        # A road on land that was water came after the land.
        middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
        if won := dry.since(middle):
            road["from"] = max(road["from"], won + 2)
        if road["surface"] != "rail":
            road["from"] = max([road["from"], *(year for year, area, _ in later if area.contains(middle))])
    avenues = []
    for road in roads:
        line = shapely.LineString(road["points"])
        if road["width"] in (13, 11) and np.hypot(*road["points"][0]) < 6000:
            middle = line.interpolate(0.5, normalized=True)
            avenues.append((line, max([road["from"] + 10, 1870, *(trees for _, area, trees in later if area.contains(middle))])))
    planted = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    planted = on_land(planted, dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier.result(),
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    drawing.shutdown()
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Riga", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, and the camps' huts), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


SHARED: dict = {}


def _today() -> list:
    rows = modern.outlines(SHARED["features"], SHARED["taken"])
    wet = shapely.prepared.prep(SHARED["water"].buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    return modern.buildings(rows, SHARED["data_dir"], SHARED["geography"], SHARED["dry"])


def _lined() -> tuple[list, list]:
    return fabric.lined(SHARED["features"], SHARED["geography"], SHARED["closed"], SHARED["open_"], SHARED["dry"])


STEPS = {"city": riga}
