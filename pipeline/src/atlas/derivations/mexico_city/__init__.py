"""Mexico City and Tenochtitlan in Lake Texcoco, from 1200 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the lake's shores and the quarters through time are written by hand in
content/mexico_city. The lake is in lake.py, the houses before ours in fabric.py, and today's in modern.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, lots, place, today
from atlas.derivations.mexico_city import fabric, lake, modern, trees
from atlas.derivations.mexico_city.tiles import write_tiles
from atlas.importers import ghsl_built, ghsl_height, inegi_ground, osm_mexico
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, modern.SOURCE_ID, inegi_ground.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before the conquest belong to Tenochtitlan and the towns of the lake. What was built later grew into today's city.
LATER = 1521
# The codes of the older cover start in 1215 BCE and have steps of 12 years, one of which ends at the conquest, since codes round down.
OLD_YEARS = (LATER - 12 * 228, 12)
# The lake is gone after this year but for today's water.
DRAINED = 2008

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The ground is INEGI's model of the bare ground at 5 metres. The lake at its largest is "
    "where that ground lies below 2,237 metres in the valley, and its bed is drawn level. Its islands, causeways, the withdrawal of its "
    "shore and the flood of 1629 are drawn by hand after published maps. Today's buildings are the outlines of Overture Maps, which joins "
    "OpenStreetMap's with those that computers drew from satellite pictures. They take their height from the mean of their hectare, as "
    "satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the "
    "older city, between which the city is taken to have spread outward. Earlier houses are laid out by rule between today's streets, as many "
    "in each age as a quarter is thought to have had. The size and shape of each town on the shores is a guess from its importance."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years and heights of most houses since then are estimates. "
    "The shape of the islands, the lake's shore in each year and the courses of the causeways and the dike are estimates and can be wrong by "
    "hundreds of metres. The ground under the old lake has sunk unevenly by up to about 9 metres since 1900, so the lake's bed is drawn level "
    "and the heights there are not those of any past year. How full the towns were is a guess too. The lake rose and fell with the seasons, "
    "and only one shore is drawn for each age. The causeways had cuts with wooden bridges, but how many and where is not known, so "
    "they stand at even distances."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Microsoft and Google; "
    "Fuente: INEGI, Modelo Digital de Terreno de alta resolución LiDAR y de imágenes de satélite, escala 1:10 000, with its heights "
    "resampled and the lake's bed levelled; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def mexico_city(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MEXICO_CITY):
        return [_mexico_city(record, data_dir, data_dir / "web" / release)]


def _mexico_city(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    water = shapely.union_all(inland).intersection(window) if inland else shapely.Polygon()

    bare = lake.bare(data_dir)
    found = lake.lake(geography, bare)
    waters = lake.waters(found, water, DRAINED)
    dry = lake.Dry(found)
    heights = lake.levelled(bare, found)
    earlier = lake.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    # The cover keeps what began before the conquest in codes that end in 1845, so a square that lasts beyond it is two.
    paved = [part for shape, start, end in squares for part in ([(shape, start, LATER), (shape, LATER, end)] if start < LATER < end else [(shape, start, end)])]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    walls, bridges = lake.bridged(geography["walls"], found)
    lines = landmarks.lines({**geography, "walls": [*walls, *lake.banks(geography)], "bridges": bridges}, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] in ("wall", "aqueduct")]

    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e})
    old = lots.outlines(geography["later"])[0][1]
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, dry), [*taken, *squares, *strips])

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    towns = fabric.towns(geography, features, dry, closed)
    villages = fabric.villages(geography, dry, shapely.union_all([closed, *(place.area(t["area"]) for t in geography["towns"])]))
    before = landmarks.cleared([*towns, *villages], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    # The ground of the ruins of 1521 stays rubble until they are gone.
    ground.write_cover(folder / "cover.webp", houses, [*paved, *fabric.rubble(houses, OLD_YEARS)], later=LATER, old_years=OLD_YEARS)
    lakebed = found.bed.difference(lake.farmed(found))
    valley = window.difference(lakebed)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], modern.fields(valley, water, standing), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    # The trunk roads, with their ramps, are the expressways of the 1950s and after.
    fast = [Feature(f.id, {**f.tags, "highway": "motorway"}, f.shape) if f.tags.get("highway") == "trunk" else f for f in features]
    roads = today.ways(fast, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1873, old_from=1600, motorways_from=1960, water=water.buffer(-3), tolerance=2.5)
    roads = _reached(roads, geography, dry)
    # Trees line the wide streets of the quarters from before 1960.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 8000]
    planted = trees.plant(green, avenues, geography, found, waters, houses + city.taken_land(taken))
    tiles = write_tiles(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"]), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Mexico City", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _reached(roads: list[dict], geography: dict, dry: lake.Dry) -> list[dict]:
    """A street is there no earlier than the city reached its middle, and on the lake's bed no earlier than the bed was dry."""
    middles = np.array([r["points"][len(r["points"]) // 2] for r in roads])
    reached, since = modern.front(geography["later"], middles[:, 0], middles[:, 1]), dry.many(middles[:, 0], middles[:, 1])
    out = []
    for road, at, dried in zip(roads, reached, since, strict=True):
        year = road["from"]
        if road["surface"] != "rail":
            year = max(year, -(-int(at) // 10) * 10 if np.isfinite(at) else year, dried + 10 if dried else year)
        out.append({**road, "from": min(year, place.NOW)})
    return out


STEPS = {"city": mexico_city}
