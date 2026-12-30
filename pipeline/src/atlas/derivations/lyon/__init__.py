"""The city of Lyon, from the traders of the Iron Age at Vaise to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the places before houses lined today's streets, the share of each district that was built
on through time, what fires, the siege of 1793 and the bombs of 1944 destroyed, the walls and forts, the old arms of the
Rhône and the Saône, the bridges and the villages are written by hand in content/lyon. Today's houses come from IGN's BD TOPO
with their years (modern.py), the houses before them stand along today's streets (fabric.py), and streets, parks and water
come from OpenStreetMap. The ground is IGN's RGE ALTI, which has no houses or trees in it.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import shapely
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.budapest import bridges
from atlas.derivations.city import ground, landmarks, place, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.cologne import without_piers
from atlas.derivations.lyon import fabric, modern, trees
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, on_bridges, until
from atlas.derivations.warsaw import resolve, war
from atlas.fetch import raw_path
from atlas.importers import bd_topo_lyon, ghsl_built, ign_ground, ign_ground_lyon, osm_rhone_alpes
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_rhone_alpes.SOURCE_ID, bd_topo_lyon.SOURCE_ID, ign_ground_lyon.SOURCE_ID, ghsl_built.SOURCE_ID)
NAMES = [{"name": "The confluence of the Rhône and the Saône", "until": -44}, {"name": "Lugdunum", "until": 700}]

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. Today's buildings have their outlines, heights and, for two in three, years from IGN's BD TOPO. The others take a year from "
    "their part of the city, from the growth of the built-up ground that satellites saw since 1975, or from their height. Until the 10th century the "
    "traders' settlement at Vaise, the Roman colony on its grid of streets, Condate, the Canabae and the late Roman town by the Saône are laid out by rule, with an "
    "estimated share of their lots built on in each period. From then on houses stand along today's streets, in the share that each part of the city "
    "is thought to have had, so that the slopes of the Croix-Rousse fill up between 1810 and 1835 and the Brotteaux after 1850. The fire of the year 65, the "
    "siege of 1793, the flood of 1856 and the bombs of 26 May 1944 each end an estimated share of the houses in drawn areas. Before the works of 1772 the rivers meet "
    "farther north, and arms of the Rhône run over the plain of the Brotteaux until dykes closed them."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of each part of "
    "the city that had houses. Archaeologists know a few streets of the colony; the rest of its grid, the line of most of its wall and the places of its "
    "forum and circus are estimated. The Rhône changed its arms with every large flood, so the arms drawn stand for a kind of river, not for a survey of a "
    "year. Most stated years of today's houses before 1914 are rounded and are spread here over some decades, and those without one can be wrong by "
    "decades. Which houses the siege, the flood and the bombs ended is a guess by district. The ground is today's in every age, and the "
    "quarters by the rivers lay several metres lower."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings and ground IGN, BD TOPO and RGE ALTI (Licence Ouverte 2.0); "
    "GHS-BUILT-S R2023A (European Commission, JRC, CC BY 4.0)"
)
# The houses were narrow, so the gaps in the walls of their ruins are too: half their width in metres.
NARROW = (0.6, 2.0)
# Bends of the banks smaller than this, in metres, do not show.
SHORE = 0.8
# Today's main streets inside the old city are drawn from this year.
MEDIEVAL = 1200


def lyon(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LYON):
        return [_lyon(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, water: BaseGeometry) -> ground.Ground:
    """IGN's bare ground, with the rivers at their own level."""
    with rasterio.open(raw_path(data_dir, city.lock(ign_ground_lyon.SOURCE_ID).get(ign_ground_lyon.FILE).sha256)) as file:
        data = file.read(1).astype(float)
        bare = ground.heights([ground.Raster(np.where(data <= ign_ground.NODATA + 1, np.nan, data), file.transform, ign_ground.CRS, ign_ground.STEP)])
    return moscow_waters.level(bare, bare, water)


def widened(geography: dict, found: Waters) -> Waters:
    """The rivers with the wider beds they had before their quays, inside the areas of `rivers.banks`."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    banks = [(place.year(b["until"]), b["by"], place.area(b["area"])) for b in geography["rivers"]["banks"]]
    out = []
    for last, shape in found.ages:
        wider = [shape.intersection(area.buffer(by)).simplify(1.5).buffer(by, quad_segs=4).intersection(area) for until, by, area in banks if last <= until]
        out.append((last, shapely.union_all([shape, *wider]).intersection(window).buffer(2).buffer(-2) if wider else shape))
    return Waters(found.today, out)


def _lyon(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_rhone_alpes.SOURCE_ID, osm_rhone_alpes.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    resolve(geography, features)
    lakes, green, fields = city.land(features)
    river, water = (without_piers(w).simplify(SHORE) for w in moscow_waters.today(features, lakes))
    named = {name for entry in geography["dug"] for name in entry["osm"]}
    dug = moscow_waters.dug(geography, [f for f in features if f.id in named])
    ages = widened(geography, moscow_waters.waters(geography, water, dug))
    dry = moscow_waters.Dry(ages)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    inner = place.area(geography["old_town"])
    centre = shapely.union_all([place.area(z["area"]) for z in geography["zones"][:3]])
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
    viaducts = {b["name"] for b in geography["bridges"] if "clear" in b}
    # No house stands under the old bridge of the Rhône, which ran on over the islands of the left bank.
    strips += [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 2), w["from"], w["to"]) for w in lines if w["name"] in viaducts]

    cut = new_streets(geography["opened"], features)
    rows = modern.outlines(modern.records(data_dir), centre)
    made = modern.buildings(rows, data_dir, modern.zones(geography), fabric.Reached(districts), cut)
    standing = landmarks.cleared(made, [*taken, *squares, *strips])

    closed = water.buffer(4)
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
    houses = [*standing, *old_houses, *before, *on_bridges(geography["bridge_houses"], river)]
    ground.write_cover(folder / "cover.webp", houses, squares)
    houses += ruins

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    later = {entry["street"] for entry in geography["opened"]}
    kept_streets = [f for f in features if f.tags.get("name") not in later]
    roads = today.ways(kept_streets, prep(inner), cKDTree(middles), starts, rail_from=1832, old_from=MEDIEVAL, motorways_from=1970, water=water.buffer(-3), tolerance=2.0)
    # The first railway came from Saint-Étienne in 1832 and the one from Paris in 1854.
    roads = [{**r, "from": max(r["from"], 1832 if min(p[1] for p in r["points"]) < -900 else 1854)} if r["surface"] == "rail" else r for r in roads]
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1857) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000
               and not inner.contains(shapely.Point(r["points"][0]))]
    planted, stands = trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards)
    tiles = write(folder / "tiles", houses, planted, heights, stands)

    parts = {
        "names": NAMES, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], water), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Lyon", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule, {len(ruins):,} ruins), "
          f"{len(planted):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": lyon}
