"""The city of London, from before the Romans to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the edge of the town through time, the old banks of the Thames, the docks and the
villages are written by hand in content/london. Today's houses come from OpenStreetMap with their years and heights from
Colouring London (modern.py), and the houses before them are laid out along today's streets (fabric.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
import shapely.prepared
from scipy.spatial import cKDTree
from shapely.geometry.base import BaseGeometry

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.city import (
    ground,
    landmarks,
    place,
    quarters,
    shores,
    today,
)
from atlas.derivations.city.buildings import write
from atlas.derivations.city.lots import Growth
from atlas.derivations.london import fabric, modern, streets, trees, waters
from atlas.derivations.paris.fabric import new_streets, on_bridges, until, villages
from atlas.fetch import raw_path
from atlas.importers import (
    colouring_london,
    os_terrain50,
    osm_london,
    voa_build_period,
)
from atlas.importers.osm import Feature
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_london.SOURCE_ID, colouring_london.SOURCE_ID, voa_build_period.SOURCE_ID, os_terrain50.SOURCE_ID)
NAMES = [{"name": "The Thames valley", "until": 47}, {"name": "Londinium", "until": 450}, {"name": "Lundenwic", "until": 886}, {"name": "Lundenburh", "until": 1066}]
# Houses from before this year belong to Londinium and Lundenwic, and later ones to the town that King Alfred founded again.
LATER = 886
FARMS = (((-900, -300, 40, 60), 90, (6, 10)), ((60, 200, 300, 420), 70, (14, 30)), ((900, 1300, 1600, 1880), 330, (9, 20)))

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. The old palaces of Westminster and Whitehall stand as plans of 1670 to 1836 show them, with heights by estimate. Today's buildings have their outlines from OpenStreetMap and, where Colouring London knows them, "
    "their years and heights from there. Others take their age from the Council Tax's count of homes by period in their small area, and the usual height of their kind. "
    "Outside the middle, houses that touch and are alike are drawn as one. Houses before today's stand in rows along today's streets from "
    "the year that the town reached a place, which is drawn by hand for twelve dates. Before about 900 and in the villages they are laid out by rule, "
    "as many in each century as a place is thought to have had. The Thames is today's, widened by hand for each age before its embankments."
)
UNCERTAINTY = (
    "Nine in ten of today's years come from the first old map that shows a house, so they are spread over the time before it and can be wrong by 20 years, "
    "and by more for houses from before 1890. A house that is gone is evidence of a built-up place, not of that house: its size, look and years are estimates. "
    "Where slum clearance, bombs and estates took the old streets away, all but a few of those shown are estimates laid out by rule, and so are the years of the small streets. How full Londinium and Lundenwic were is a guess, and so are the banks of the river "
    "before the 18th century to about 50 metres. The ground is today's, and parts of the old city lay several metres lower."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); years and heights © Colouring London contributors (ODbL); ages of homes: Valuation Office Agency, and "
    "their areas: Office for National Statistics, both licensed under the Open Government Licence v3.0; ground: OS Terrain 50. "
    "Contains OS data and National Statistics data © Crown copyright and database right 2026"
)


def london(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.LONDON):
        return [_london(record, data_dir, data_dir / "web" / release)]


def _heights(data_dir: Path) -> ground.Ground:
    path = raw_path(data_dir, city.lock(os_terrain50.SOURCE_ID).get(os_terrain50.FILE).sha256)
    grid, transform = os_terrain50.mosaic(path, east=range(1, 5), north=range(6, 10))
    return ground.heights([ground.Raster(grid, transform, os_terrain50.CRS, os_terrain50.STEP)])


def _along_names(entries: list[dict], features: list[Feature]) -> list[dict]:
    """The old roads, those with names as pieces along today's streets of these names."""
    lines: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type == "LineString" and f.tags.get("highway") and (name := f.tags.get("name")):
            lines.setdefault(name, []).append(f.shape)
    out = []
    for entry in entries:
        out += [entry] if "points" in entry else []
        for wanted in entry.get("names", []):
            name, *near = wanted if isinstance(wanted, list) else [wanted]
            found = [place.plane(s) for s in lines.get(name, [])]
            if near:
                found = [s for s in found if s.distance(shapely.Point(place.spot(near[:2]))) < near[2]]
            if not found:
                raise ValueError(f"OpenStreetMap has no street {name}")
            for piece in shapely.get_parts(shapely.line_merge(shapely.union_all(found))):
                if piece.length > 25:
                    lon, lat = place.to_globe(*np.array(piece.simplify(1.5).coords).T)
                    out.append({**entry, "points": np.column_stack([lat, lon]).tolist()})
    return out


def _kept(features: list[Feature], standing: list, taken: list, squares: list, parks) -> list:
    """What a street by rule goes around: houses from before 1890 that still stand, landmarks, squares, parks and railways."""
    rail = [place.plane(f.shape).buffer(4) for f in features if f.tags.get("landuse") == "railway" and f.shape.geom_type.endswith("Polygon")]
    old = [b.shape.buffer(streets.CLEAR, quad_segs=1) for b in standing if b.start < 1890]
    marks = [shape.buffer(6) for shape, start, end in [*taken, *squares] if start < 1900 < end]
    return [*rail, *old, *marks, *place.polygons(parks)]


