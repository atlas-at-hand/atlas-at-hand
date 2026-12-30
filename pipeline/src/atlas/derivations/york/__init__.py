"""The city of York, from the fortress of the Ninth Legion to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the fortress, the colonia, the places of Eoforwic, the edge of the town through time, the
walls, the King's Fishpool and the villages are written by hand in content/york. Today's houses come from OpenStreetMap,
with their years by rule inside the walls and from the Council Tax's counts of homes outside them (modern.py). The
barracks of the fortress are laid out by rule (legion.py), and the houses from the Vikings on stand along today's streets
(fabric.py). The ground is OS Terrain 50.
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
from atlas.derivations.city import ground, landmarks, place, quarters, shores, today
from atlas.derivations.city.buildings import write
from atlas.derivations.cologne import without_piers
from atlas.derivations.edinburgh import levelled, trees_on_land
from atlas.derivations.moscow import waters as moscow_waters
from atlas.derivations.paris.fabric import new_streets, until
from atlas.derivations.york import fabric, legion, modern, trees, waters
from atlas.fetch import raw_path
from atlas.importers import ghsl_built, ghsl_height, os_terrain50, osm_north_yorkshire, voa_build_period
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_north_yorkshire.SOURCE_ID, os_terrain50.SOURCE_ID, voa_build_period.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Between the Ouse and the Foss", "until": 71}, {"name": "Eboracum", "until": 450}, {"name": "Eoforwic", "until": 866}, {"name": "Jórvík", "until": 1066}]
# The King's Fishpool lies level: the share of its ground below its level in hundredths, and the metres of level ground and
# of bank around it.
LOW, LEVEL, BANK = 12, 6, 45
# The ground of the Roman town turned green again before the Viking one covered it.
JORVIK = 860
# The open ground of the two castles.
CASTLES = ("The castle", "St George's Field", "The Old Baile")
# When today's streets inside the walls begin, those on that ground, which lead to Skeldergate Bridge,
# and those on the shore of the King's Fishpool.
STREETS, APPROACH, SHORE = 950, 1881, 1200
# Metres beyond the drawn outlines of the town that a street block it reached may reach.
SPILL = 120

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is "
    "a plain reconstruction. The fortress has the lines, gates and main streets that digging found, and its barracks are laid out by rule on the plan that "
    "Roman fortresses share. The town outside it, the colonia, Eoforwic and the trading place by Fishergate are laid out by rule too, with an estimated share "
    "of their lots built on in each age. From the Vikings on houses stand on narrow plots along today's streets, from the year the town reached a place, which "
    "is drawn by hand, until a fire, the siege of 1644 or a building of today takes their ground. Today's buildings have their outlines from OpenStreetMap. "
    "Inside the walls they take their years by rule. Outside, the houses of each small area share out the ages that the Council Tax lists count there, the "
    "oldest where the town came first. The rivers were wider before 1250 by an estimate, and the King's Fishpool lies on the low ground along the Foss."
)
UNCERTAINTY = (
    "A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates, and so are the shares of the places "
    "before the Vikings and the areas of the fires. Nobody has found the first minster or Alcuin's school. How wide the rivers were and where the shores of the "
    "King's Fishpool lay are estimates from today's low ground. Which of today's houses took which age is a guess inside each small area, and single "
    "houses can be wrong by decades. The Roman bridge, the friaries, the walls of the colonia and the older churches are placed to within tens of metres. "
    "The ground is today's, on a grid of 50 metres, though the streets of Roman York lie several metres below it."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground: OS Terrain 50, contains OS data © Crown copyright and database right 2026; ages of homes: Valuation Office Agency; "
    "areas: Office for National Statistics; all three under the Open Government Licence v3.0; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def york(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.YORK):
        return [_york(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, river: BaseGeometry, pool: BaseGeometry) -> ground.Ground:
    """OS Terrain 50, which is bare ground, with the rivers at their own level and the ground of the King's Fishpool level just above."""
    grid, transform = os_terrain50.mosaic(raw_path(data_dir, city.lock(os_terrain50.SOURCE_ID).get(os_terrain50.FILE).sha256), east=range(4, 8), north=range(3, 7), square="se")
    surface = ground.heights([ground.Raster(grid, transform, os_terrain50.CRS, os_terrain50.STEP)])
    wet = moscow_waters.level(surface, surface, river)
    return ground.Ground(*(levelled(g, half, place.polygons(pool), LOW, LEVEL, BANK) for g, half in ((wet.all, place.HALF), (wet.inner, place.INNER))))


