"""El Tajín in the hills of northern Veracruz, from the first villages between its two streams to the ruins, Papantla and the oil town of
Poza Rica today, for the map close up (atlas/derivations/city).

The buildings with their dates and sizes, the levels of the plazas, the streams, the hills with homes and the towns are
written by hand in content/el_tajin. The bare ground is in relief.py, the homes of the city and its land and the old towns in
fabric.py, and today's roads in modern.py. The forest is Tikal's, and the pastures and today's houses are Palenque's.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.angkor import waters
from atlas.derivations.chichen_itza.fabric import hamlets
from atlas.derivations.city import ground, landmarks, place, shores
from atlas.derivations.city.buildings import write
from atlas.derivations.el_tajin import fabric, modern, relief
from atlas.derivations.hanoi import modern as hanoi
from atlas.derivations.palenque import modern as houses_of_today
from atlas.derivations.palenque import trees
from atlas.derivations.tikal import _floors, _looks, _middle
from atlas.derivations.tikal import trees as forest
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, inegi_ground, osm_mexico
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_mexico.SOURCE_ID, modern.SOURCE_ID, inegi_ground.EL_TAJIN, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses before this year pave the ground from their first year to their last. What came later grew into the towns of today.
LATER = 1500
# The codes of the older cover start before the city's first year and have steps of 8 years, so that they reach into the 20th century.
OLD_YEARS = (-112, 8)
NAMES = [{"name": "El Tajín", "until": 1500}]
# The plaza around which the forest was cut first.
PLAZA = "Plaza of the Pyramid of the Niches"
# The wood that OpenStreetMap draws around the ruins, which was not cleared for pasture.
WOOD = "w333655062"
# How high the trees of the forest stand, in metres: lower than in the rainforests farther south-east.
TREES = (12.0, 24.0)
# The side of the squares into which streets are cut, in metres (`_pieces`).
PIECE = 60.0

METHOD = (
    "The pyramids, ball courts, plazas and palaces are drawn from their published sizes and dates as simple solids: tiers that slope and then stand upright "
    "with rows of niches, frets and cornices that lean outwards, stairs between balustrades, and the halls of Tajín Chico under flat roofs of concrete. Their "
    "outlines are OpenStreetMap's where it has them. They are red, blue or white while the city lives, grown over with trees after it, and bare stone "
    "once archaeologists have cleared them. The ground is the bare ground of Mexico's institute of statistics and geography, measured every 5 metres, "
    "and beyond its charts Copernicus's model of the surface, lowered under woods and houses. Plazas and terraces are set level by hand. The streams follow the lowest ground. The "
    "homes of the people are laid out by rule on the slopes and low hills beyond the streams, one to three houses around a yard. "
    "The forest is cut as the city grows, comes back after it, and makes way for pastures and groves in the 20th century. Today's houses are the outlines of Overture Maps, with years "
    "from the growth of the built-up ground since 1975."
)
UNCERTAINTY = (
    "No single house is evidence of a house in that place. Estimates of the city's people range from 15,000 to 30,000, and the drawn homes "
    "would hold about as many as the lowest. When the great buildings were raised is disputed by a century or more, and who built them is not known. "
    "The colours are reconstructions from traces of red, blue, black and white. The upper parts of all temples are guesses, and so are the courses of the streams between the "
    "buildings, the paths, the stalls of the market, the southern quarter and how much of the forest was cut. The ground is the same in every year. "
    "The size of Papantla before 1950, of the oil camp and of the villages, the years in which the land was cleared, and "
    "the years of most houses of today and their one to three storeys are estimates. Today's main roads are drawn as ways of earth from 1935."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); ground INEGI, Modelo Digital de Elevación de Alta Resolución tipo terreno, 1:10,000; buildings Overture Maps Foundation (ODbL), with data from "
    "OpenStreetMap, Google Open Buildings (CC BY 4.0) and Microsoft ML Buildings (ODbL); heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
    "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and "
    "GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def el_tajin(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.EL_TAJIN):
        return [_el_tajin(record, data_dir, data_dir / "web" / release)]


def _el_tajin(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_mexico.SOURCE_ID, osm_mexico.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    inland, green, _ = city.land(features)
    # Streams are a few metres wide here and are drawn by hand with the ways (`streets`), so the map's own are left out.
    water = waters.waters([f for f in features if f.tags.get("waterway") not in ("stream", "canal")], geography, inland, [])
    every_water = shapely.union_all([water.today, *(shape for _, shape in water.ages)])
    plazas = [(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography["plazas"]]
    trodden, early = ([(place.area(p["area"]), place.year(p["from"]), place.year(p["to"])) for p in geography[name]] for name in ("trodden", "early"))
    clearings = [(place.area(c["area"]), place.year(c["from"]), place.NOW) for c in geography["open"]]
    hand = [(place.line(s["points"]).buffer(s["width"] / 2 + (2.5 if s["surface"] == "water" else 1.5)), place.year(s["from"]), place.year(s["to"])) for s in geography["streets"]]

    heights = relief.levelled(relief.bare(data_dir), geography["levels"])
    *_, floors = landmarks.landmarks(entries, features, heights)
    level = shapely.union_all([place.area(entry["area"]) for entry in geography["levels"]])
    heights = ground.levelled(heights, [(shape, at) for shape, at in floors if not shape.centroid.within(level)], margin=4.0)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    earlier = shores.write(folder, water)
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines({**geography, "walls": [*geography["walls"], *_floors(geography)]}, features, heights, water.today)
    for line, entry in zip(lines, geography["walls"], strict=False):
        # A retaining wall ends level with the terrace behind it.
        line["points"] = [[x, y, low, entry["top"]] for x, y, low, _ in line["points"]]

    ruins = [shape for (shape, _, end), look in zip(taken, _looks(marks)[0], strict=True) if look == "ruin"]
    rows = houses_of_today.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, ruins, modern.SOURCE_ID)
    standing = hanoi.buildings(rows, data_dir, geography, [t for t in taken if t[2] == place.NOW], dated=houses_of_today.dated(geography))
    streams = shapely.union_all([s for (s, *_), entry in zip(hand, geography["streets"], strict=True) if entry["surface"] == "water"])
    ancient = shapely.union_all([every_water.buffer(6), *(s for s, *_ in plazas), *(s for s, start, _ in hand if start < LATER), *(s for s, start, _ in taken if start < LATER), level])
    old, lived = fabric.hills(geography["hills"], heights, ancient)
    # The first village stood where the great buildings came later, so only what is as old as it stands in its way.
    village, yards = fabric.hills(geography["first"], heights, shapely.union_all([streams, *(s for s, start, _ in taken if start < 590)]))
    around, farms = fabric.rural(geography, heights, ancient, lived)

    starts = np.array([b.start for b in standing])
    middles = cKDTree(np.array([b.shape.centroid.coords[0] for b in standing]))
    roads = modern.roads(features, geography, middles, starts, water.today)
    narrow = [(shapely.LineString(r["points"]).buffer(r["width"] / 2 + 2), r["from"], r["to"]) for r in roads]
    built = shapely.union_all([every_water.buffer(6), *(s for s, *_ in narrow)])
    later = [t for t in taken if t[1] > LATER]
    towns = [*fabric.towns(geography, built), *hamlets(geography["villages"], built)]
    houses = [*standing, *landmarks.replaced([*old, *village, *landmarks.cleared([*around, *towns], later)], standing)]
    ground.write_cover(folder / "cover.webp", houses, [*plazas, *trodden], later=LATER, old_years=OLD_YEARS)

    wood = shapely.union_all([place.plane(f.shape) for f in features if f.id == WOOD])
    cleared = trees.pastures(geography, heights, shapely.union_all([wood, *(s.buffer(30) for s, _ in green)]))
    pasture = shapely.union_all([s for s, *_ in cleared])
    kept = shapely.union_all([shape for shape, *_ in clearings])
    ground.write_land(folder / "land.webp", [water.today], [window.difference(pasture.union(kept))], place.polygons(pasture))

    grown = [t for t, look in zip(taken, _looks(marks)[0], strict=True) if look != "grass"]
    middle = _middle(geography, PLAZA)
    stands = forest.forest(geography, np.ones((650, 650)), houses, [*grown, *early, *plazas, *trodden, *hand, *clearings, *narrow, *cleared], every_water, [], ridges=TREES, middle=middle)
    single = trees.scattered(cleared, houses + city.taken_land([*taken, *plazas, *_pieces([*hand, *narrow])]), every_water.union(streams), [*lived, *yards, *farms])
    tiles = write(folder / "tiles", houses, single, heights, stands)

    parts = {
        "names": NAMES, "sea": False, "old_years": OLD_YEARS, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], every=4), *modern.paths(features, middle), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="El Tajín", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today, {len(old):,} of the city in {len(lived):,} homes, {len(around):,} around it, {len(towns):,} of towns), {len(single):,} trees, "
          f"{len(stands):,} stands, {len(marks)} landmarks, {len(roads)} roads, {len(tiles)} tiles")
    return product


def _pieces(strips: list[tuple]) -> list[tuple]:
    """Streets and streams cut along a grid, since a tree keeps out of the whole rectangle around each shape."""
    at = np.arange(-place.HALF, place.HALF, PIECE)
    west, south = (v.ravel() for v in np.meshgrid(at, at))
    cells = shapely.box(west, south, west + PIECE, south + PIECE)
    tree = shapely.STRtree(cells)
    return [(shape.intersection(cells[i]), start, end) for shape, start, end in strips for i in tree.query(shape, predicate="intersects")]


STEPS = {"city": el_tajin}
