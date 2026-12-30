"""Aksum in Ethiopia, from farmers on a hillside before 700 BCE through the capital with the giant stelae to the town of today, for
the map close up (atlas/derivations/city).

The landmarks, the settled ground of each period, the old ways and the story are written by hand in content/aksum. fabric.py builds
the houses of earlier times, modern.py today's buildings, ways.py the paths and roads, trees.py the trees
and farmland.py the fields.
"""

from __future__ import annotations

from pathlib import Path

import shapely

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.aksum import fabric, farmland, modern, trees, ways
from atlas.derivations.alexandria import waters
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, terrain
from atlas.derivations.city.buildings import write
from atlas.derivations.city.shores import Waters
from atlas.derivations.great_zimbabwe.ways import footpaths
from atlas.importers import copernicus_dem, osm_ethiopia
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_ethiopia.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID)
# Houses from before this year pave the ground from their first year to their last. What came later grew into today's town.
LATER = 1900
# The codes of the older cover start before the first farmers and have steps of 11 years, to reach today.
OLD_YEARS = (-800, 11)
# Smaller water of today is a pond or a cistern.
SMALLEST = 1500

METHOD = (
    "The stelae, tombs, palaces and churches are drawn from published sizes as simple solids. What stands today is where OpenStreetMap has it. The palaces and "
    "tombs that it lacks were placed after the map of the German expedition of 1906 as N. Chittick redrew it, fitted to five places that both maps "
    "have. The settled ground of each period is drawn by hand after the areas that archaeologists give, and filled with houses by rule: of stone and "
    "clay under flat roofs or thatch in the ancient city, and mostly round under thatch from the Middle Ages on. Today's buildings are the outlines of "
    "Overture Maps, nearly all of which a program of Google drew from pictures from above. The ground is Copernicus's model of the surface at 30 metres, "
    "smoothed of trees and roofs. All level land outside the town counts as fields, from the years in which people lived near it."
)
UNCERTAINTY = (
    "Nearly all houses before our time are estimates: only palaces, tombs, churches and a few common houses were dug up, so no single house is evidence of a "
    "house in that place. How many people lived here is not known; the picture follows an estimate of some 20,000 at the most. What stood above the foundations "
    "of the palaces and of the first churches is a reconstruction. Archaeologists disagree on when two of the giant stelae fell, and on whether King Ezana or King Kaleb "
    "built the first great church. Ruins placed after the map of 1906 can be wrong by some 35 metres. No building of today has a known year apart from a few "
    "landmarks, and no measurement from satellites was at hand, so the years are drawn by chance, the later the farther a house lies from the old town. The homesteads, "
    "footpaths, fields and trees are laid out by chance. The seasonal streams are drawn with water, as in the rains."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Google Open Buildings; "
    "heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved"
)


def aksum(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.AKSUM):
        return [_aksum(record, data_dir, data_dir / "web" / release)]


def water(geography: dict, today: list) -> Waters:
    """Today's reservoirs, and until each was dug or dammed the water without it."""
    basins = [(place.year(b["from"]), shapely.Point(place.spot(b["at"]))) for b in geography["reservoirs"]]
    pools = [p for p in today if p.area > SMALLEST]
    since = [max((year for year, at in basins if p.buffer(30).contains(at)), default=place.year(geography["other_reservoirs"])) for p in pools]
    steps = sorted({year for year in since if year > place.here().first})
    return Waters(shapely.union_all(pools), [(step, shapely.union_all([p for p, year in zip(pools, since, strict=True) if year < step])) for step in steps])


def basins(features: list, geography: dict) -> list:
    """Reservoirs that the map calls basins, which the cities leave out, where the content names them."""
    named = [shapely.Point(place.spot(b["at"])) for b in geography["reservoirs"]]
    found = [place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon") and f.tags.get("water") == "basin"]
    return [shape for shape in found if any(shape.buffer(30).contains(at) for at in named)]


def _aksum(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_ethiopia.SOURCE_ID, osm_ethiopia.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    green = [(shape, each) for shape, each in green if shape.area > 0]
    wet = water(geography, [*inland, *basins(features, geography)])
    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)

    settled = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    homes, places = fabric.homesteads(geography, wet.today, settled, heights)
    towns = fabric.towns(geography, wet.today, heights)
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, shapely.union_all([place.area(r) for r in geography["ruins"]]))
    lines = fabric.walls(geography, heights)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(1.5), w["from"], w["to"]) for w in lines]
    taken = [*taken, *strips]
    standing = landmarks.cleared(modern.buildings(rows, geography), taken)
    level = farmland.level(heights, wet.today)
    town = modern.crowded(standing)
    farmed = city_fields.write(folder, farmland.farms(geography, places), [level.difference(shapely.union_all([settled, farmland.kept_free([t[0] for t in taken])]))])
    shores = waters.write(folder, wet, ([wet.today], [shape for shape, _ in green], place.polygons(level.difference(shapely.union_all([town, *(s for s, _ in green)])))))
    dry = waters.Wet(wet)
    houses = [*waters.on_land(standing, dry), *waters.on_land(landmarks.replaced(landmarks.cleared([*towns, *homes], taken), standing), dry)]
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    streams = ways.streams(features, wet.today)
    planted = trees.plant(geography, wet, houses + city.taken_land(taken), green, streams, heights)
    tiles = write(folder / "tiles", houses, planted, heights)
    # Footpaths end at the wall of the church, and do not run through it.
    closed = shapely.union_all([wet.today, *(shapely.Polygon([p[:2] for p in w["points"]]).buffer(2) for w in lines if "church" in w["name"])])
    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": shores, "tiles": tiles, "landmarks": marks, "lines": lines, "fields": farmed,
        "ways": [*streams, *city.streets(geography["streets"], wet.today, every=12), *footpaths(places, [place.spot(h) for h in geography["hubs"]], closed),
                 *ways.today(features, geography, wet.today)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Aksum", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} of the old city), {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    for year in (-500, 50, 300, 550, 700, 1000, 1500, 1620, 1770, 1900, 1965, 1994, 2007, 2024):
        print(year, sum(b.start <= year < b.end for b in houses), "houses,", sum(b.start <= year < b.end and shapely.contains_xy(settled, *b.shape.centroid.coords[0]) for b in houses), "on the old ground")
    return product


STEPS = {"city": aksum}
