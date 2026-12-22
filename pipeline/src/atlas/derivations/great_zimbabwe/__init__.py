"""Great Zimbabwe, from farmers under a granite hill in the year 300 through the city of stone to the ruins, the villages and
the lake of today, for the map close up (atlas/derivations/city).

The landmarks, the lines of the stone walls, the settled ground of each period and the clay pits are written by hand in
content/great_zimbabwe, most of them after two published surveys. stones.py builds the walls, fabric.py the round houses of
clay, modern.py today's buildings, water.py the pits, the rivers and the lake, ways.py the paths and roads, trees.py the woods.
"""

from __future__ import annotations

from pathlib import Path

import shapely

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.alexandria import waters
from atlas.derivations.city import ground, landmarks, place, terrain
from atlas.derivations.city.buildings import write
from atlas.derivations.great_zimbabwe import fabric, modern, stones, trees, water, ways
from atlas.importers import copernicus_dem, osm_zimbabwe
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_zimbabwe.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID)
# Houses from before this year pave the ground from their first year to their last. What came later grew into today's villages.
LATER = 1890
# The codes of the older cover start before the first farmers and have steps of 8 years, to reach today.
OLD_YEARS = (290, 8)

METHOD = (
    "The stone walls follow a laser survey of the site published in 2022, traced from its figure, with heights from R. N. Hall's "
    "measurements of 1902 to 1904. The Conical Tower and other landmarks are drawn from published sizes as simple solids. The settled ground of "
    "each period follows the maps of a study of 2017. Its round houses of clay under thatch are laid out by rule, as many in each century as "
    "the remains suggest, and so are the homesteads, cattle pens and footpaths of the country around. The pits that held water are those of the survey of "
    "2022. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that programs of Google and Microsoft "
    "drew from pictures from above. The lake is OpenStreetMap's, and the rivers that it drowned are drawn by hand. The ground is Copernicus's "
    "model of the surface at 30 metres, smoothed of trees and roofs."
)
UNCERTAINTY = (
    "Nearly all houses are estimates. Only the walls, some floors of clay and the extent of the remains are known, so no single house before "
    "our time is evidence of a house in that place. How many people lived here is debated, between about 1,100 and 20,000; the picture follows a "
    "study of 2017 that finds fewer than 10,000. The stone walls are placed to about 3 metres, and which of them stood in which "
    "decade, how high they were and when they fell are estimates within the centuries that archaeologists give. The homesteads, paths and woods of the "
    "countryside are laid out by chance. The rivers under the lake are drawn roughly, and there the ground is shown as level as "
    "the lake. Hardly any building of today has a known year, so most years are drawn by chance between about 1950 and 2024."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings (CC BY 4.0) and Microsoft; walls "
    "and pits after Pikirayi et al. 2022, Anthropocene 40, 100357 (CC BY 4.0), changed; settled areas after Chirikure et al. 2017, PLoS ONE 12, e0178335 (CC BY 4.0), "
    "changed; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved"
)


def great_zimbabwe(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.GREAT_ZIMBABWE):
        return [_great_zimbabwe(record, data_dir, data_dir / "web" / release)]


def _great_zimbabwe(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_zimbabwe.SOURCE_ID, osm_zimbabwe.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, _, fields = city.land(features)
    wet = water.ages(geography, inland)
    lake = max(shapely.get_parts(wet.today), key=lambda p: p.area)
    every_water = shapely.union_all([wet.today, *(shape for _, shape in wet.ages)])
    heights = terrain.bare(ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID)), shapely.Polygon())
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    shores = waters.write(folder, wet, ([wet.today], [], fields))

    walls = stones.lines(geography, place.content("walls"), heights)
    strips = stones.strips(walls)
    settled = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    homes, pens, places = fabric.homesteads(geography, every_water, settled, heights)
    towns = fabric.towns(geography, shapely.union_all([shape for shape, _, _ in strips]), heights)
    site = place.area(geography["site"])
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, shapely.union_all([place.area(r) for r in geography["ruins"]]))
    standing = landmarks.cleared(modern.buildings(rows, geography), [*taken, *strips])
    before = landmarks.cleared([*towns, *homes, *fabric.before(standing, site)], [*taken, *strips])
    dry = waters.Wet(wet)
    houses = [*waters.on_land(standing, dry), *waters.on_land(landmarks.replaced(before, standing), dry)]
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)

    planted = trees.plant(geography, wet, houses + city.taken_land(taken), water.rivers(geography), shapely.union_all([shape for shape, _, _ in strips]))
    tiles = write(folder / "tiles", houses, planted, heights)
    paths = ways.footpaths(places, [place.spot(h) for h in geography["hubs"]], every_water)
    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": shores, "tiles": tiles, "landmarks": marks, "lines": [*walls, *pens, *water.dam(geography, heights)],
        "ways": [*city.streets(geography["streets"], every_water), *paths, *ways.today(features, geography, lake)],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Great Zimbabwe", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(towns):,} of the old city), {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(walls)} stretches of wall, {len(pens)} pens, {len(tiles)} tiles")
    return product


STEPS = {"city": great_zimbabwe}
