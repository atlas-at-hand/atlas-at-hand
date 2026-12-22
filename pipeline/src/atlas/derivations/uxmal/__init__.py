"""Uxmal, the Maya city in the Puuc hills of Yucatán, with its neighbours Nohpat, Xcoch and Kabah, from the first villages about
500 BCE to the ruins of today and their visitors, for the map close up (atlas/derivations/city).

The buildings' dates and sizes, the floors, white ways, ponds, pastures and villages and how many people lived where are
written by hand in content/uxmal. The ground under the forest is in relief.py. What a Maya city in a forest needs whichever it
is comes from Tikal's derivation and from Chichen Itza's: the houses around courts, the villages, the forest and its pastures, the
strips of plaster and today's houses.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import waters
from atlas.derivations.chichen_itza import _before, _paths, _strips, fabric, modern, trees
from atlas.derivations.chichen_itza.relief import raised
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.tikal import _beds, _floors, _middle
from atlas.derivations.tikal import fabric as courts
from atlas.derivations.tikal import relief as banks
from atlas.derivations.tikal.trees import forest, gardens
from atlas.derivations.uxmal import relief
from atlas.importers import copernicus_dem, ghsl_built, osm_mexico
from atlas.sources import SourceRecord, get_source

OVERTURE = "overture-uxmal-2026"
INPUTS = (osm_mexico.SOURCE_ID, OVERTURE, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into today's hotels and villages.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach 2040.
OLD_YEARS = (-510, 10)
NAMES: list[dict] = []
# The motor road from Mérida is drawn from this year on, and the paths between the ruins of Uxmal and of Kabah from these: estimates.
ROAD, PATHS, KABAH_PATHS = 1936, 1938, 1955
# The middles of the two ruins with paths, and how far from them the paths are drawn, in metres.
UXMAL, KABAH, REACH = (-1850.0, 1650.0), (10900.0, -10650.0), 1500.0
# How high the trees stand on the dry land. No ground here is wet, so the second pair is not used.
TREES, HOLLOWS = (6.0, 13.0), (6.0, 13.0)

METHOD = (
    "Temples and houses are drawn from their published sizes and dates as simple solids: the oval pyramid of the Magician, long Puuc houses with a "
    "plain wall below and a frieze of cut stone above, gates with high vaults, pyramids in tiers and round cisterns. Their places are OpenStreetMap's "
    "where it has them. They are red and white while the city lives, mounds under trees after it, and bare limestone once archaeologists have "
    "dug them out. The ground is Copernicus's model of the surface, of which the lower heights within some hundred metres are taken; the "
    "great terraces are set by hand. The houses of the people are laid out by rule, two to five around a court, and lived in by as large a "
    "share as the growth of each town suggests, and those of the later villages in yards. The forest is cut piece by piece as the cities grow, comes back after "
    "them, and is cut again for cattle. Today's houses are the outlines of Overture Maps, with years from the growth of the built-up ground since 1975."
)
UNCERTAINTY = (
    "No single house outside the ruins is evidence of a house in that place before 1975. Only a few buildings of Uxmal carry a date, so the years of the others are "
    "estimates, and so is how many people lived here: articles give 18,000 to 25,000. The surveys of the ruins are not open, so most small "
    "buildings and nearly all cisterns are missing. Nohpat, Xcoch and Cehtzuc are placed by mounds in the terrain and by descriptions, "
    "and the course of the white way between Uxmal and Kabah, the city wall and the ponds are estimates, which their texts say. The red paint is a "
    "reconstruction from small traces. The ground is estimated from the tops of trees and can be wrong by a few metres, and it is the "
    "same in every year, although the terraces were built over centuries."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S "
    "R2023A (European Commission, JRC, CC BY 4.0)"
)


def uxmal(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.UXMAL):
        return [_uxmal(record, data_dir, data_dir / "web" / release)]


def _uxmal(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    # No stream runs on this land; the rain sinks into the limestone.
    features = [f for f in city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE) if "waterway" not in f.tags]
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, _, fields = city.land(features)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    water = waters.waters(features, geography, inland, [])
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    pools = [(e, place.area(e["area"])) for e in geography["waters"]["entries"] if "area" in e]
    # On these floors the ground is paved, and neither houses nor trees stand.
    plazas = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["plazas"]]
    ways = [(place.line(s["points"]).buffer(s["width"] / 2 + 2), place.year(s["from"]), place.year(s["to"])) for s in [*geography["streets"], *geography["causeways"]]]
    clearings = [(place.area(c["area"]), place.year(c["from"]), place.NOW) for c in geography["open"]]

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights, land = relief.bare(surface, [place.area(r["area"]) for r in geography["ruins"]])
    plaza = _middle(geography, "Nunnery")
    zero = float(np.median(heights.at(plaza[0] + np.linspace(-40, 40, 9), np.full(9, plaza[1]))))
    heights = banks.levelled(heights, raised(geography["levels"], heights, zero), pools, plaza)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, [*_beds(geography["causeways"], heights, shapely.union_all([s for s, *_ in plazas])), *floors], margin=5.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors({**geography, "plazas": []}), *_strips(geography["plazas"])]}, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 5), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(data_dir, features, [shape for shape, _, _ in taken], OVERTURE)
    standing = landmarks.cleared(modern.buildings(rows, data_dir), taken)
    closed = shapely.union_all([every_water.buffer(6), *(s for s, *_ in [*taken, *plazas, *strips]), *(s for s, start, _ in ways if start < LATER)])
    old, lived = [], []
    for i, town in enumerate(geography["towns"]):
        # The land between the towns comes last, and leaves their own rings to them.
        others = [shapely.Point(place.spot(t["middle"])).buffer(max(r["until"] for r in t["settled"])) for t in geography["towns"][:i]]
        more, homes = courts.houses(town, land, heights, shapely.union_all([closed, *others]), 562 + i, place.spot(town["middle"]))
        old, lived = [*old, *more], [*lived, *homes]
    # The villages stand until the outlines of today take their place.
    village = fabric.hamlets(geography["villages"], shapely.union_all([every_water.buffer(6), *(s for s, *_ in taken)]))
    houses = [*standing, *_before([*old, *village], standing)]
    # Causeways and plazas of the city are paved, and so is what the visitors walk on today.
    ground.write_cover(folder / "cover.webp", houses, [*plazas], later=LATER, old_years=OLD_YEARS)
    clear = shapely.union_all([*(s for s, *_ in clearings), *fields])
    ground.write_land(folder / "land.webp", [water.today], [window.difference(clear)], fields)

    starts = np.array([b.start for b in standing])
    middles = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    nowhere = shapely.prepared.prep(shapely.Point(1e6, 1e6).buffer(1))
    roads = today.ways(features, nowhere, middles, starts, rail_from=2023, old_from=ROAD, motorways_from=1992, water=water.today.buffer(-3), tolerance=1.5, earliest=ROAD)
    paths = [*_paths(features, UXMAL, REACH, PATHS), *_paths(features, KABAH, REACH, KABAH_PATHS)]
    # The land that is kept free of trees: buildings and plazas in their years, and the great temples ever after.
    looks = [p["look"] for m in marks for p in m["phases"]]
    grown = [spell for spell, look in zip(taken, looks, strict=True) if look != "grass"]
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 3), r["from"], r["to"]) for r in [*roads, *paths]]
    stands = forest(geography, land, houses, [*grown, *plazas, *ways, *clearings, *narrow], every_water, fields, ridges=TREES, swamps=HOLLOWS, middle=UXMAL)
    stands = trees.grazed(stands, geography["pastures"])
    dates = [(place.year(e["from"]), place.year(e["to"])) for e, _ in pools]
    planted = gardens(lived, [(shape, *years) for (_, shape), years in zip(pools, dates, strict=True)], houses + city.taken_land([*taken, *plazas, *ways]), every_water, geography)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water.today), *paths, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Uxmal", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today) in {len(lived):,} groups, {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": uxmal}
