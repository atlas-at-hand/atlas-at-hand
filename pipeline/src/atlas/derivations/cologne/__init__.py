"""The city of Cologne, from the first farmers at Lindenthal to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the places before houses lined today's streets, the share of each district that was built
on through time, what sacks, fires and the war destroyed, the walls, the Rhine before its quays with the Roman harbour
behind its island, the bridges and the villages are written by hand in content/cologne. Today's houses come from
OpenStreetMap with their years from rules or from satellites (modern.py), the houses before them stand along today's
streets (fabric.py), and the war ends them and leaves their ruins (warsaw/war.py). The ground is estimated from Copernicus.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import bridges
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.cologne import fabric, modern, trees
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.warsaw import resolve, war
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_koeln
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_koeln.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [
    {"name": "The Rhine at Cologne", "until": -18}, {"name": "Oppidum Ubiorum", "until": 50},
    {"name": "Colonia Claudia Ara Agrippinensium", "until": 460},
]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines and floors from OpenStreetMap. As it gives few years in Cologne, a building takes "
    "one by rule from its part of the city, from the growth of the built-up ground that satellites saw since 1975, or from its floors and use. Until the "
    "10th century the villages, the Roman colony on its grid of streets, its suburbs and forts and the Frankish town are laid out by rule, with an estimated "
    "share of their lots built on in each period. From then on houses stand along today's streets, in the share that each part of the city is thought to "
    "have had, so that the gardens inside the wall of 1180 fill up in the 19th century and the New Town after 1881. The Frankish sack of 355, the Viking "
    "raid of 881 and the bombing of 1942 to 1945 each end an estimated share of the houses in drawn areas, and those of the war leave ruins until the "
    "rubble was cleared. The Rhine is drawn wider before its quays, with a side arm behind an island that was the Roman harbour until it silted up."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of each part of "
    "the city that had houses. The Roman streets are drawn as a regular grid from the two main streets, which today's Hohe Straße and Schildergasse still "
    "follow, and most of the others are estimated. The island and its harbour, the Rhine's old banks and the villages around are placed to within "
    "tens of metres or worse. OpenStreetMap gives few years, so those of today's buildings come from rules and satellites and can be wrong by decades, and "
    "which ones survived the war is a guess by district. The bombs are drawn at four dates, although 262 raids hit the city. Streets that were cut or lost after 1945 "
    "are only partly put back. The ground is today's, estimated from a model of roofs and treetops."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)
# The houses were narrow, so the gaps in the walls of their ruins are too: half their width in metres.
NARROW = (0.6, 2.0)
# A hole in the river smaller than this, in square metres, is a pier.
PIER = 1500
# Main streets inside the wall of 1180 are drawn from the year it was built.
MEDIEVAL = 1180


def cologne(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.COLOGNE):
        return [_cologne(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: BaseGeometry) -> ground.Ground:
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    return moscow_waters.level(surface, terrain.bare(surface, water), water)


def without_piers(water: BaseGeometry) -> BaseGeometry:
    """The map leaves the piers of the bridges out of the river, and they would lie in it as islands."""
    return shapely.union_all([shapely.Polygon(p.exterior, [ring for ring in p.interiors if shapely.Polygon(ring).area > PIER]) for p in place.polygons(water)])


def waters(geography: dict, whole: BaseGeometry, later: list[tuple[int, BaseGeometry]]) -> Waters:
    """The Rhine in every age, wider before its quays. Budapest's waters widen all of today's water, but the harbours of the
    Rhine were dug behind its banks, so that here the banks move without them."""
    ages = moscow_waters.waters(geography, whole, later).ages
    natural = whole.difference(shapely.union_all([shape.buffer(0.5) for _, shape in later]))
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    out = []
    for last, shape in ages:
        wider = [natural.buffer(b["by"], quad_segs=4).intersection(place.area(b["area"])) for b in geography["rivers"]["banks"] if last <= place.year(b["until"])]
        out.append((last, shapely.union_all([shape, *wider]).intersection(window).buffer(2).buffer(-2) if wider else shape))
    return Waters(whole, out)


def _cologne(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_koeln.SOURCE_ID, osm_koeln.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    resolve(geography, features)
    lakes, green, fields = city.land(features)
    river, water = map(without_piers, moscow_waters.today(features, lakes))
    ages = waters(geography, water, moscow_waters.dug(geography, features))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    inner = place.area(geography["old_town"])
    parts_of_city = modern.zones(geography)
    centre = shapely.union_all([place.area(z["area"]) for z in geography["zones"]])
    districts = fabric.districts(geography["districts"])
    destruction = war.War(geography["destroyed"])

    heights = _heights(data_dir, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += bridges.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, centre)
    made, ended = modern.buildings(rows, data_dir, parts_of_city, modern.rebuilt_parts(geography), fabric.Reached(districts), destruction)
    standing = landmarks.cleared(made, [*taken, *squares, *strips])

    closed = water.buffer(4)
    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000 and not inner.contains(s.centroid)])
    old_houses, yards, burned = fabric.lined(features, geography, districts, closed, open_, dry, inner, destruction)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    early = fabric.early(geography, closed, dry, destruction)
    town = shapely.union_all([d.quarter.area for d in districts])
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    kept = {id(b) for b in [*standing, *old_houses]}
    ruins = war.ruins([(b, e) for b, e in [*ended, *burned] if id(b) in kept], [*standing, *old_houses], gaps=NARROW)
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)
    houses += ruins

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    later = {entry["street"] for entry in geography["opened"]}
    kept_streets = [f for f in features if f.tags.get("name") not in later]
    roads = today.ways(kept_streets, prep(inner), cKDTree(middles), starts, rail_from=1859, old_from=MEDIEVAL, motorways_from=1932, water=water.buffer(-3), tolerance=2.0)
    # The railways did not run through the medieval town.
    roads = [{**r, "from": max(r["from"], 1859)} if r["surface"] == "rail" else r for r in roads]
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1885) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000
               and not inner.contains(shapely.Point(r["points"][0]))]
    planted, stands = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Cologne", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, {len(ruins):,} ruins), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": cologne}
