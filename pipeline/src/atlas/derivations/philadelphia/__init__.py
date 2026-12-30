"""Philadelphia, from the towns of the Lenape to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the old bank of the Delaware, the growth of the city, its works, the villages and the
railways above the streets are written by hand in content/philadelphia. Today's buildings come from OpenStreetMap with
years shared out from the census's block groups (modern.py), and the houses before them stand along today's streets
(fabric.py). The waters are in waters.py, the wharves, elevated railways and yards in wharves.py, and the trees in
trees.py. The ground is the bare ground of USGS's 3D Elevation Program.
"""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.london import waters as london_waters
from atlas.derivations.mexico_city.work import aside, spread
from atlas.derivations.new_york import ground_3dep
from atlas.derivations.philadelphia import fabric, modern, trees, waters, wharves
from atlas.derivations.washington import fabric as washington
from atlas.derivations.washington import waters as washington_waters
from atlas.importers import acs_housing_age, ghsl_built, ghsl_height, osm_philadelphia, usgs_3dep_philadelphia
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_philadelphia.SOURCE_ID, acs_housing_age.SOURCE_ID, usgs_3dep_philadelphia.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Lenapehoking", "until": 1682}]
# The widest gap in cells between houses that is paved too, below the default, so that gardens stay green.
GAPS = 5
# A house counts as in the built-up town once so many of so many nearest houses within so many metres stand (washington/fabric.py). Fewer than in
# Washington, because rows went up block by block, and the streets between them were paved with the first of them.
DENSE = (4, 16, 60.0)
# Farmhouses of the country around: the years they began and ended, how many, and the length of their sides.
FARMS = (((1685, 1740, 1820, 1890), 110, (9, 15)), ((1740, 1800, 1860, 1930), 150, (9, 16)))
# The first railways of the city and of New Jersey, and the first motorways.
RAILWAYS, MOTORWAYS = 1834, 1958

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a "
    "plain reconstruction. Today's buildings have their outlines and most of their heights from OpenStreetMap. Their years are estimates: the U.S. Census "
    "Bureau gives by decade when the homes of each block group were built, and those decades are shared out among its buildings. All homes from before 1940 are one "
    "period there, and inside it a building takes its year from the city's growth, drawn by hand for 16 dates. Buildings without homes take theirs from "
    "satellites since 1975 or from the usual age of their kind. Houses before today's stand in rows along today's streets, from the year that the city "
    "reached a place. They stand farther apart towards the city's edge. The streets of Penn's plan are drawn through the woods from 1682, though many were cut only later. The towns of the Lenape, the villages, the farms, the wharves, the piers and the tracks of the rail "
    "yards are laid out by rule. The rivers are today's, with the land won from the Delaware, the covered creeks and the lost islands drawn by hand."
)
UNCERTAINTY = (
    "Nearly every year of an ordinary building is an estimate. It fits the census's count for its block group, but the building beside it may be the older "
    "one. Years before 1940 come from hand-drawn outlines that can be wrong by ten to twenty years and a few hundred metres. The census asks people who often guess the "
    "age of their home. A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates. Streets that "
    "are gone are missing. The banks of the Delaware before 1900, the islands, the creeks and every wharf can be wrong by 50 to 100 metres. Where the "
    "towns of the Lenape stood is known only roughly, and their houses are drawn after those of the Lenape in general."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ages of homes: U.S. Census Bureau, American Community Survey 2020 to 2024; ground: U.S. Geological Survey, "
    "3D Elevation Program; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def philadelphia(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    # Python looks for unused rings of objects again and again among the millions of outlines, which takes half a minute and finds none.
    gc.disable()
    try:
        with place.visit(place.PHILADELPHIA):
            return [_philadelphia(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.enable()


def features_of(data_dir: Path) -> list[Feature]:
    """The features of the two states, each once. A closed way can come twice in one extract, as a line and as an area."""
    seen, out = set(), []
    for part in spread(lambda n: list(city.osm(data_dir, osm_philadelphia.SOURCE_ID, osm_philadelphia.FILES[n])), len(osm_philadelphia.FILES)):
        for f in part:
            key = (f.id, f.shape.geom_type)
            if key not in seen:
                seen.add(key)
                out.append(f)
    return out


def _philadelphia(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = features_of(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    tidal, pool = waters.tidal(features), waters.pool(features)
    river = tidal.union(pool)
    others = [p for p in lakes if not p.within(river.buffer(5))]
    water = waters.waters(features, geography, river, others)
    first = water.before(water.years[0])

    def water_drawn() -> list[dict]:
        ground.write_land(folder / "land.webp", [river, *others], [s for s, _ in green], fields)
        return shores.write(folder, water)

    # The pictures of the water, and later the trees and the ground's cover, need nothing from the steps beside them.
    earlier = aside(water_drawn)

    heights = washington_waters.floored(ground_3dep.heights(data_dir, usgs_3dep_philadelphia), tidal)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    piers, sheds = wharves.wharves(geography["wharves"], water, washington_waters.TIDE)
    lines += [*piers, *wharves.railways(geography["railways"], features, heights)]

    found, usual = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, geography, data_dir, geography["building_years"])
    standing = landmarks.cleared(modern.buildings(found, usual, geography), [*taken, *squares])
    open_ = shapely.union_all([s for s, _ in green if s.area > 9_000])
    old = fabric.lined(features, geography, river.buffer(4).union(place.area(geography["piers"])), open_, standing)
    # What stood where the river still was came after it.
    houses = fabric.burned([*standing, *old], geography)
    late = london_waters.dry_since(water, shapely.get_coordinates(shapely.centroid([b.shape for b in houses])))
    for house, wet in zip(houses, late.tolist(), strict=True):
        house.start = max(house.start, wet)
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips])
    standing = [b for b in standing if b.end > b.start]

    roadway = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1862 for a in g["areas"]])
    country = [*fabric.villages(geography, first.union(roadway)), *quarters.farms(first, town, FARMS)]
    before = landmarks.replaced(landmarks.cleared(country, [*taken, *squares, *strips]), [*old, *standing])
    houses = [*standing, *old, *before, *sheds]
    cover = aside(lambda: ground.write_cover(folder / "cover.webp", washington.paving(houses, DENSE), squares, later=1650, gaps=GAPS))
    avenues = [(place.line(a["points"]), place.year(a["from"])) for a in geography["avenues"]]
    wood = aside(lambda: trees.plant(green, avenues, geography, shapely.union_all([first, *others]), houses + city.taken_land([*taken, *squares])))

    starts = np.array([b.start for b in standing])
    built = cKDTree(shapely.get_coordinates(shapely.centroid([b.shape for b in standing])))
    old_town = shapely.prepared.prep(shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1800 for a in g["areas"]]))
    roads = today.ways(features, old_town, built, starts, rail_from=RAILWAYS, old_from=1790, motorways_from=MOTORWAYS, water=river.buffer(-3), tolerance=2.4, earliest=1800)
    planted, stands = wood()
    cover()
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "tide": washington_waters.TIDE, "shores": earlier(), "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], first), *wharves.yards(geography["yards"]), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Philadelphia", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(old):,} along the streets, {len(before):,} by rule, {len(planted):,} trees, {len(stands):,} stands of forest, "
          f"{len(piers)} wharves, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": philadelphia}
