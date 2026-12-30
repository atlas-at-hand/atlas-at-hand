"""The city of Trier, from the farms of the Treveri and the Roman bridge to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the Roman grid of streets, the places before houses lined today's streets, the share of each
district that was built on through time, what raids, sieges and the war destroyed, the walls, the banks of the Mosel, the
bridges and the villages are written by hand in content/trier. Today's houses have their outlines from OpenStreetMap and their
heights from the state's 3D model, with their years from lists of monuments, from rules or from satellites (modern.py). The
houses before them stand along today's streets (fabric.py). The ground is the state's model of 1 metre, and Copernicus in
Luxembourg.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import bridges
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cologne import waters, without_piers
from atlas.derivations.cologne.fabric import Reached, districts, lined, villages
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.trier import fabric, modern, trees
from atlas.derivations.warsaw import resolve, war
from atlas.importers import copernicus_dem, dgm_rlp, ghsl_built, lod2_rlp, osm_rheinland_pfalz
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_rheinland_pfalz.SOURCE_ID, dgm_rlp.SOURCE_ID, lod2_rlp.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "The Mosel at Trier", "until": -16}, {"name": "Augusta Treverorum", "until": 300}, {"name": "Treveris", "until": 900}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines from OpenStreetMap, and their heights and roofs from the 3D model of Rhineland-Palatinate. "
    "Some 600 listed houses have their years from lists of monuments. Any other takes one by rule from its part of the city, from the growth of the built-up "
    "ground that satellites saw since 1975, or from its size. Until the 10th century the Roman town on its grid of streets, its suburbs and the hamlets "
    "between its ruins are laid out by rule, with an estimated share of their lots built on in each period. From then on houses stand along today's "
    "streets, in the share that each part of the city is thought to have had, so that the vineyards and gardens inside the medieval wall fill up in the "
    "19th century. The raid of about 275, the Vikings in 882, the French army in 1674 and the air raids of December 1944 each end an estimated share of "
    "the houses in drawn areas, and the air raids leave ruins until the rubble was cleared. The Mosel is drawn as it runs today, without the harbours "
    "and the wider water that came with its dams, and with an old arm north of the town that was filled up in about 300."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of each part of "
    "the city that had houses. The Roman streets follow a published plan of the excavations, which joins what was found into straight lines. The forum is known "
    "only from pieces of wall, and the circus from the lines of later streets and plots, a few walls and pictures, so their shape above the ground is an "
    "estimate, and so is that of the palace, the temples and the baths that are gone. The river's old banks, the outlines of the districts, the "
    "hamlets and the villages are placed to within tens of metres or worse. Few years of today's houses are known, and which ones survived the war is a "
    "guess by district. The ground is today's: rubble has raised the old town by up to several metres since Roman times, and only the embankments of railways and "
    "motorways are taken out."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ©GeoBasis-DE / LVermGeoRP2026, dl-de/by-2-0, www.lvermgeo.rlp.de [data changed]; heights in Luxembourg produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights "
    "reserved; GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0); plan of Augusta Treverorum by Haselburg-müller (CC BY-SA 2.0) and lists of monuments, German "
    "Wikipedia (CC BY-SA 4.0)"
)
# The houses were narrow, so the gaps in the walls of their ruins are too: half their width in metres.
NARROW = (0.6, 2.0)
# Main streets inside the medieval wall are drawn from about when the north side of it was built.
MEDIEVAL = 1130
# The railway came down the west bank in 1860, went on into the Eifel in 1871, and got a line on the city's own bank in 1878.
RAILWAYS = (1860, 1871, 1878)
# The latitude of the station of Trier West, where the line of 1860 ended, and of the bridge at Konz, up to which it ran on the right bank.
END, KONZ = 49.7650, 49.7020


def trier(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TRIER):
        return [_trier(record, data_dir, data_dir / "web" / release)]


def features_of(data_dir: Path) -> list[Feature]:
    """The features of both extracts. What crosses the border of Luxembourg is in both, and counts once."""
    seen: set[str] = set()
    out = []
    for file in osm_rheinland_pfalz.FILES:
        found = [f for f in city.osm(data_dir, osm_rheinland_pfalz.SOURCE_ID, file) if f.id not in seen]
        seen.update(f.id for f in found)
        out += found
    return out


def _heights(data_dir: Path, features: list[Feature], water: shapely.Geometry) -> ground.Ground:
    measured = ground.heights([terrain.averaged(data_dir, dgm_rlp, dgm_rlp.SIDE)], gaps=True)
    bare = terrain.without_embankments(terrain.with_copernicus(measured, data_dir), features, water)
    return moscow_waters.level(bare, bare, water)


def _opened(road: dict, bank: shapely.Geometry) -> dict:
    """A railway from the year its line opened."""
    if road["surface"] != "rail":
        return road
    middle = shapely.LineString(road["points"]).interpolate(0.5, normalized=True)
    lat = float(place.to_globe(middle.x, middle.y)[1])
    west, north, east = RAILWAYS
    return {**road, "from": max(road["from"], (east if lat > KONZ else west) if bank.contains(middle) else north if lat > END else west)}


def _trier(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = features_of(data_dir)
    geography, entries = place.content("geography"), place.content("landmarks")
    resolve(geography, features)
    lakes, green, fields = city.land(features)
    river, water = map(without_piers, moscow_waters.today(features, lakes))
    ages = waters(geography, water, moscow_waters.dug(geography, features))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    inner = place.area(geography["old_town"])
    centre = shapely.union_all([place.area(z["area"]) for z in geography["zones"]])
    found = districts(geography["districts"])
    destruction = war.War(geography["destroyed"])

    heights = _heights(data_dir, features, water)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [], "bridge_years": {}}, features, heights, river)
    lines += bridges.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    held = shapely.union_all([shape for shape, _, end in taken if end >= place.NOW])
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, held, centre, modern.state(data_dir))
    made = modern.buildings(rows, data_dir, modern.zones(geography), Reached(found), place.content("dated"))
    standing = landmarks.cleared(made, [*taken, *squares, *strips])

    closed = water.buffer(4)
    cut = new_streets(geography["opened"], features)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000 and not inner.contains(s.centroid)])
    old_houses, yards, burned = lined(features, geography, found, closed, open_, dry, inner, destruction, seed=958, house=fabric.house)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    early = fabric.early(geography, closed, dry, destruction)
    town = shapely.union_all([d.quarter.area for d in found])
    around = villages(geography["villages"], shapely.union_all([closed, town]), dry, house=fabric.village)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    kept = {id(b) for b in old_houses}
    ruins = war.ruins([(b, e) for b, e in burned if id(b) in kept], [*standing, *old_houses], gaps=NARROW)
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares)
    houses += ruins

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    later = {entry["street"] for entry in geography["opened"]}
    kept_streets = [f for f in features if f.tags.get("name") not in later]
    roads = today.ways(kept_streets, prep(inner), cKDTree(middles), starts, rail_from=RAILWAYS[0], old_from=MEDIEVAL, motorways_from=1970, water=water.buffer(-3), tolerance=2.0)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    bank = next(p for p in place.polygons(window.difference(river)) if p.contains(shapely.Point(0, 0)))
    shapely.prepare(bank)
    roads = [_opened(r, bank) for r in roads]
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1885) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 5000
               and not inner.contains(shapely.Point(r["points"][0]))]
    planted, stands = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Trier", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, {len(ruins):,} ruins), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": trier}
