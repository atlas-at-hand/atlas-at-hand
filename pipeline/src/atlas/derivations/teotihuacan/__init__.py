"""The city of Teotihuacan in Mexico, from the farming villages of its valley in 600 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the grid of the city, the villages and towns through time and the lake are written by hand in
content/teotihuacan. fabric.py lays out the compounds on the grid, water.py makes the rivers and the lake, modern.py gives today's
houses their years, and trees.py plants. The villages of every age build as Mexico City's do (mexico_city/fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.prepared import prep

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
from atlas.derivations.cairo.river import relief as without_mounds
from atlas.derivations.city import fields as city_fields
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import modern as hanoi
from atlas.derivations.hanoi.fabric import settled
from atlas.derivations.hue.plain import plain
from atlas.derivations.hue.water import ages
from atlas.derivations.mexico_city.fabric import villages
from atlas.derivations.teotihuacan import fabric, water
from atlas.derivations.teotihuacan.modern import dated
from atlas.derivations.teotihuacan.trees import plant
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_mexico
from atlas.sources import SourceRecord, get_source

BUILDINGS = "overture-teotihuacan-2026"
INPUTS = (osm_mexico.SOURCE_ID, BUILDINGS, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later grew into today's towns.
LATER = 1890
OLD_YEARS = (-610, 10)
# From this year on earth roads run along today's main roads. Wide roads that came since NEW_ROADS had none before them.
PATHS_FROM, NEW_ROADS = 1560, 1985
# When the railways got their second track is not known here, so this year is a guess. A line so near a longer one for most of its length is one.
SECOND_TRACK, BESIDE = 1950, 30.0
# The ancient city's own ground: nothing of its houses stands on what it kept open, in any of its ages.
ANCIENT = 700
# The highest fields of the floor of the valley, in metres above the sea.
HIGHEST_FIELDS = 2420.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, the rest is "
    "a plain reconstruction. The places of the pyramids, platforms and excavated compounds follow OpenStreetMap. The rest of the ancient city is "
    "laid out by rule on its known grid, 15.5 degrees east of north: about 2,000 walled compounds in squares of 61 metres with alleys between them. "
    "How far they reached and how thickly they stood is read by eye from the overview map in Sugiyama and others (2021), PLOS ONE 16(9): e0257550, "
    "CC BY 4.0. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that Google's and Microsoft's programs "
    "drew from satellite pictures. They take their height from the mean of their hectare, as satellites measured it in 2018, and their year from the "
    "growth of the built-up ground since 1975, or from hand-drawn outlines of the older towns. Low houses close together are joined into blocks."
)
UNCERTAINTY = (
    "Dates of Teotihuacan are uncertain by 50 to 100 years, and scholars disagree about most of them. No single compound is evidence of a house in "
    "that place, except the excavated ones among the landmarks. The share of the compounds standing in each year is an estimate from numbers of "
    "people that differ between scholars. Heights of temples, the colours of walls and the houses before the compounds are guesses. The villages "
    "before and after the city, their number, size and shape are estimates, though people live at most of these places today. The rivers are drawn "
    "wider than they are, and were often dry. Their bed before the city led them into its grid, the shore of Lake Texcoco and the woods are drawn "
    "roughly. Today's fields are taken to cover the level ground outside the towns and the ruins. The years and heights "
    "of most houses of today are estimates. All railways are drawn from 1866, the year of the first, and their second track from 1950, which is a "
    "guess. The ground is today's, estimated from a model of roofs, with the pyramids taken away, and can be wrong by a few metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google and Microsoft; heights "
    "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
    "European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def teotihuacan(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.TEOTIHUACAN):
        return [_teotihuacan(record, data_dir, data_dir / "web" / release)]


def paths(roads: list[dict]) -> list[dict]:
    """Earth roads along today's main roads until those were built, so that no village lies without a way to it."""
    return [{**r, "from": PATHS_FROM, "to": r["from"], "width": min(r["width"], 4), "surface": "earth"} for r in roads
            if r["surface"] != "rail" and PATHS_FROM < r["from"] < NEW_ROADS]


