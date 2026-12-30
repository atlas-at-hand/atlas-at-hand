"""Marseille, from the Greeks who founded Massalia to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the shores of the ancient harbour and the coast before the ports, the town before houses lined
today's streets, the share of each district that was built on through time, and what sieges, street works, the destruction of
1943 and the bombs of 1944 ended are written by hand in content/marseille. Today's houses come from IGN's BD TOPO with their
years (modern.py), the houses before them stand along today's streets (fabric.py), and streets, parks and the coast come from
OpenStreetMap. waters.py makes the sea of every age. The ground is IGN's RGE ALTI, which has no houses or trees in it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.genoa import STREAM, _sea_level
from atlas.derivations.lisbon import quays
from atlas.derivations.marseille import fabric, modern, trees
from atlas.derivations.marseille.waters import dry_since, waters
from atlas.derivations.moscow.waters import Dry
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.warsaw import war
from atlas.fetch import raw_path
from atlas.importers import bd_topo_marseille, ghsl_built, ign_ground_marseille, osm_provence
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_provence.SOURCE_ID, bd_topo_marseille.SOURCE_ID, ign_ground_marseille.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "Massalia", "until": -49}, {"name": "Massilia", "until": 700}]
# The houses of Massalia belong to the older city of the cover, whose codes have steps of 8 years from 600 BCE.
LATER, OLD_YEARS = 800, (-600, 8)
GAPS = 5
# Greens in the old town of fewer square metres are lawns of today's squares.
LAWN = 4_000

METHOD = (
    "Landmarks are drawn from their published sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines, heights and, for more than half, years from IGN's BD TOPO. The others take a year from "
    "their part of the city, from the growth of the built-up ground that satellites saw since 1975, or from their height. Until the 10th century the Greek and "
    "Roman town on the hills Saint-Laurent, Moulins and Carmes is laid out by rule, with an estimated share of its lots built on in each period. From then on "
    "houses stand along today's streets, in the share that each part of the city is thought to have had. The shores of the ancient harbour are drawn by hand "
    "through the places where digs met them, at Place Jules-Verne, Place Villeneuve-Bargemon and the Bourse. The sack of 1423, the destruction of the "
    "old quarter in February 1943 and the bombs of 27 May 1944 end houses in drawn areas."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of each part of "
    "the city that had houses. The Greek streets are drawn by rule but for the main one. Where the temples of Massalia stood is not known, and none is drawn. "
    "Between the digs, and on the whole south side of the harbour, the ancient shore can be wrong by tens of metres. The course of the ancient wall is known by "
    "the Bourse and on the hill of the Carmes, and is an estimate elsewhere. "
    "The coast before the ports is drawn by hand without an old map to follow, and can be wrong by hundreds of metres in the north. Most stated years of "
    "today's houses before 1914 are rounded and are spread here over some decades, and those without one can be wrong by decades. The ground is today's "
    "in every age. Streets were levelled and the hills cut in the 19th century, and the sea stood about a metre lower in Greek times."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings and ground IGN, BD TOPO and RGE ALTI (Licence Ouverte 2.0); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)
# The houses were narrow, so the gaps in the walls of their ruins are too: half their width in metres.
NARROW = (0.6, 2.0)
# Today's main streets inside the old town are drawn from this year.
MEDIEVAL = 1000


def marseille(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MARSEILLE):
        return [_marseille(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    """IGN's bare ground, which has nothing under the sea."""
    source = ign_ground_marseille
    with rasterio.open(raw_path(data_dir, city.lock(source.SOURCE_ID).get(source.FILE).sha256)) as file:
        data = file.read(1).astype(float)
        return ground.heights([ground.Raster(np.where(data <= source.NODATA + 1, 0.0, data), file.transform, source.CRS, source.STEP)])


def _marseille(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_provence.SOURCE_ID, osm_provence.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    measured = _heights(data_dir)
    inland, green, fields = city.land(features)
    sea = shores.sea(features, inland, measured)
    ponds = [p for p in inland if p.area > min(STREAM, LAWN) and p.distance(sea) > 30]
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sea)) if part.area > 300]
    ages = waters(sea, geography)
    dry = Dry(ages)
    inner = place.area(geography["old_town"])
    centre = shapely.union_all([place.area(z["area"]) for z in geography["zones"]])
    districts = fabric.districts(geography["districts"])
    destruction = war.War(geography["destroyed"])
    ground.write_land(folder / "land.webp", [sea, *ponds], [s for s, _ in green if s.area >= LAWN or not inner.contains(s.centroid)], fields)
    earlier = shores.write(folder, ages)

    heights = _sea_level(measured, sea)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, sea)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    # Upright quays where the land won for the port since 1844 meets the water. Beaches have none.
    port = [f for f in geography["fills"] if f.get("paved")]
    quay_walls, quay_land = quays.quays({"fills": port}, sea, heights, first=1844)
    lines += quay_walls

    cut = new_streets(geography["opened"], features)
    rows = modern.outlines(modern.records(data_dir), centre)
    standing = landmarks.cleared(modern.buildings(rows, data_dir, modern.zones(geography), fabric.Reached(districts), cut, ages), [*taken, *squares, *strips])

    closed = sea.buffer(4)
    open_ = shapely.union_all([s for s, _ in green if s.area > 15_000 and not inner.contains(s.centroid)])
    old_houses, yards, burned = fabric.lined(features, geography, districts, closed, open_, dry, inner, destruction)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, [*taken, *squares, *strips])
    early = fabric.early(geography, closed, dry, destruction)
    town = shapely.union_all([d.quarter.area for d in districts])
    around = fabric.villages(geography["villages"], shapely.union_all([closed, town]), dry)
    before = landmarks.replaced(landmarks.cleared([*early, *around], [*taken, *squares, *strips]), [*old_houses, *standing])
    kept = {id(b) for b in [*standing, *old_houses]}
    ruins = war.ruins([(b, e) for b, e in burned if id(b) in kept], [*standing, *old_houses], gaps=NARROW)
    houses = [*standing, *old_houses, *before]
    paved = [(place.area(f["area"]).difference(sea), place.year(f["year"]), place.NOW) for f in port]
    paved += [(place.area(q["area"]).intersection(sea.buffer(q["width"])).difference(sea), place.year(q["from"]), place.year(q["to"])) for q in geography["quays"]]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *paved, *quay_land], later=LATER, old_years=OLD_YEARS, gaps=GAPS)
    houses += fabric.heaps(ruins)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    later = {entry["street"] for entry in geography["opened"]}
    kept_streets = [f for f in features if f.tags.get("name") not in later]
    roads = today.ways(kept_streets, prep(inner), cKDTree(middles), starts, rail_from=1848, old_from=MEDIEVAL, motorways_from=1970, water=sea.buffer(-3), tolerance=2.0)
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := dry_since(ages, shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won + 1)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1850) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000
               and not inner.contains(shapely.Point(r["points"][0]))]
    planted, stands = trees.plant(green, avenues, geography, sea, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "sea": True, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], sea), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Marseille", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, {len(ruins):,} ruins), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": marseille}
