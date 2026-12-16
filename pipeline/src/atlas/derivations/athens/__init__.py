"""The city of Athens with Piraeus, from the old citadel of 1000 BCE to today, for the map close up (atlas/derivations/city).

The landmarks' dates and sizes, the walls, the shores and the city's outlines are written by hand in content/athens.
Houses of today are OpenStreetMap's (modern.py), those before 1834 are laid out by rule (fabric.py), and the rock of the
Acropolis is shaped from its walls and spot heights (rock.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

from atlas.catalogue import VectorSet
from atlas.derivations import city
from atlas.derivations.athens import fabric, gaps, modern, rock, trees
from atlas.derivations.city import ground, landmarks, lots, place, quarters, shores, terrain, today
from atlas.derivations.city.buildings import write
from atlas.importers import copernicus_dem, ghsl_built, osm_greece
from atlas.sources import SourceRecord, get_source

INPUTS = (osm_greece.SOURCE_ID, gaps.SOURCE_ID, copernicus_dem.SOURCE_ID, ghsl_built.SOURCE_ID)
# Houses from before the Ottoman conquest belong to the city that ended with it.
LATER = 1430
# Square metres per tree on the grounds of excavations.
DIG = 700

METHOD = (
    "Landmarks are drawn from their published plans, sizes and dates as simple solids. Where only the place or the ground plan is "
    "known, the rest is a plain reconstruction. Today's buildings are OpenStreetMap's outlines, and where it has none, outlines that programs found in pictures from the air (Overture Maps). Their years are estimated: inside "
    "hand-drawn outlines of the town most are taken to be blocks of flats from 1950 to 1995, with a house of one to three floors on "
    "the same lot before, from the year the outlines reach it. Outside them they share out over the years as the built ground that "
    "satellites saw grew there since 1975. Houses before 1834 are laid out by rule between the known streets, as many in each "
    "century as the quarters are thought to have had. Earlier shores are today's without the land that was won from the sea, drawn "
    "by hand. The rock of the Acropolis is shaped from the line of its walls and from heights on its top."
)
UNCERTAINTY = (
    "No single ordinary house before 1950 is evidence of a house in that place, and the years of nearly all houses since then are "
    "estimates. How many people lived inside the walls in antiquity is debated. The lines of the ancient walls are drawn by hand from "
    "what is generally known and can be wrong by a hundred metres, those of the Long Walls by more. The ground is today's, estimated from a model of roofs and "
    "treetops, and can be wrong by several metres. The ancient coast at Phaleron lay farther inland than it is drawn. Small rivers such as the Ilissos and the Eridanos are left out, "
    "because they are too narrow to be seen."
)
ATTRIBUTION = (
    "© OpenStreetMap contributors (ODbL); more buildings from Overture Maps Foundation (ODbL), drawn by Microsoft ML Buildings; heights produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence "
    "and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA, all rights reserved; GHS-BUILT-S R2023A "
    "(European Commission, JRC, CC BY 4.0)"
)


def athens(record: SourceRecord, _files, data_dir: Path, release: str) -> list[VectorSet]:
    with place.visit(place.ATHENS):
        return [_athens(record, data_dir, data_dir / "web" / release)]


def _athens(record: SourceRecord, data_dir: Path, root: Path) -> VectorSet:
    folder = root / record.id
    features = city.osm(data_dir, osm_greece.SOURCE_ID, osm_greece.FILE)
    geography, entries = place.content("geography"), place.content("landmarks")
    surface = ground.heights(terrain.rasters(data_dir, copernicus_dem.SOURCE_ID))
    inland, green, fields = city.land(features)
    digs = modern.digs(features)
    green = [(part, dense) for shape, dense in [*green, *((s, DIG) for s in digs)] for part in place.polygons(shape.difference(rock.edge(geography)))]
    water = shores.sea(features, inland, surface)
    shore = shores.shores(water, geography["fills"])
    first_sea = shore.before(shore.years[0])
    ponds = [p for p in inland if p.area > 6000]
    below = rock.hills(terrain.bare(surface, water), surface, geography)
    ground.write_land(folder / "land.webp", [water, *ponds], [s for s, _ in green], fields)
    earlier = shores.write(folder, shore)

    *_, floors = landmarks.landmarks(entries, features, rock.raised(below, geography))
    above, beside = rock.parted(floors, geography)
    below = ground.levelled(below, beside)
    heights = rock.raised(below, geography, ground.levelled(rock.raised(below, geography), above, margin=12))
    marks, taken, _ = landmarks.landmarks(entries, features, heights)
    squares = [(place.area(s["area"]), place.year(s["from"]), place.year(s["to"]), s) for s in geography["squares"]]
    paved = [s[:3] for s in squares if not s[3].get("green")]
    squares = [s[:3] for s in squares if not s[3].get("houses")]
    ground.write_heights(folder / "ground.webp", heights.all)
    ground.write_heights(folder / "inner.webp", heights.inner)
    lines = landmarks.lines(geography, features, heights, water)
    walls = shapely.union_all([shapely.LineString([p[:2] for p in w["points"]]).buffer(w["width"] / 2 + 4) for w in lines if w["kind"] == "wall" and w["to"] - w["from"] > 60])

    closed = shapely.union_all([rock.edge(geography), *digs])
    rows = modern.outlines(features, {e["osm"] for e in entries if "osm" in e}, closed)
    rows += gaps.missing(rows, data_dir, shapely.union_all([closed, water]))
    low = shapely.union_all([rock.edge(geography).buffer(150), place.area(geography["plaka"])])
    standing = landmarks.cleared(modern.buildings(rows, data_dir, geography, shore, low), [*taken, *squares])
    old = landmarks.cleared(fabric.ancient(geography, first_sea, walls), [*taken, *squares])
    near = shapely.union_all([lots.outlines(geography["later"])[2][1], *(place.area(e["area"]) for e in geography["ancient"])])
    old = landmarks.replaced([*old, *landmarks.cleared(quarters.farms(first_sea, near, fabric.FARMS), taken)], standing)
    houses = [*standing, *old]
    ground.write_cover(folder / "cover.webp", houses, paved, later=LATER)

    middles = np.array([b.shape.centroid.coords[0] for b in standing if b.end == place.NOW])
    starts = np.array([b.start for b in standing if b.end == place.NOW])
    roads = today.ways(features, shapely.prepared.prep(shapely.Polygon()), cKDTree(middles), starts, rail_from=1884, old_from=1900, motorways_from=1962, water=water.buffer(-3), tolerance=1.8)
    for road in roads:
        # A road on land won from the sea came after the land.
        if won := shore.land_since(shapely.LineString(road["points"]).interpolate(0.5, normalized=True)):
            road["from"] = max(road["from"], won)
    avenues = [(shapely.LineString(r["points"]), max(r["from"], 1890) + 8) for r in roads if r["width"] in (13, 11) and np.hypot(*r["points"][0]) < 6000]
    planted = trees.plant(green, avenues, geography, first_sea, rock.edge(geography), houses + city.taken_land(taken))
    tiles = write(folder / "tiles", houses, planted, heights)

    parts = {
        "names": [], "sea": True, "shores": earlier,
        "tiles": tiles, "landmarks": marks, "lines": lines, "ways": [*city.streets(geography["streets"], first_sea.buffer(4)), *roads],
        "quarters": [city.quarter(q, heights) for q in geography["quarters"]],
    }
    records = [record, *(get_source(name) for name in INPUTS)]
    product = city.publish(root, records, parts, title="Athens", method=METHOD, uncertainty=UNCERTAINTY, attribution=ATTRIBUTION)
    print(f"{len(standing):,} houses since 1834, {len(old):,} by rule, {len(planted):,} trees, {len(marks)} landmarks, {len(tiles)} tiles")
    return product


STEPS = {"city": athens}
