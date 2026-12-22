"""The city of Antioch, today's Antakya, from Antigonia of 307 BCE to the years after the earthquakes of 2023, for the map close up
(atlas/derivations/city).

The landmarks' dates and sizes, the walls, the river's lost arm and the quarters through time are written by hand in content/antioch. The river is in river.py,
the houses before ours in fabric.py, today's and those the earthquakes took in modern.py, and the trees in trees.py.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.antioch import fabric, modern, river, trees
from atlas.derivations.baghdad import mosques
from atlas.derivations.cairo import modern as cairo_modern
from atlas.derivations.cairo.fabric import hamlets
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_turkey
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_turkey.SOURCE_ID, modern.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came later is the modern city.
LATER = 1930
# The codes of the older cover start before the first year and have steps of 9 years, so that they reach LATER.
OLD_YEARS = (-310, 9)
# The water lies this many metres below its banks.
BELOW = 2.5
# Between these slopes, in degrees, the measured heights take the place of the estimate of the bare ground.
STEEP = (7, 14)
# Mecca lies to the south-southeast, so the front of a mosque looks this way.
FRONT = 341.0

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only a mention by an ancient writer is known, the building is a "
    "plain reconstruction. The mountain walls, the citadel, the Iron Gate, the hippodrome and the great street lie where OpenStreetMap has them. The island, the "
    "river's lost eastern arm, the walls in the plain and the public buildings were read from the plan of UndercoverClassicist on Wikimedia Commons, set on the "
    "ground by 15 places that both show. The medieval gates follow a plan by the user محک there. Houses of the Greek and Roman city are laid out by rule on a grid "
    "along the great street, and those of the later town between today's lanes, as many in each century as a quarter is thought to have had. Those that ended in an "
    "earthquake or a sack leave low heaps for some years. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures. They show the city before the earthquakes of February 2023. They take their height from the mean of their "
    "hectare, as satellites measured it in 2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. "
    "For 2023 to 2025 a share of the houses of each quarter goes, by chance and more often the high ones, after the published figures: some at once, most taken down "
    "in the years after. Container towns stand on the sites that OpenStreetMap maps, in even rows. Trees are laid out by chance."
)
UNCERTAINTY = (
    "The ancient city lies up to ten metres under mud, and most of its great buildings have never been found. Of the Great Church, the palace, the forums and the "
    "temples only writings and guesses at their places exist. Walls and places read from the plans can be wrong by 50 to 150 metres, and places that no plan gives are "
    "guesses. The size of the blocks, how full each quarter was in each century, the villages, the width of the river before 1975, when its eastern arm "
    "silted up, and the shore of the Lake of Antioch are estimates. Antigonia has not been found, and the map shows one guess at its place. No house before 1950 is evidence of one "
    "in that place. Which houses fell in 2023 is not known here house by house, so the map shows only how much of each quarter was lost, and that share is an "
    "estimate too. What has been built since 2024 is hardly mapped. The ground is today's at all dates, estimated from a model of the surface, and can be wrong by several metres."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; walls, island and public buildings "
    "after \"Antioch on the Orontes\" by UndercoverClassicist (Wikimedia Commons, CC BY-SA 4.0) and \"Antiochia 1098\" by محک (Wikimedia Commons, CC BY-SA 4.0); heights produced "
    "using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all "
    "rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)


def antioch(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ANTIOCH):
        return [_antioch(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path, waters: shores.Waters) -> ground.Ground:
    """The bare ground, with the water of every age a little below its banks.

    terrain.bare puts water at the level of the sea, so it is given none, and the water is lowered here. It also smooths steep slopes into steps, and
    hardly a house stands there, so the mountain keeps the heights that were measured.
    """
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    bare = terrain.bare(surface, shapely.Polygon())
    # Only the bed of today is lowered: over the lost arm and the lake the land of later times lies.
    grids = []
    for grid, measured, half in ((bare.all, surface.all, place.HALF), (bare.inner, surface.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        step = 2 * half / grid.shape[0]
        slope = np.degrees(np.arctan(np.hypot(*np.gradient(ndimage.gaussian_filter(measured, 60 / step), step))))
        steep = np.clip((slope - STEEP[0]) / (STEEP[1] - STEEP[0]), 0, 1)
        grid = grid * (1 - steep) + ndimage.gaussian_filter(measured, 12 / step) * steep
        wet = shapely.contains_xy(waters.today.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(wet, grid - BELOW, grid))
    return ground.Ground(*grids)


def _antioch(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_turkey.SOURCE_ID, osm_turkey.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    inland, green, _ = city.land(features)
    rivers, water = river.today(features, inland, geography["river"])
    waters = river.waters(geography, features, water)
    dry = Dry(waters)
    valley = place.area(geography["valley"]).buffer(300).buffer(-300)
    heights = _heights(data_dir, waters)
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    # The bridges over the lost arm of the river would else move to today's river.
    bridges = [{**b, "shape": place.along(*place.spot(b["at"]), b["bearing"], b["length"])} if rivers.distance(shapely.Point(place.spot(b["at"]))) > 25 else b
               for b in geography["bridges"]]
    lines = landmarks.lines({**geography, "bridges": bridges}, features, heights, rivers)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    rows = modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old)
    wet = shapely.prepared.prep(rivers.buffer(-2))
    rows = [r for r in rows if not wet.contains(r.middle)]
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2022])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites, front=FRONT, minaret="syrian", oldest=1550, tiled=0.05)
    taken += small_land
    before_quake = modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography)
    kept, fallen = modern.after_the_quake(before_quake, geography)
    # New dwellings lie on open ground, away from the houses that were there.
    ground_of_new = shapely.prepared.prep(_sites(geography, features))
    near = shapely.union_all([b.shape.buffer(6) for b in before_quake if ground_of_new.intersects(b.shape)])
    new = [*modern.containers(features, geography, near), *modern.new_flats(geography, near)]
    standing = landmarks.cleared([*kept, *new], [*taken, *squares, *strips])
    # The heaps of 2023 lie too short a time for landmarks.cleared, which leaves out what stands less than 4 years.
    today_taken = shapely.prepared.prep(sites)
    standing += [b for b in fallen if not today_taken.intersects(b.shape.centroid)]

    closed = shapely.union_all([place.line(s["points"]).buffer(s["width"] / 2 + 1) for s in geography["streets"]])
    built = shapely.union_all([place.area(t["area"]) for t in geography["towns"]])
    villages = fabric.villages(geography, dry, closed.union(built))
    away = shapely.union_all([built.buffer(200), place.area(geography["antigonia"]["area"]), *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 200) for v in geography["villages"])])
    towns = [*fabric.towns(geography, features, dry, closed), *fabric.antigonia(geography, dry)]
    before = landmarks.cleared([*towns, *villages, *hamlets(valley, away, dry, 12, fabric.HAMLETS)], [*taken, *squares, *strips])
    # Houses of today that came after the earthquake do not end the old ones: those had made way long before.
    houses = [*standing, *landmarks.replaced(before, [b for b in standing if b.start < modern.QUAKE])]
    ground.write_cover(folder / "cover.webp", houses, squares, later=LATER, old_years=OLD_YEARS)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], cairo_modern.fields(valley, water, before_quake), valley=[valley])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in before_quake]), np.array([b.start for b in before_quake])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1980, old_from=1300, motorways_from=1985,
                       water=rivers.buffer(-3), tolerance=1.5, earliest=1920)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1950) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1990 and np.hypot(*r["points"][0]) < 5000]
    planted = trees.plant(green, avenues, geography, waters, away, houses + city.taken_land(taken), before_quake, heights)
    tiles = write(folder / "tiles", houses, planted, heights)

    grids = [way for name in ("grid", "island_grid") for way in _grid(geography, name, water)]
    parts = {
        "sea": False, "old_years": OLD_YEARS, "shores": earlier, "minor": small, "tiles": tiles, "landmarks": marks, "lines": lines,
        "ways": [*grids, *city.streets(geography["streets"], water), *roads], "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Antioch", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    lost = sum(b.end < place.NOW and b.end >= modern.QUAKE for b in kept)
    print(f"{len(houses):,} houses ({len(before_quake):,} of 2022, {lost:,} of them gone since, {len(new):,} new), {len(planted):,} trees, {len(marks)} landmarks, "
          f"{len(small)} lesser mosques, {len(tiles)} tiles")
    return product


def _sites(geography: dict, features: list) -> shapely.Geometry:
    """The ground of the container towns and of the new flats."""
    names = geography["containers"]["names"]
    camps = [shapely.make_valid(place.plane(f.shape)) for f in features if f.shape.geom_type.endswith("Polygon") and any(n in f.tags.get("name", "") for n in names)]
    return shapely.union_all([*camps, *(place.area(e["area"]) for e in geography["rebuilt"])]).buffer(10)


def _grid(geography: dict, name: str, water: shapely.Geometry) -> list[dict]:
    """The side streets of a grid, each in the quarters it crosses, from the first year of the quarter until the grid fell out of use."""
    grid = fabric.Grid({"main": geography[name]["width"], **geography[name]})
    out = []
    for town in geography["towns"]:
        if town.get("grid") != name:
            continue
        area = place.area(town["area"])
        start = place.year(next(y for y, share in town["levels"] if share > 0))
        # Outside Justinian's wall nobody used them after 540. Inside it lanes ran over them ever more freely until 1268.
        until = 541 if town["levels"][-1][0] < 1200 else 1268
        for line, width in grid.lines():
            for piece in shapely.get_parts(line.intersection(area).difference(water)):
                if piece.geom_type == "LineString" and piece.length > 20:
                    for since, to, wide, surface in ((start, min(until, 541), width, "stone"), (541, until, width - 1.5, "earth")):
                        if since < to:
                            out.append({"from": since, "to": to, "width": wide, "surface": surface, "points": np.round(np.array(piece.segmentize(60).coords), 1).tolist()})
    return out


STEPS = {"city": antioch}
