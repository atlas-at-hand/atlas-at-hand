"""The city of Dublin, from the ford and the black pool to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the edge of the town through time, the land won from the Liffey and the bay, the docks,
canals and walls and the villages are written by hand in content/dublin. Today's houses come from OpenStreetMap with years
from the National Inventory of Architectural Heritage (modern.py), and the houses before them stand along today's streets
(fabric.py).
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import ground, landmarks, place, quarters, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.dublin import fabric, modern, trees, waters
from atlas.derivations.lisbon import quays
from atlas.derivations.london import _along_names
from atlas.derivations.london import fabric as london_fabric
from atlas.derivations.london import modern as london_modern
from atlas.derivations.paris.fabric import new_streets, until, villages
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, niah, osm_ireland
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_ireland.SOURCE_ID, niah.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
NAMES = [{"name": "Áth Cliath", "until": 841}, {"name": "Dyflin", "until": 1170}]
# Houses from before this year belong to the settlements laid out by rule, and later ones to the town on today's streets.
LATER = 917
# Land won from the river from this year on ends in quays of stone.
QUAYS = 1650
FARMS = (((600, 900, 1000, 1300), 120, (6, 10)), ((1170, 1350, 1600, 1880), 320, (9, 20)), ((1700, 1800, 1900, 1965), 200, (10, 22)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings have their outlines from OpenStreetMap and, where the National Inventory "
    "of Architectural Heritage has surveyed them, their years from there. Others take a year from the hand-drawn edge of the town for "
    "eleven dates, or from the built ground that satellites saw since 1975. Houses before today's stand in rows along today's streets from "
    "the year that the town reached a place. Before the Norse returned in 917, and in the villages, they are laid out by rule, as many in "
    "each century as a place is thought to have had. Earlier shores are today's without the land won from the Liffey and the bay, drawn by hand."
)
UNCERTAINTY = (
    "The inventory gives a span of years for each building, often of 20 to 40 years, and the year drawn is one in that span. Which of the "
    "other houses in the Georgian and Victorian quarters still stand from then is a guess, made by share. A house that is gone is evidence "
    "of a built-up place, not of that house: its size, look and years are estimates. Where the camp of 841 and the monastery of Dubhlinn "
    "lay is argued about. The old shores and quays can be wrong by 50 metres, and the bay before the walls by more. The ground is today's, "
    "estimated from a model of roofs and treetops, and the medieval town lay a few metres lower."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); years: National Inventory of Architectural Heritage, Copyright Government of Ireland, "
    "licensed under CC BY 4.0; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def dublin(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.DUBLIN):
        return [_dublin(record, data_dir, data_dir / "web" / release)]


# Processes for the slow steps over today's houses, each with a share of them.
WORKERS = 16
_shared: dict = {}


def _in_parts(step, count: int) -> list:
    """Runs `step(i)` for each part in a forked process, which sees `_shared` as it was, and joins what they return."""
    with ProcessPoolExecutor(count, mp_context=multiprocessing.get_context("fork")) as pool:
        return [item for part in pool.map(step, range(count)) for item in part]


def _houses_of(i: int) -> list:
    features, *rest = _shared["houses"]
    return modern.houses(features[i::WORKERS], *rest)


def _buildings_of(i: int) -> list:
    return london_modern.buildings(_shared["stripes"][i])


def _standing(features, taken: set[str], growth: Growth, data_dir: Path, years: dict, shore: waters.Ages) -> tuple[list, list]:
    """Today's houses, and their buildings, found in parts side by side. Houses that touch are joined within a stripe
    from south to north, so a row across the edge of two stripes stays two."""
    _shared["houses"] = (features, taken, growth, data_dir, years, shore)
    found = _in_parts(_houses_of, WORKERS)
    edges = np.quantile([h.x for h in found], np.linspace(0, 1, WORKERS + 1)[1:-1])
    stripe = np.searchsorted(edges, [h.x for h in found])
    _shared["stripes"] = [[h for h, s in zip(found, stripe.tolist(), strict=True) if s == i] for i in range(WORKERS)]
    built = _in_parts(_buildings_of, WORKERS)
    _shared.clear()
    return found, built


def _water_of(i: int) -> list:
    water, years = _shared["water"]
    return [water.before(years[i])]


def _picture(i: int) -> list:
    folder, shapes = _shared["pictures"]
    ground.write_shores(folder / f"shores-{i}.webp", shapes[i * 3:i * 3 + 3])
    return []


def _shores(folder: Path, water: waters.Ages) -> list[dict]:
    """shores.write, with the water of each age found and drawn side by side, as there are many ages here."""
    years = water.years
    _shared["water"] = (water, years)
    shapes = _in_parts(_water_of, len(years))
    _shared["pictures"] = (folder, shapes)
    _in_parts(_picture, (len(years) + 2) // 3)
    _shared.clear()
    return [{"until": year, "path": f"{folder.name}/shores-{i // 3}.webp", "channel": i % 3} for i, year in enumerate(years)]


def _quays(geography: dict, water, heights, shore: waters.Ages) -> tuple[list[dict], list[tuple]]:
    """Quays where land won from the water meets it, and around a dock only from the year it was dug."""
    # Walls into the bay are drawn from OpenStreetMap's lines and need no quays of their own.
    drawn = {"fills": [f for f in geography["fills"] if "area" in f]}
    walls, paved = quays.quays(drawn, water, heights, first=QUAYS)
    # quays.quays gives one paved strip with each wall. A wall that runs from the river round a dock is cut where the dock
    # begins, and the part along it comes with the dock.
    out, ground = [], []
    for wall, (strip, year, end) in zip(walls, paved, strict=True):
        points = wall["points"]
        dug = [shore.dug_in(shapely.Point(p[:2]), 8) for p in points]
        start = 0
        for i in range(1, len(points) + 1):
            if i < len(points) and dug[i] == dug[start]:
                continue
            run = points[max(start - 1, 0):i]
            if len(run) >= 2:
                since = max(wall["from"], dug[start] or 0)
                out.append({**wall, "points": run, "from": since})
                piece = strip.intersection(shapely.LineString([p[:2] for p in run]).buffer(quays.PAVED + 2))
                if not piece.is_empty:
                    ground.append((piece, max(year, dug[start] or 0), end))
            start = i
    return out, ground


def _dublin(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_ireland.SOURCE_ID, osm_ireland.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["streets"] = _along_names(geography["streets"], features)
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    sea = waters.tidal(features, surface)
    water = waters.whole(features, sea, inland)
    shore = waters.ages(water, geography, features)
    # The nature reserve of the bay covers the strands: only its land is green.
    green = [(part, dense) for shape, dense in green for part in place.polygons(shape.difference(sea)) if part.area > 300]
    heights = terrain.bare(surface, sea)
    ground.write_land(folder / "land.webp", [water], [s for s, _ in green], fields)
    earlier = _shores(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]
    quay_walls, quay_land = _quays(geography, water, heights, shore)
    lines += quay_walls

    growth = Growth(geography["growth"], np.random.default_rng(1), before=40)
    found, built = _standing(features, {e["osm"] for e in entries if "osm" in e}, growth, data_dir, geography["building_years"], shore)
    standing = landmarks.cleared(built, [*taken, *squares])
    # Lower Sackville Street was built up again between 1918 and 1923.
    modern.burned_out(standing, [], geography["burned"], seed=1916, rebuilt=(2, 8))
    cut = new_streets(geography["opened"], features)
    # Parks of today were mostly open land before, but for the small ones that took the place of houses.
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000])
    fronts = fabric.fronts(features, geography, water.buffer(3))
    old = landmarks.replaced(fabric.lined(features, geography, water.buffer(3), open_, shore), fronts)
    old = until(old, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut]) + until(fronts, standing, [])
    old = london_fabric.bombed(old, standing, geography)
    modern.burned_out(standing, old, geography["civil_war"])
    ditches = [(shape.buffer(4), since, place.NOW) for since, shape in shore.dug]
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips, *ditches])

    shells = fabric.shells(old, standing, geography["burned"])

    first = shore.before(shore.years[0])
    spots = np.array([[h.x, h.y] for h in found if h.start < 1860 and np.hypot(h.x, h.y) > 2500])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1756 for a in g["areas"]])
    around = villages(geography["villages"], spots, shapely.union_all([first, town]))
    settled = fabric.early(geography, first.buffer(4))
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first, near, FARMS)
    made = fabric.dry(landmarks.cleared([*settled, *around, *countryside], [*taken, *squares, *strips, *ditches]), shore)
    before = landmarks.replaced(made, [*old, *standing])
    houses = [*standing, *old, *shells, *before]
    ground.write_cover(folder / "cover.webp", houses, [*squares, *quay_land], later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1834, old_from=1900, motorways_from=1985, water=sea.buffer(-3), tolerance=2.0)
    for road in roads:
        # A road on land won from the water came after the land.
        if (won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True))) is not None:
            road["from"] = max(road["from"], won + 2)
    new = [{"from": year, "to": place.NOW, "width": width * 0.55, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1880) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6500]
    planted = trees.plant(green, avenues, geography, shapely.union_all([first, water]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": True, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first.buffer(4)), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Dublin", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(old):,} along the streets, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": dublin}