def rail_bridges(geography: dict, features: list[Feature]) -> list[dict]:
    """The bridges of the railway, whose names OpenStreetMap does not give, by their lines there."""
    lines = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type == "LineString"}
    out = []
    for entry in geography["rail_bridges"]:
        if missing := set(entry["osm"]) - lines.keys():
            raise ValueError(f"OpenStreetMap has no line {', '.join(sorted(missing))}")
        # One deck under all tracks.
        out.append({"to": place.NOW, **entry, "shape": max((lines[name] for name in entry["osm"]), key=lambda s: s.length)})
    return out


def _york(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_north_yorkshire.SOURCE_ID, osm_north_yorkshire.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    lakes, green, fields = city.land(features)
    river, water = map(without_piers, moscow_waters.today(features, lakes))
    dug = moscow_waters.dug(geography, features)
    ages = waters.waters(geography, river, water, [*dug, waters.ponds(geography, river, water, dug)])
    dry, pool = moscow_waters.Dry(ages), waters.pool(geography)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = shores.write(folder, ages)
    zones = {name: place.area(points) for name, points in geography["zones"].items()}
    walled = shapely.union_all(list(zones.values()))

    heights = _heights(data_dir, river, pool)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares, open_land = ([(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography[key]] for key in ("squares", "open"))
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "bridges": [*geography["bridges"], *rail_bridges(geography, features)]}, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    kept_open = [*taken, *squares, *open_land, *strips]

    town = shapely.union_all([place.area(a) for g in geography["growth"] for a in g["areas"]])
    closed = shapely.union_all([water.buffer(4), *(place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"] if place.year(s["to"]) > 1000)])
    blocks = fabric.street_blocks(features, geography, town.buffer(SPILL), closed, walled)
    standing = modern.buildings(modern.houses(features, {e["osm"] for e in entries if "osm" in e}, geography, zones, blocks, data_dir))
    standing = landmarks.cleared(standing, kept_open)

    cut = new_streets(geography["opened"], features)
    parks = shapely.union_all([s for s, _ in green if s.area > 15_000 and not walled.contains(s.centroid)])
    old_houses, yards = fabric.lined(blocks, geography, parks, dry, walled)
    old_houses = until(old_houses, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut])
    old_houses = landmarks.cleared(old_houses, kept_open)
    early = [*legion.barracks(geography["fortress"]), *fabric.early(geography, water.buffer(4), dry)]
    old_town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1852 for a in g["areas"]])
    around = fabric.villages(geography["villages"], shapely.union_all([closed, old_town]), dry)
    farms = quarters.farms(ages.before(-1000), shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])]), fabric.FARMS)
    before = landmarks.replaced(landmarks.cleared([*early, *around, *farms], kept_open), [*old_houses, *standing])
    houses = [*standing, *old_houses, *before]
    ground.write_cover(folder / "cover.webp", houses, squares, later=JORVIK)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    later = {entry["street"] for entry in geography["opened"]}
    roads = today.ways([f for f in features if f.tags.get("name") not in later], prep(walled), cKDTree(middles), starts, rail_from=1840, old_from=STREETS, motorways_from=1970,
                       water=water.buffer(-3), tolerance=2.0, earliest=1750)
    # The railways came long after the streets of the walled town.
    roads = [{**r, "from": max(r["from"], 1840)} if r["surface"] == "rail" else r for r in roads]
    castle = shapely.union_all([place.area(s["area"]) for s in geography["open"] if s["name"] in CASTLES]).buffer(25)
    shore = pool.buffer(20)
    roads = [{**r, "from": APPROACH if (line := shapely.LineString(r["points"])).intersects(castle) else SHORE if line.intersects(shore) else STREETS}
             if r["from"] == STREETS else r for r in roads]
    new = [{"from": year, "to": place.NOW, "width": width * 0.6, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 8) for r in roads if r["width"] in (13, 11) and 900 < np.hypot(*r["points"][0]) < 5000]
    planted = trees_on_land(trees.plant(green, avenues, geography, water, houses + city.taken_land(taken), yards), dry)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], ages.before(-1000).buffer(4)), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="York", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old_houses):,} along the streets, {len(before):,} by rule), {len(planted):,} trees, "
          f"{len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": york}
