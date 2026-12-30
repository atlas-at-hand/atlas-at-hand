"""The city of Osaka from the bay of Kawachi in 4000 BCE to today, for the map close up (atlas/derivations/city).

The landmarks, the shores, the canals, the edge of the town and the fires are written by hand in content/osaka. The
water through time is in waters.py. Today's buildings with their years, and the houses before them, follow the rules of
Tokyo (tokyo/modern.py and tokyo/fabric.py), and the great tombs those of Nara.
"""

from __future__ import annotations

import gc
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import _along_names
from atlas.derivations.nara import _tombs
from atlas.derivations.osaka import trees, waters
from atlas.derivations.paris.fabric import until
from atlas.derivations.tokyo import _spread_out, early, fabric, modern
from atlas.derivations.tokyo import waters as tokyo_waters
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_kansai, plateau_osaka
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_kansai.SOURCE_ID, plateau_osaka.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Naniwa", "until": 1496}]
# Houses from before this year are the low ones of the ports, the capitals and the town of Hongan-ji, and later ones the
# city that Toyotomi Hideyoshi began.
LATER = 1583
# Ground higher than this many metres lies at its own height while it is water: the moats of the castle and the tombs.
SEA_BELOW = 6
# The middle of the old town, the metres around it within which the houses before today's are laid out one by one, and
# other places with the metres around them: Shitenno-ji and Shinsekai, Sumiyoshi, Hirano, Sakai, Ikaino, and the first mills.
MIDDLE, CORE = (300.0, 3000.0), 2900.0
AROUND = [((34.6540, 135.5100), 1150.0), ((34.6120, 135.4965), 480.0), ((34.6255, 135.5535), 520.0), ((34.5780, 135.4755), 1250.0),
          ((34.6615, 135.5345), 520.0), ((34.6555, 135.4745), 520.0)]
# The year each railway was opened, by a word in its name in OpenStreetMap, and the year of the others.
RAILWAYS = (("新幹線", 1964), ("おおさか東線", 2008), ("東海道", 1874), ("大阪環状", 1898), ("関西本線", 1889), ("大和路", 1889), ("阪和", 1929), ("片町", 1895),
            ("桜島", 1898), ("南海本線", 1885), ("高野", 1898), ("阪堺", 1911), ("上町", 1900), ("阪神", 1905), ("阪急", 1910), ("京阪", 1910), ("近鉄", 1914), ("御堂筋", 1964),
            ("中央線", 1961), ("ポートタウン", 1981), ("福知山", 1893))
