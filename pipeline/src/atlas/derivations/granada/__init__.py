"""Granada, from Iberian Iliberri to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the quarters and villages through time are written by hand in
content/granada. Today's buildings, with their years and floors, are the Spanish cadastre's, given their looks as in
Córdoba (cordoba/modern.py); the ground is IGN's, the houses before ours are in fabric.py, the rivers and reservoirs in
waters.py, and the trees are laid out as in Córdoba (cordoba/trees.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from shapely.geometry.base import BaseGeometry
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cordoba import _heights, _squares, modern, trees
from atlas.derivations.cordoba import fabric as cordoba
from atlas.derivations.granada import fabric, waters
from atlas.derivations.madrid import modern as cadastre
from atlas.derivations.madrid import rounded
from atlas.importers import catastro_granada, ghsl_built, ghsl_height, ign_mdt_granada, osm_andalucia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_andalucia.SOURCE_ID, catastro_granada.SOURCE_ID, ign_mdt_granada.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Iliberri", "until": 713}, {"name": "Gharnata", "until": 1492}]
# Houses from before this year pave the ground only in their own years: Iliberri and Florentia on the hill, and Madinat
# Ilbira, which was given up. The codes of the older cover have steps of 8 years from 660 BCE.
LATER, OLD_YEARS = 1013, (-660, 8)

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, "
    "the rest is a plain reconstruction. Today's buildings are the Spanish cadastre's in Granada and 22 municipalities around it, with the "
    "year it gives each and a height from the floors of its parts; beyond them they are OpenStreetMap's with years from satellites. Where "
    "the cadastre gives an old house a round year, a year is drawn between the time the city reached the place and that year. Earlier "
    "houses are laid out by rule, inside the walls between today's streets, as many in each age as a quarter is thought to have had, and "
    "end when a house of today takes their ground or the Gran Vía was cut through them. Madinat Ilbira, the walls, the villages, the farms "
    "and the extent of the city through time are drawn by hand. The ground is IGN's, and the rivers are today's."
)
UNCERTAINTY = (
    "No single house before the 19th century is evidence of a house in that place, and how full each quarter was is an estimate. The walls "
    "of the medina, the Realejo and the Antequeruela are drawn along streets that took their line and can be wrong by up to 100 metres. "
    "The extent of Iliberri and Florentia, the plan of the Roman forum, the places and plans of Madinat Ilbira's mosque and citadel, the "
    "Zirid palace and the mosques that became churches are estimates. The houses of today keep the cadastre's year, which for an old "
    "building may be that of a thorough renovation, or a round year. The ground and the rivers are today's, and the top of the Sierra "
    "Nevada in the south-eastern corner is cut at 1,850 metres. The Darro is too narrow to draw as water; only its bed is kept free of houses, "
    "and of streets below Plaza Nueva until it was vaulted over by 1884."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings: Dirección General del Catastro (CC BY 4.0); ground: MDT05 CC BY 4.0 scne.es "
    "(Instituto Geográfico Nacional); GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def granada(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.GRANADA):
        return [_granada(record, data_dir, data_dir / "web" / release)]


def _granada(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_andalucia.SOURCE_ID, osm_andalucia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    now = waters.today(inland)
    water = waters.waters(geography, features, now)
    earlier = shores.write(folder, water)
    heights = _heights(data_dir, ign_mdt_granada)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = _squares(geography, features)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, now)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = lots.Growth(geography["later"], np.random.default_rng(1238))
    found = cadastre.houses(features, {e["osm"] for e in entries if "osm" in e}, data_dir, growth, source=catastro_granada)
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    vaulted = waters.darro(features, vaulted=True)
    wet = now.union(waters.darro(features)).buffer(4)
    walled = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled")])
    old = fabric.towns(geography, features, wet, walled)
    old = fabric.until(old, standing, geography)
    gone = cordoba.before(found, growth, walled)
    spots = np.array([h.shape.centroid.coords[0] for h in found if h.start < 1930])
    around = fabric.villages(geography["villages"], spots, wet)
    grown = lots.outlines(geography["later"])[-1][1]
    country = fabric.farms(wet, shapely.union_all([grown, walled.buffer(600)]))
    earlier_houses = landmarks.cleared([*old, *gone], [*taken, *squares, *strips])
    before = landmarks.replaced(landmarks.cleared([*around, *country], [*taken, *squares, *strips]), [*standing, *earlier_houses])
    houses = [*standing, *earlier_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [now], [s for s, _ in green], fields)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    inside = shapely.prepared.prep(walled)
    roads = today.ways(features, inside, cKDTree(middles), starts, rail_from=1874, old_from=1238, motorways_from=1975, water=now.buffer(-3), tolerance=2.0)
    roads = _later(roads, [(vaulted, waters.VAULTED), (fabric.gran_via(geography).buffer(-4), fabric.GRAN_VIA + 9)])
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1900) + 6) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = trees.plant(green, geography, water, houses + city.taken_land(taken), standing, avenues, old)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets([{**s, "points": rounded(s["points"])} for s in geography["streets"]], now), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Granada", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(earlier_houses):,} earlier in the town and its quarters, {len(before):,} in villages and farms, "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": granada}


def _later(roads: list[dict], grounds: list[tuple[BaseGeometry, int]]) -> list[dict]:
    """Today's streets on ground that was not a street before a year, from that year: over the vaulted Darro, and the
    Gran Vía."""
    for area, year in grounds:
        out = []
        for road in roads:
            line = shapely.LineString(road["points"])
            if road["from"] >= year or not line.intersects(area):
                out.append(road)
                continue
            for part, start in ((line.difference(area), road["from"]), (line.intersection(area), year)):
                out += [{**road, "from": start, "points": np.round(np.array(piece.coords), 1).tolist()} for piece in shapely.get_parts(part)
                        if piece.geom_type == "LineString" and piece.length >= 8]
        roads = out
    return roads
