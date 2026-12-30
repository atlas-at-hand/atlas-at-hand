"""Calakmul, the Maya city of the Kaanul kings in the forest of Campeche, from the first houses about 550 BCE to the ruins in the
biosphere reserve of today, for the map close up (atlas/derivations/city).

The buildings' dates and sizes, the plazas, causeways and reservoirs and how many people lived where are written by hand in
content/calakmul. What a Maya city in a high forest needs comes from Tikal's derivation: the ground under the trees, the houses around
courts and the forest. Nobody lives here today, so the few buildings of the reserve are listed in `TODAY`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import waters
from atlas.derivations.chichen_itza import _paths, _strips
from atlas.derivations.city import ground, landmarks, place, shores, terrain
from atlas.derivations.city.buildings import Building, roofed, write
from atlas.derivations.city.today import dice
from atlas.derivations.tikal import _beds, _floors, _middle, fabric, relief, trees
from atlas.importers import copernicus_dem, osm_mexico
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, copernicus_dem.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last.
LATER = 1900
# The codes of the older cover start before the city's first year and have steps of 10 years, so that they reach 1940.
OLD_YEARS = (-610, 10)
# The city's own name for its centre, as its inscriptions have it. Cyrus Lundell gave the ruins theirs in 1931.
NAMES = [{"name": "Uxte'tuun", "until": 1000}]
# The road through the reserve, the paths between the ruins, and since when it is asphalt: all three are estimates.
ROAD, PATHS = 1982, 1984
# How high the forest stands over the ridges and over the swamps in the model of the surface, in metres, and the trees themselves.
CANOPY, SCRUB = 14.0, 5.0
TREES, LOW = (13.0, 25.0), (6.0, 10.5)
# Up to about how far from the middle every tree stands for itself, in metres.
CLOSE = 5200.0
# Land whose tree tops lie over the second of these heights above the sea is ridge even where it is flat, and none under the first one is.
UPLAND = (227.0, 235.0)
# A mound at least this high stands bare of trees even under the forest, so that the two great pyramids rise out of it.
BARE = 40.0
# The middle of the Great Plaza, on the city's plane.
MIDDLE = (-130.0, -70.0)
# Landmarks that are drawn without a name, since one of their group has it: most courts of the acropolises and rows of the market.
MINOR = "minor"
# Today's buildings by their ids in OpenStreetMap: from when they stand, and how high they are. Years and heights are estimates.
TODAY = {
    "w55607919": (1994, 3.5), "w549767261": (1994, 3.0), "w549767262": (1994, 3.0), "w549767263": (1994, 3.0), "w549767264": (1994, 3.0),
    "w1364627317": (2024, 8.0),
}

METHOD = (
    "Temples and palaces are drawn from their published sizes and dates as simple solids: the great Structure II with its three stairs and four temples, "
    "steep pyramids in tiers, long houses with vaulted rooms, and rows of stelae. The places of the best known are OpenStreetMap's. They "
    "are red over stucco while the city lives, mounds under the forest after it, and bare limestone once archaeologists have dug them "
    "out. The ground is Copernicus's model of the surface, which here shows the tops of a closed forest, smoothed and lowered by 14 metres "
    "on the ridges and 5 in the swamps, so that the centre lies as high as surveys give it; the levels of the plazas are set by hand. The seasonal streams and the two largest reservoirs are "
    "OpenStreetMap's. The houses of the people are laid out by rule: two to five houses around a court, as close together as surveys "
    "counted them, only on dry land, and lived in by as large a share as the city's growth suggests. The forest is cut piece by piece "
    "as the city grows and comes back after it."
)
UNCERTAINTY = (
    "No single house outside the centre is evidence of a house in that place. The survey of the 6,250 buildings on 30 square kilometres and the "
    "lidar data of 2022 are not open, so most buildings are missing or laid out by chance. The courts of the Great and the Small Acropolis, the "
    "market of Chiik Nahb, the Southwest Group and the long wall are drawn from descriptions, and can be wrong by tens of metres. Of the "
    "eight causeways that are described, four are drawn, as straight lines in the direction that the articles give. Many years are rounded or "
    "estimated, and the texts say so. How many people lived here is an estimate too; 50,000 is the number most often given. The red "
    "paint is a reconstruction from traces. The ground is estimated from the tops of the trees and can be wrong by some ten metres, and it "
    "is the same in every year, although the plazas grew by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved"
)


def calakmul(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.CALAKMUL):
        return [_calakmul(record, data_dir, data_dir / "web" / release)]


def _calakmul(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    everything = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    # The streams run only in the rains, so they are lines on the ground and not water that lies there all year.
    features = [f for f in everything if "waterway" not in f.tags]
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, _, fields = city.land(features)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    water = waters.waters(features, geography, inland, [])
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    pools = [(e, place.area(e["area"])) for e in geography["waters"]["entries"]]
    # On these floors the ground is paved, and neither houses nor trees stand.
    plazas = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["plazas"]]
    ways = [(place.line(s["points"]).buffer(s["width"] / 2 + 2), place.year(s["from"]), place.year(s["to"])) for s in [*geography["streets"], *geography["causeways"]]]
    clearings = [(place.area(c["area"]), place.year(c["from"]), place.NOW) for c in geography["open"]]

    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    land = dry(surface)
    heights = relief.levelled(relief.bare(surface, land, CANOPY, SCRUB), geography["levels"], pools, _middle(geography, "Great Plaza"))
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, [*_beds(geography["causeways"], heights, shapely.union_all([s for s, *_ in plazas])), *floors], margin=5.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors({**geography, "plazas": []}), *_strips(geography["plazas"])]}, features, heights, water.today)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 5), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    standing = buildings(features)
    streams = _streams(everything, window)
    beds = shapely.union_all([shapely.LineString(s["points"]).buffer(12) for s in streams])
    closed = shapely.union_all([every_water.buffer(6), beds, *(s for s, *_ in [*taken, *plazas, *strips]), *(s for s, start, _ in ways if start < LATER)])
    old, lived = fabric.houses(geography, land, heights, closed, 631, MIDDLE)
    houses = [*standing, *old]
    # Causeways and plazas of the city are paved.
    ground.write_cover(folder / "cover.webp", houses, [*plazas], later=LATER, old_years=OLD_YEARS)
    clear = shapely.union_all([*(s for s, *_ in clearings), *fields])
    ground.write_land(folder / "land.webp", [water.today], [window.difference(clear)], fields)

    roads, paths = _roads(everything, window), _paths(features, MIDDLE, 2500, PATHS)
    # The land that is kept free of trees: buildings and plazas in their years, and the two great pyramids ever after.
    looks = [(p["look"], m["top"]) for m in marks for p in m["phases"]]
    grown = [spell for spell, (look, high) in zip(taken, looks, strict=True) if look != "grass" or high >= BARE]
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 1), r["from"], r["to"]) for r in [*roads, *paths]]
    stands = trees.forest(geography, land, houses, [*grown, *plazas, *ways, *clearings, *narrow], every_water, fields, ridges=TREES, swamps=LOW, middle=MIDDLE, close=CLOSE)
    dates = [(place.year(e["from"]), place.year(e["to"])) for e, _ in pools]
    planted = trees.gardens(lived, [(shape, *years) for (_, shape), years in zip(pools, dates, strict=True)], houses + city.taken_land([*taken, *plazas, *ways]), every_water, geography)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    nameless = {e["id"] for e in entries if e.get(MINOR)}
    small = [{key: mark[key] for key in ("at", "turn", "shape", "phases")} for mark in marks if mark["id"] in nameless]
    marks = [mark for mark in marks if mark["id"] not in nameless]
    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "minor": small, "lines": lines, "ways": [*streams, *city.streets(geography["streets"], water.today), *paths, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Calakmul", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today) in {len(lived):,} groups, {len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks and {len(small)} without a name, {len(tiles)} tiles")
    return product


def dry(surface: ground.Ground) -> np.ndarray:
    """How much each cell of the whole ground is dry ridge (1) or swamp (0). The dome of the city is as flat as the swamp in places, and lies higher."""
    high = np.clip((surface.all - UPLAND[0]) / (UPLAND[1] - UPLAND[0]), 0, 1)
    return np.maximum(relief.dry(surface), high * high * (3 - 2 * high))


def buildings(features: list[Feature]) -> list[Building]:
    """The booths of the ruins and the hotel in the forest, the only buildings of today."""
    by_id = {f.id: f for f in features if f.shape.geom_type.endswith("Polygon")}
    if missing := TODAY.keys() - by_id.keys():
        raise ValueError(f"OpenStreetMap has no building {', '.join(sorted(missing))}")
    out = []
    for name, (start, height) in TODAY.items():
        shape = max(place.polygons(place.plane(by_id[name].shape)), key=lambda p: p.area)
        out.append(roofed(Building(shapely.geometry.polygon.orient(shape), "kayabuki" if height < 4 else "jutaku", height, start, place.NOW, seed=int(dice(name).integers(1, 32000))), 0.6))
    return out


def _lines(features: list[Feature], key: str, values: tuple[str, ...], window, tolerance: float) -> list[shapely.LineString]:
    out = []
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get(key) in values:
            pieces = shapely.get_parts(place.plane(f.shape).simplify(tolerance).intersection(window))
            out += [p for p in pieces if p.geom_type == "LineString" and p.length > 30]
    return out


def _way(line: shapely.LineString, start: int, width: float, surface: str) -> dict:
    return {"from": start, "to": place.NOW, "width": width, "surface": surface, "points": np.round(np.array(line.segmentize(60).coords), 1).tolist()}


def _streams(features: list[Feature], window) -> list[dict]:
    """The beds that run in the rains, which the Maya made part of the ring of water around the city."""
    return [_way(line, place.here().first, 5.0, "water") for line in _lines(features, "waterway", ("river", "stream", "canal"), window, 4)]


def _roads(features: list[Feature], window) -> list[dict]:
    """The one road through the reserve, a lane wide."""
    return [_way(line, ROAD, 5.0, "asphalt") for line in _lines(features, "highway", ("unclassified", "service", "tertiary", "residential"), window, 2)]


STEPS = {"city": calakmul}
