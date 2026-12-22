"""Palenque, the Maya city of Lakamha' at the foot of the mountains of Chiapas, from the first villages by its streams to the town, the park
and the railway of today, for the map close up (atlas/derivations/city).

The buildings' dates and sizes, the plazas, the streams and the groups of houses are written by hand in content/palenque. The
ground under the forest is in relief.py, the houses of the city and of the old town in fabric.py, the forest and the pastures in
trees.py, and today's houses in modern.py. The code follows Tikal's (derivations/tikal) and uses its parts.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import waters
from atlas.derivations.city import ground, landmarks, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.hanoi import modern as hanoi
from atlas.derivations.palenque import fabric, modern, relief, trees
from atlas.derivations.tikal import _floors, _looks, _middle
from atlas.derivations.tikal import trees as forest
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_mexico
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into the town of today.
LATER = 1500
# The codes of the older cover start before the city's first year and have steps of 8 years, so that they reach into the 18th century.
OLD_YEARS = (-240, 8)
# The city's name in its own inscriptions, and the Spanish one, which its ruins took from the town.
NAMES = [{"name": "Lakamha'", "until": 1000}]
# Paths between the ruins, the first roads that the map of today shows, drawn as earth until they were paved, and the railways.
PATHS, OLD_ROADS, PAVED, RAILWAY, TREN_MAYA = 1957, 1821, 1965, 1950, 2023
# The town's streets of today, by kind: their width in metres. Those of the oldest part are as old as the town.
STREETS = {"residential": 5.5, "unclassified": 5.0, "living_street": 4.5}
# A mound at least this high stands bare of trees even under the forest.
BARE = 1e9

METHOD = (
    "Temples, palaces and houses of nobles are drawn from their published sizes and dates as simple solids: stepped pyramids with broad "
    "temples of thin walls, several doors, sloping mansard roofs and pierced combs, the long galleries of the Palace on its platform with its tower, "
    "and the vaulted channels of the streams. The places of the ruins in the centre are OpenStreetMap's, and those of the others follow the words of "
    "the Palenque Mapping Project. They are red over stucco while the city lives, grey or green under the forest after it, and bare limestone once "
    "archaeologists have cleared them. The ground is Copernicus's model of the surface, lowered by 14 metres where the forest of the national park "
    "stands, with the plazas set level by hand. The houses of the people are laid out by rule, as many in each group as the survey counted, two to five "
    "around a court, and lived in by as large a share as the city's growth suggests. The forest is cut as the city grows, comes back "
    "after it, and makes way for pastures in the 20th century. Today's houses are the outlines of Overture Maps, with years from the growth of the built-up "
    "ground since 1975, and more storeys where satellites saw higher quarters."
)
UNCERTAINTY = (
    "No single house outside the excavated groups is evidence of a house in that place. The map of the survey is not free to copy, so the groups in the west "
    "and the east can lie a hundred metres from their place, and the temples drawn in them are guesses in size, shape and year. How many people lived here "
    "is debated, from about 4,000 to 8,000. The courses of most streams, all paths of the city, how much of the forest it cut and the "
    "few houses before the 5th century are estimates. Many buildings have no known year, and their texts say so. The painted colours are "
    "reconstructions from traces of red, blue and yellow. The ground under the trees can be wrong by ten metres, and it is the same in every year. "
    "The hamlets after the city, the size of the town before 1970, its first church, the farms, the years in which the plain was cleared, "
    "and the years of most houses of today and their one to three storeys are estimates. Today's main roads are drawn as ways of earth from 1821, the year of the first "
    "known one, and all railway tracks of the old line from 1950, the year it was finished."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap, Google Open Buildings "
    "(CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def palenque(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.PALENQUE):
        return [_palenque(record, data_dir, data_dir / "web" / release)]


def _palenque(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    inland, green, _ = city.land(features)
    # The Otulum of the map is a few metres wide and is drawn with the other streams of the shelf (`streets`).
    water = waters.waters([f for f in features if f.tags.get("name") != "Otulum"], geography, inland, [])
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    plazas = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["plazas"]]
    clearings = [(place.area(c["area"]), place.year(c["from"]), place.year(c.get("to", "now"))) for c in geography["open"]]
    hand = [(place.line(s["points"]).buffer(s["width"] / 2 + (2.5 if s["surface"] == "water" else 1.5)), place.year(s["from"]), place.year(s["to"])) for s in geography["streets"]]

    kept = shapely.union_all([shape for shape, _, end in clearings if end == place.NOW])
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    park = shapely.union_all([shape for shape, _ in green if shape.area > 5e6])
    heights = relief.bare(surface, shapely.union_all([shape for shape, _ in green]), kept)
    heights = relief.levelled(heights, geography["levels"], geography["zero"], _middle(geography, "Great Plaza"))
    *_, floors = landmarks.landmarks(entries, features, heights)
    level = shapely.union_all([place.area(entry["area"]) for entry in geography["levels"]])
    heights = ground.levelled(heights, [(shape, at) for shape, at in floors if not shape.centroid.within(level)], margin=4.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors(geography)]}, features, heights, water.today)

    ruins = [shape for (shape, _, end), look in zip(taken, _looks(marks)[0], strict=True) if look == "ruin"]
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, ruins)
    standing = hanoi.buildings(rows, data_dir, geography, [t for t in taken if t[2] == place.NOW], dated=modern.dated(geography))
    streams = shapely.union_all([s for (s, *_), entry in zip(hand, geography["streets"], strict=True) if entry["surface"] == "water"])
    ancient = shapely.union_all([every_water.buffer(6), *(s for s, *_ in plazas), *(s for s, start, _ in hand if start < LATER), *(s for s, start, _ in taken if start < LATER)])
    old, lived = fabric.houses(geography, heights, ancient)

    starts = np.array([b.start for b in standing])
    middles = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    roads = _roads(features, geography, middles, starts, water.today)
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 2), r["from"], r["to"]) for r in roads]
    town = fabric.town(geography, shapely.union_all([every_water.buffer(6), *(s for s, *_ in narrow)]))
    houses = [*standing, *landmarks.replaced([*old, *landmarks.cleared(town, [t for t in taken if t[1] > LATER])], standing)]
    ground.write_cover(folder / "cover.webp", houses, plazas, later=LATER, old_years=OLD_YEARS)

    cleared = trees.pastures(geography, heights, shapely.union_all([park, *(s.buffer(30) for s, _ in green)]))
    pasture = shapely.union_all([s for s, *_ in cleared])
    open_now = pasture.union(kept)
    ground.write_land(folder / "land.webp", [water.today], [window.difference(open_now)], place.polygons(pasture))

    grown = [t for t, look, high in zip(taken, *_looks(marks), strict=True) if look != "grass" or high >= BARE]
    stands = forest.forest(geography, np.ones((650, 650)), houses, [*grown, *plazas, *hand, *clearings, *narrow, *cleared], every_water, [], middle=_middle(geography, "Great Plaza"))
    single = trees.scattered(cleared, houses + city.taken_land([*taken, *plazas, *hand, *narrow]), every_water.union(streams), lived)
    tiles = write(folder / "tiles", houses, single, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every=20), *_paths(features), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Palenque", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today) in {len(lived):,} groups, {len(single):,} trees, {len(stands):,} stands, {len(marks)} landmarks, {len(roads)} roads, {len(tiles)} tiles")
    return product


def _roads(features: list[Feature], geography: dict, middles: cKDTree, starts: np.ndarray, water) -> list[dict]:
    """Today's roads and the town's streets with their years, of earth until they were paved, and the two railways."""
    old = place.area(geography["towns"][0]["area"])
    tren = [f for f in features if f.tags.get("railway") == "rail" and f.tags.get("name") == "Tren Maya"]
    others = [f for f in features if f.tags.get("name") != "Tren Maya" or f.tags.get("railway") != "rail"]
    nowhere = shapely.prepared.prep(shapely.Point(1e6, 1e6).buffer(1))
    kept = {"rail_from": RAILWAY, "old_from": OLD_ROADS, "motorways_from": 2000, "water": water.buffer(-3), "tolerance": 1.5, "earliest": PAVED}
    out = []
    for road in [*today.ways(others, nowhere, middles, starts, **kept), *today.ways(tren, nowhere, middles, starts, **{**kept, "rail_from": TREN_MAYA})]:
        out.append(road)
        # The roads between the towns were ways of earth before.
        if road["surface"] != "rail" and road["width"] > 9:
            out.append({**road, "from": OLD_ROADS, "to": road["from"], "width": 4, "surface": "earth"})
    seen: dict[tuple, list] = {}
    frame = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in STREETS or f.tags.get("tunnel"):
            continue
        line = place.plane(f.shape).intersection(frame)
        for piece in shapely.get_parts(line):
            if piece.geom_type != "LineString" or piece.length < 12:
                continue
            at = piece.interpolate(0.5, normalized=True)
            _, near = middles.query([at.x, at.y], k=12)
            year = max(int(np.quantile(starts[near], 0.2)) // 5 * 5, 1950)
            if old.contains(at):
                year = place.year(geography["towns"][0]["levels"][1][0])
            seen.setdefault((year, STREETS[f.tags["highway"]]), []).append(piece)
    for (year, width), pieces in sorted(seen.items()):
        for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))):
            points = np.round(np.array(piece.simplify(1.5).coords), 1).tolist()
            # Most streets of the town are paved some twenty years after their houses.
            paved = max(year + 20, 1985)
            town = np.hypot(*(np.array(piece.centroid.coords[0]) - place.spot(geography["towns"][0]["middle"]))) < 3500
            if town and paved < 2024:
                out += [{"from": year, "to": paved, "width": width, "surface": "earth", "points": points}, {"from": paved, "to": place.NOW, "width": width, "surface": "asphalt", "points": points}]
            else:
                out.append({"from": year, "to": place.NOW, "width": width, "surface": "earth", "points": points})
    return out


def _paths(features: list[Feature]) -> list[dict]:
    """The footpaths of today between the ruins, trodden since the excavations began."""
    out = []
    for f in features:
        if f.shape.geom_type != "LineString" or f.tags.get("highway") not in ("path", "footway", "track", "steps"):
            continue
        line = place.plane(f.shape)
        if np.hypot(*line.centroid.coords[0]) < 3500 and line.length > 30:
            out.append({"from": PATHS, "to": place.NOW, "width": 2.5, "surface": "earth", "points": np.round(np.array(line.simplify(1.5).coords), 1).tolist()})
    return out


STEPS = {"city": palenque}