def single_track(roads: list[dict]) -> list[dict]:
    """The railways with one track until SECOND_TRACK. Short links between tracks stay, since they close the gaps in the first one."""
    lines = {i: shapely.LineString(r["points"]) for i, r in enumerate(roads) if r["surface"] == "rail"}
    first, second = shapely.Polygon(), set()
    for i, line in sorted(lines.items(), key=lambda item: -item[1].length):
        if line.length > 50 and line.intersection(first).length > line.length / 2:
            second.add(i)
        else:
            first = first.union(line.buffer(BESIDE))
    return [{**r, "from": max(r["from"], SECOND_TRACK)} if i in second else r for i, r in enumerate(roads)]


def mounds(entries: list[dict], features: list, surface: ground.Ground) -> shapely.Geometry:
    """The ground under the pyramids and platforms, which the model of heights holds as hills."""
    old = [e for e in entries if e["shape"]["kind"] in ("talud", "teocalli")]
    _, land, _ = landmarks.landmarks(old, features, surface)
    # Platforms side by side are taken away as one, with the narrow ground between them.
    return shapely.union_all([shape for shape, *_ in land]).buffer(45, join_style="mitre").buffer(-25, join_style="mitre")


def _teotihuacan(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    rivers, whole = water.today(features, inland, geography)
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(whole)) if part.area > 300]
    # The rivers' beds are a few metres wide, so the ground stays as it is under them.
    heights = without_mounds(surface, terrain.bare(surface, shapely.Polygon()), shapely.Polygon(), mounds(entries, features, surface))

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, rivers)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    rows = hanoi.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, BUILDINGS)
    standing = hanoi.buildings(rows, data_dir, geography, [*taken, *squares, *strips], dated=dated(geography))

    made = water.made(geography, features, whole)
    waters = ages(whole, made, [])
    earlier = shores.write(folder, waters)
    dry = Dry(waters)
    # Houses stand on ground that was water once, or will be, only in the years when it is land.
    wet = [(c.shape.buffer(3), c.start, c.end) for c in made if c.wet] + [(c.shape.buffer(3), c.end, place.NOW) for c in made if not c.wet]
    always = whole.difference(shapely.union_all([c.shape.buffer(1) for c in made if not c.wet])).buffer(4)
    ways = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    kept = [shape for shape, start, _ in [*taken, *squares] if start < ANCIENT]
    # The city's compounds make room for its canals too, whose beds were fields before them.
    compounds = fabric.city(geography, shapely.union_all([whole.buffer(4), ways, *kept]))
    before = landmarks.cleared([*compounds, *villages(geography, dry, shapely.union_all([always, ways]))], [*taken, *squares, *strips, *wet])
    before = settled(before, standing, np.random.default_rng(1975))
    houses = [*standing, *landmarks.replaced(before, standing)]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS, gaps=7)
    level = plain(heights, whole, highest=HIGHEST_FIELDS)
    # Today's map marks few of the valley's fields. Most of its level ground outside the towns and the ruins is one.
    today_farmed = shapely.union_all([level, *fields]).difference(shapely.union_all([place.area(geography["site"]), *(s for s, _ in green)]))
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], place.polygons(today_farmed))
    farmed = city_fields.write(folder, geography, [level], reach=1_700)

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    old_towns = shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]])
    # The railway from Mexico City reached the valley in 1866, and the motorway to the pyramids came with the great dig of the 1960s.
    roads = single_track(today.ways(features, prep(old_towns), cKDTree(middles), starts, rail_from=1866, old_from=LATER, motorways_from=1964,
                                    water=rivers.buffer(-3), tolerance=1.5))
    planted = plant(green, geography, dry, shapely.union_all([whole, *(c.shape for c in made if c.wet and c.end > ANCIENT)]), rivers, heights, houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "sea": False, "fields": farmed, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*city.streets(geography["streets"], whole), *paths(roads), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Teotihuacan", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {sum(b.kind == 'teotihuacano' for b in houses):,} compounds, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": teotihuacan}
