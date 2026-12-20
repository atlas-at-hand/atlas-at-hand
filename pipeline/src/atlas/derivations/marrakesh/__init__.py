"""The city of Marrakesh, from the plain before its founding in about 1070 to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the basins, the gardens and groves and the quarters through time are written
by hand in content/marrakesh. Entries there that name an OpenStreetMap feature take its outline (`outlined`). The rivers
and basins are in water.py, the city's colour in fabric.py, and the palm grove, the groves and the gardens in trees.py.
The houses, today's buildings and the lesser mosques are laid out as Fez's are (atlas/derivations/fez).
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, landmarks, lots, place, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.derivations.fez import fabric as fez_fabric
from atlas.derivations.fez import modern as fez_modern
from atlas.derivations.fez import mosques
from atlas.derivations.marrakesh import fabric, trees, water
from atlas.importers import copernicus_dem, ghsl_built, ghsl_height, osm_morocco
from atlas.sources import SourceRecord, get_source

SOURCE_ID = "overture-marrakesh-2026"
INPUTS = (osm_morocco.SOURCE_ID, SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID, ghsl_height.SOURCE_ID)
# Houses from before this year pave the ground from the first year to the last of their neighbourhood. What came
# later grew into today's city, which spread over the gardens and the plain from the 1910s on.
LATER = 1912
# The codes of the older cover start at the city's first year and have steps of 5 years, so that they reach today.
OLD_YEARS = (1000, 5)
# The water lies this many metres below its banks.
BELOW = 1.5

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or a description is known, "
    "the rest is a plain reconstruction. Today's buildings are the outlines of Overture Maps, which joins OpenStreetMap's with those that "
    "Microsoft's programs drew from satellite pictures. They take their height from the mean of their hectare, as satellites measured it in "
    "2018, and their year from the growth of the built-up ground since 1975, or from hand-drawn outlines of the older city. Inside the walls "
    "only outlines with a name or a use are kept, and the houses there are laid out by rule between today's lanes, wall to wall around "
    "their courts, as many in each century as a quarter is thought to have had. Most walls are plastered in the city's red ochre. The walls "
    "that stand follow today's map, and the stretches it lacks and the lost walls are drawn by hand. The rivers are today's, and the basins "
    "of the Menara and the Agdal hold water from the years they were dug. The orchards of the Agdal and the Menara are laid out in rows "
    "inside today's outlines in the periods they were kept, and the palm grove and the olive groves by chance in areas drawn by hand, with "
    "the trees further apart and larger than in a real grove, so that there are fewer to draw."
)
UNCERTAINTY = (
    "The Almoravid town before the walls of 1126 is known from texts and a few excavations, so its size and houses are estimates. The "
    "line of the old northern wall is drawn by hand and can be wrong by a hundred metres or more. The edges of the quarters outside the "
    "walls, the number of houses in each century and which lots were gardens are estimates. The halls of the royal palace, which is "
    "closed, are a reconstruction. Where the palm grove, the olive groves and the villages lay before the 20th century is not known to "
    "this atlas, and the trees are not evidence of one in any single place. The houses of today's medina are laid out by rule too, so they "
    "show its grain, and no single one is evidence of a house in its place. The years and heights of most houses since 1950 are "
    "estimates. The ground is today's, estimated from a model of roofs, and can be wrong by several metres. Lesser mosques have their "
    "true place and size but an estimated year and look."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); buildings Overture Maps Foundation (ODbL), with data from OpenStreetMap and Microsoft; heights produced using "
    "Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, "
    "all rights reserved; GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, JRC, CC BY 4.0)"
)

# The streets of Guéliz and the Hivernage that trees line.
STREETS = {"tertiary", "residential", "unclassified", "living_street"}


def marrakesh(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.MARRAKESH):
        return [_marrakesh(record, data_dir, data_dir / "web" / release)]


def outlined(geography: dict, features: list) -> dict:
    """The geography with the outline of the map for every town, square and garden that names one with `osm`, and the
    line of the map for every wall that runs around one with `ring`."""

    def area(entry: dict) -> dict:
        if "osm" not in entry:
            return entry
        shape = water.outline(features, entry["osm"]).simplify(0.00002)
        return {**{k: v for k, v in entry.items() if k != "osm"}, "area": [[round(lat, 6), round(lon, 6)] for lon, lat in shape.exterior.coords[:-1]]}

    def wall(entry: dict) -> dict:
        if "ring" not in entry:
            return entry
        ring = place.plane(shapely.LineString(water.outline(features, entry["ring"]).exterior.coords))
        return {**{k: v for k, v in entry.items() if k != "ring"}, "lines": [ring]}

    return {**geography, **{key: [area(e) for e in geography[key]] for key in ("towns", "squares", "gardens")},
            "walls": [wall(e) for e in geography["walls"]]}


def walls(geography: dict, features: list) -> dict:
    """The geography with the walls of the map given to the entries whose `within` holds them, each to the first.

    Fez's walls go whole to the area that holds their middle (fez/__init__.py). Here one line of the map runs along the
    medina and around the later quarter of Sidi Bel Abbes, so each entry takes only the part inside its area.
    """
    lines = [place.plane(f.shape) for f in features if f.tags.get("barrier") == "city_wall" and f.shape.geom_type == "LineString"]
    rest = shapely.union_all(lines)
    out = []
    for entry in geography["walls"]:
        if "within" in entry:
            area = place.area(entry["within"])
            mine = shapely.line_merge(rest.intersection(area))
            rest = rest.difference(area)
            entry = {**entry, "lines": [part for part in shapely.get_parts(mine) if part.geom_type == "LineString" and part.length > 15]}
        out.append(entry)
    return {**geography, "walls": out}


def _heights(data_dir: Path, wet: shapely.Geometry) -> ground.Ground:
    """The bare ground, with the rivers and basins a little below their banks (fez/__init__.py)."""
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    bare = terrain.bare(surface, shapely.Polygon())
    grids = []
    for grid, half in ((bare.all, place.HALF), (bare.inner, place.INNER)):
        x, y = ground.centres(half, grid.shape[0])
        inside = shapely.contains_xy(wet.buffer(2), x.ravel(), y.ravel()).reshape(x.shape)
        grids.append(np.where(inside, grid - BELOW, grid))
    return ground.Ground(*grids)


def _marrakesh(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_morocco.SOURCE_ID, osm_morocco.FILE)
    geography, entries = outlined(place.content("geography"), features), place.content("landmarks")
    inland, green, _ = city.land(features)
    running, pools, whole = water.today(features, inland, geography["river"])
    waters = water.waters(geography["river"], running, pools, whole)
    dry = Dry(waters)
    heights = _heights(data_dir, shapely.union_all([running, *(shape for shape, _, _ in pools)]))
    earlier = shores.write(folder, waters)

    *_, floors = landmarks.landmarks(entries, features, heights)
    heights = ground.levelled(heights, floors)
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"])) for s in geography["squares"]]
    paved = [square for square, s in zip(squares, geography["squares"], strict=True) if s.get("paved", True)]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(walls(geography, features), features, heights, running)
    strips = [(shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 3), w["from"], w["to"]) for w in lines if w["kind"] == "wall"]

    old = lots.outlines(geography["later"])[0][1]
    medina = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t.get("walled") and t["style"] in fez_fabric.MEDINA])
    modern = shapely.union_all([place.area(t["area"]) for t in geography["towns"] if t["style"] == "modern"])
    rows = fez_modern.outlines(data_dir, features, {e["osm"] for e in entries if "osm" in e}, old, medina, SOURCE_ID)
    wet = shapely.prepared.prep(whole.buffer(-1.5))
    rows = fez_modern.wings([r for r in rows if not wet.contains(r.middle)], modern)
    sites = shapely.union_all([shape for shape, _, end in taken if end > 2020])
    small, drawn, small_land = mosques.minor(rows, heights, old, sites)
    taken += small_land
    standing = landmarks.cleared(fez_modern.buildings([r for r in rows if r.name not in drawn], data_dir, geography), [*taken, *squares, *strips])
    # An old house of today on a lot that was a garden came only when the medina filled up after 1912.
    late = np.random.default_rng(1912)
    fray = fez_fabric.Fray(geography, features, seed=1070)
    gardens = fray.gardens(standing)
    standing = fabric.ochre([dataclasses.replace(b, start=int(late.integers(1915, 1970))) if garden and b.start < fez_fabric.LATE else b
                             for b, garden in zip(standing, gardens, strict=True)])

    # The houses before ours in the city's ochre. The villages and farms keep the colour of their earth.
    towns = fabric.ochre(fez_fabric.towns(geography, features, dry, shapely.Polygon(), [s for s, _ in green], seed=1071), seed=1147)
    villages = fez_fabric.villages(geography, dry, shapely.union_all([place.area(t["area"]) for t in geography["towns"]]))
    near = shapely.union_all([*(place.area(t["area"]).buffer(250) for t in geography["towns"]),
                              *(shapely.Point(place.spot(v["at"])).buffer(v["radius"] + 250) for v in geography["villages"])])
    grove = shapely.union_all([place.area(a) for a in geography["palms"]])
    before = landmarks.cleared([*towns, *villages, *fez_fabric.farms(grove, near, dry)], [*taken, *squares, *strips])
    houses = [*standing, *landmarks.replaced(before, standing)]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER, old_years=OLD_YEARS)
    fields = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("landuse") in ("farmland", "orchard", "vineyard", "meadow") and f.shape.geom_type.endswith("Polygon")]
    ground.write_land(folder / "land.webp", [whole], [s for s, _ in green], [p for f in fields for p in place.polygons(f)])

    middles, starts = np.array([b.shape.centroid.coords[0] for b in standing]), np.array([b.start for b in standing])
    roads = today.ways(features, shapely.prepared.prep(old), cKDTree(middles), starts, rail_from=1923, old_from=1900, motorways_from=1990,
                       water=running.buffer(-2), tolerance=1.5)
    # Trees line the avenues and the streets of Guéliz and the Hivernage.
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1920) + 10) for r in roads if r["width"] in (13, 11) and r["from"] < 1965 and np.hypot(*r["points"][0]) < 6000]
    shapely.prepare(modern)
    avenues += [(line, 1935) for f in features if f.shape.geom_type == "LineString" and f.tags.get("highway") in STREETS
                for line in [place.plane(f.shape)] if modern.contains(line.interpolate(0.5, normalized=True))]
    # The parks of the map that are gardens of the geography get the geography's trees only.
    laid = shapely.union_all([place.area(g["area"]) for g in geography["gardens"]])
    shapely.prepare(laid)
    parks = [(shape, dense) for shape, dense in green if not laid.contains(shape.representative_point())]
    planted = trees.plant(parks, avenues, geography, waters, houses + city.taken_land(taken), standing, fray)
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "old_years": OLD_YEARS, "shores": earlier, "minor": small,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": roads,
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Marrakesh", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(houses):,} houses ({len(standing):,} of today), {len(planted):,} trees, {len(marks)} landmarks, {len(small)} lesser mosques, {len(tiles)} tiles")
    return product


STEPS = {"city": marrakesh}