def areas(entries: list[dict]) -> list[tuple[BaseGeometry, int, int]]:
    """The ground of squares or ditches, with the years they lay there."""
    return [(place.area(e["area"]), place.year(e["from"]), place.year(e.get("to", "now"))) for e in entries]


def paved(squares: list[dict]) -> list[dict]:
    """Those that are streets or yards, and not gardens or the grass inside a castle."""
    return [s for s in squares if s.get("paved", True)]


def off(ways: list[dict], squares: list[dict]) -> list[dict]:
    """The streets without the parts on ground that is not paved, such as a palace's garden, in its years. The streets' own
    years come from the growth of the city around them."""
    for shape, start, end in areas([s for s in squares if not s.get("paved", True)]):
        out = []
        for way in ways:
            line = shapely.LineString(way["points"])
            if way["to"] <= start or end <= way["from"] or not line.intersects(shape):
                out.append(way)
                continue
            for part, years in ((line.difference(shape), [(way["from"], way["to"])]), (line.intersection(shape), [(way["from"], start), (end, way["to"])])):
                out += [{**way, "from": a, "to": b, "points": np.round(np.array(piece.coords), 1).tolist()}
                        for a, b in years if a < b for piece in shapely.get_parts(part) if piece.geom_type == "LineString" and piece.length > 5]
        ways = out
    return ways


def _london(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_london.SOURCE_ID, osm_london.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    geography["streets"] = _along_names(geography["streets"], features)
    lakes, green, fields = city.land(features)
    inland = [*lakes, *waters.docks(features)]
    river = waters.rivers(features)
    water = waters.waters(features, geography, river, inland)
    ground.write_land(folder / "land.webp", inland, [s for s, _ in green], fields)
    earlier = shores.write(folder, water)

    heights = ground.levelled(_heights(data_dir), waters.lowland(river), margin=18)
    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = areas(geography["squares"])
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, river)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    growth = Growth(geography["growth"], np.random.default_rng(1), before=40)
    found = modern.houses(features, {e["osm"] for e in entries if "osm" in e}, growth, data_dir, geography["building_years"])
    standing = landmarks.cleared(modern.buildings(found), [*taken, *squares])
    fabric.after_fire(standing, geography)
    cut = new_streets(geography["opened"], features)
    # Parks of today were mostly open land before, but for the small ones that took the place of houses.
    open_ = shapely.union_all([s for s, _ in green if s.area > 12_000])
    oldest = shapely.union_all([water.before(1480), river.buffer(4)])
    along = streets.standing(features, geography, fabric.until_1560(geography))
    land, ruled = fabric.blocks(along, geography, oldest, _kept(features, standing, taken, squares, open_))
    old = fabric.lined(land, geography, open_)
    # Where nothing stands today, the houses went with the bombs and the slums rather than with their Victorian neighbours.
    old = until(old, standing, [(year, line.buffer(width / 2 + 1)) for year, width, line in cut], young=(1935, 1976))
    old = fabric.bombed(old, standing, geography)
    # What stood where the river still was came after it, and docks ended houses.
    late = waters.dry_since(water, np.array([b.shape.centroid.coords[0] for b in old]))
    for house, wet in zip(old, late.tolist(), strict=True):
        house.start = max(house.start, wet) if wet <= 1869 else house.start
    ditches = areas([d for d in geography["dug"] if "area" in d])
    old = landmarks.cleared([b for b in old if b.end - b.start >= 4], [*taken, *squares, *strips, *ditches])

    first = water.before(water.years[0])
    spots = np.array([[h.x, h.y] for h in found if h.start < 1860 and np.hypot(h.x, h.y) > 2500])
    town = shapely.union_all([place.area(a) for g in geography["growth"] if place.year(g["year"]) <= 1746 for a in g["areas"]])
    around = villages(geography["villages"], spots, shapely.union_all([first, town]))
    roman = fabric.early(geography, water.before(900))
    near = shapely.union_all([town, *(place.area(e["area"]) for e in geography["early"])])
    countryside = quarters.farms(first, near, FARMS)
    before = landmarks.replaced(landmarks.cleared([*roman, *around, *countryside], [*taken, *squares, *strips]), [*old, *standing])
    houses = [*standing, *old, *before, *on_bridges(geography["bridge_houses"], river)]
    ground.write_cover(folder / "cover.webp", houses, areas(paved(geography["squares"])), later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing])
    starts = np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1848, old_from=1900, motorways_from=1968, water=river.buffer(-3), tolerance=2.4, whole=True)
    new = [{"from": year, "to": place.NOW, "width": width * 0.55, "surface": "stone", "points": np.round(np.array(piece.coords), 1).tolist()}
           for year, width, line in cut for piece in shapely.get_parts(line) if piece.length > 20]
    small = streets.drawn(along, ruled, standing, geography, Growth(geography["growth"], np.random.default_rng(1888), before=40), shapely.union_all([oldest, *inland]))
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6500]
    planted = trees.plant(green, avenues, geography, shapely.union_all([first, *inland]), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": NAMES, "sea": False, "tide": waters.TIDE, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*off(small, geography["squares"]), *city.streets(geography["streets"], water.before(900)), *new, *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="London", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses of today, {len(old):,} along the streets, {len(before):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": london}