RAILWAY = 1932

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is known, the rest is a "
    "plain reconstruction. Today's buildings in the cities of Osaka and Sakai have their outlines and measured heights from PLATEAU, and beyond them from "
    "OpenStreetMap with the mean height of their hectare from satellites. Their years are estimates by rule from their kind and height, never before the "
    "ground was land or built up and never before 1946 where the raids of 1945 burned. More than 3.8 km from the middle of the old town, low houses close "
    "together are drawn as one block. Houses before today's are laid out by rule within about 2.9 km of the middle of the old town and around Shitennō-ji, "
    "Sumiyoshi, Hirano, Sakai, Ikaino and the first mills: rows of shops along today's streets, with tenements in the yards behind. Farther out, low blocks of wooden houses stand "
    "where today's houses stand until those replace them. All of them start in the year the town reached a place, which is drawn by hand for seventeen dates. "
    "The sieges and fires of 1576, 1615, 1724, 1837, 1909, 1912 and 1945 end the houses in their areas, and others go up a few years later. The shore of the bay "
    "in 4000 BCE follows today's ground at eight metres. The later shores, the lake, the rivers, the canals and the land won from the sea are drawn by hand."
)
UNCERTAINTY = (
    "No single house before today's is evidence of a house in that place: their sizes, looks and years are estimates, and the edges of the town and of the "
    "burned areas can be wrong by several hundred metres. The shores before 1700 are drawn after descriptions and can be wrong by a kilometre, most of all "
    "north of the castle and around the lake of Kawachi, whose size at each date scholars reconstruct in different ways. The islands at the river's mouth are "
    "placed by guess. The ground is today's, estimated from a model of roofs, so the rivers have not yet laid down their mud in the pictures of old times, and it "
    "can be wrong by several metres; parts of the west have sunk by more than two metres since 1900, which the map does not show. The first castle lies buried under "
    "the second and its moats ran on other lines; here both castles stand on the same hill inside the same moats. The houses of the capital Naniwa, of the villages and of the ports before 1583 are placed and "
    "counted by guess. The years of today's buildings are guesses that can be wrong by decades."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings of Osaka and Sakai: PLATEAU (Ministry of Land, Infrastructure, Transport and Tourism, Osaka City and "
    "Sakai City), as converted by Pacific Spatial Solutions (Flateau, CC BY 4.0), edited; heights produced using Copernicus WorldDEM-30 © DLR "
    "e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; "
    "GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def osaka(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    # Millions of outlines stay in memory to the end, so Python's collector is off as for Tokyo.
    collecting = gc.isenabled()
    gc.disable()
    try:
        with place.visit(place.OSAKA):
            return [_osaka(record, data_dir, data_dir / "web" / release)]
    finally:
        gc.unfreeze()
        if collecting:
            gc.enable()


def _osaka(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_kansai.SOURCE_ID, osm_kansai.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["streets"] = _along_names(geography["streets"], features)
    geography["fills"] = waters.fills(geography)
    inland, green, fields = city.land(features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    heights = terrain.bare(surface, shapely.union_all(inland))
    _, water = tokyo_waters.today(features, inland, heights)
    heights = terrain.bare(surface, water)
    geography["walls"] += waters.walls(heights, surface, geography, features)
    heights = waters.raised(heights, surface, water)
    water_ages = waters.waters(features, geography, water, heights)
    # The water of each age is written while the rest goes on.
    earlier = tokyo_waters.write(folder, water_ages)
    early.paddies(entries, heights, water_ages.before(0))

    # The model of the surface holds the mounds of the great tombs, which the solids draw.
    heights = ground.levelled(heights, _tombs(entries, heights), margin=40)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    # Until the first castle the ridge had no moats, and what stood there before stands on that ground.
    before = waters.filled(heights, waters.moats(features, geography))
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    old_marks, *_ = landmarks.landmarks(entries, features, before)
    marks = [old if old["phases"][-1]["to"] <= LATER else mark for mark, old in zip(marks, old_marks, strict=True)]
    marks, small = _named(marks, entries)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in [*geography["squares"], *geography["gardens"]]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    ground.write_heights(folder / "ground-before.webp", before.all)
    ground.write_heights(folder / "inner-before.webp", before.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = Growth(geography["growth"], np.random.default_rng(LATER), before=80)
    fires = fabric.Fires(geography["burned"])
    fills = [(made, shape.difference(water)) for made, shape in tokyo_waters.won(geography)]
    context = modern.Context(growth, fills, fires.burned(1945))
    found = modern.rows(data_dir, features, plateau_osaka.SOURCE_ID)
    standing = modern.buildings(found, data_dir, context, modern.worship(features), [*taken, *squares], MIDDLE)

    # The houses before today's, inside the core. Some parks of today were town until a year.
    late = [(place.year(p["from"]), shapely.union_all([place.plane(f.shape).buffer(1) for f in features if f.id == p["osm"]])) for p in geography["late_parks"]]
    middle = fabric.core(MIDDLE, CORE, AROUND)
    parks = shapely.union_all([s for s, _ in green if s.area > 12_000]).difference(shapely.union_all([s for _, s in late]))
    closed = shapely.union_all([*(place.area(c) for c in geography["closed"]), parks, water])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1800 for a in g.get("areas", [])])
    chonin = shapely.union_all([place.area(a) for a in geography["chonin"]]).intersection(middle)
    holy = shapely.union_all([place.area(a) for a in geography["temples"]])
    town_ground = fabric.streets(features, middle)
    warriors = town.intersection(middle).difference(shapely.union_all([chonin, holy]))
    made = fabric.lay_out(
        growth, fires,
        shops=fabric.blocks(chonin.difference(shapely.union_all([holy, town_ground])), closed),
        estates=place.polygons(warriors.difference(shapely.union_all([closed, town_ground]))),
        wooden=fabric.blocks(middle.difference(shapely.union_all([chonin, holy])).difference(town_ground), closed),
        older=fabric.before_blocks(standing, middle),
    )
    outer = made["older"]
    standing = fabric.after_older(standing, outer)
    halls = fabric.temples(geography["temples"], growth, fires)
    old = landmarks.cleared([*made["shops"], *made["estates"], *halls, *made["wooden"]], [*taken, *squares, *strips])
    shapely.prepare(middle)
    old = until(old, [b for b in standing if shapely.intersects(middle, b.shape)], late)
    old, outer = fabric.medieval(old, LATER), fabric.medieval(outer, LATER)
    farms = fabric.villages([*geography["villages"], *geography["early"]], water.buffer(5))
    farms = landmarks.replaced(landmarks.cleared(farms, [*taken, *strips]), [*old, *outer, *standing])
    # Nothing stands in the water of its time.
    houses = tokyo_waters.on_land(water_ages, [*standing, *old, *outer, *farms])
    ground.write_cover(folder / "cover.webp", _spread_out(houses), squares[:len(geography["squares"])], later=LATER)
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)

    roads = _ways(features, standing, water)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1937) + 3) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 7000]
    planted = tokyo_waters.trees_on_land(water_ages, trees.plant(green, late, avenues, water.simplify(1.0), houses + city.taken_land(taken)))
    tiles = write(folder / "tiles", houses, planted, heights, earlier=(LATER, before))

    parts = {
        "names": NAMES, "sea": True, "sea_below": SEA_BELOW, "shores": earlier(),
        "ground_before": {"until": LATER, "path": f"{record.id}/ground-before.webp", "inner": f"{record.id}/inner-before.webp"},
        "tiles": tiles, "landmarks": marks, "minor": small, "lines": lines, "ways": [*city.streets(geography["streets"], water), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Osaka", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} older inside the core, {len(outer):,} older outside it, {len(farms):,} farms), "
          f"{len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


def _named(marks: list[dict], entries: list[dict]) -> tuple[list[dict], list[dict]]:
    """The landmarks with a name on the map, and the buildings beside them that are only drawn."""
    minor = {e["id"] for e in entries if e.get("minor")}
    drawn = ("at", "turn", "shape", "phases")
    return [m for m in marks if m["id"] not in minor], [{key: m[key] for key in drawn} for m in marks if m["id"] in minor]


def _ways(features: list, standing: list, water) -> list[dict]:
    """Today's roads, with the lesser ones only where the map comes close, and each railway from the year it was opened."""
    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    built, none, dry = cKDTree(middles), shapely.prepared.prep(shapely.Polygon()), water.buffer(-3)
    groups: dict[int, list] = {}
    for f in features:
        if f.tags.get("railway") == "rail":
            name = f.tags.get("name", "")
            groups.setdefault(next((year for word, year in RAILWAYS if word in name), RAILWAY), []).append(f)
        elif "highway" in f.tags or "railway" in f.tags:
            groups.setdefault(0, []).append(f)
    out = []
    for year, group in groups.items():
        out += today.ways(group, none, built, starts, rail_from=year or RAILWAY, old_from=1900, motorways_from=1964, water=dry, tolerance=2.0)
    roads = []
    for r in out:
        away = np.hypot(r["points"][0][0] - MIDDLE[0], r["points"][0][1] - MIDDLE[1])
        if r["width"] == 8.5 and away > modern.FAR:
            continue
        if away > modern.FAR and len(r["points"]) > 2:
            r["points"] = [[round(x, 1), round(y, 1)] for x, y in shapely.LineString(r["points"]).simplify(5.0).coords]
        roads.append(r)
    return roads


STEPS = {"city": osaka}
