"""The houses of Machu Picchu and the Inca sites around it, and of the farmers who lived on its terraces before 1911.

OpenStreetMap draws most of the citadel's houses as ruins, and those of Wiñay Wayna, Intipata and other sites as
buildings inside their archaeological areas. Each stands with a roof of thatch from the year its site was built until
some decades after it emptied, and as walls without a roof since. How long the roofs lasted is an estimate. Houses that
OpenStreetMap leaves out, and the farmers' huts, are drawn by hand in content/machu_picchu/geography.yaml.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, clean, roofed
from atlas.importers.osm import Feature

# Steep thatch: metres of rise for each metre in from the eaves.
THATCH = 1.2
# The thatch fell in between these years after the site emptied.
ROOFS_FALL = (1550, 1600)
WALL = 0.7


def sites(features: list[Feature], geography: dict) -> list[tuple[str, BaseGeometry, int]]:
    """The Inca sites, each with its area and the year it was built."""
    areas = {f.id: place.plane(f.shape) for f in features if f.shape.geom_type.endswith("Polygon")}
    out = []
    for entry in geography["sites"]:
        shape = shapely.make_valid(areas[entry["osm"]]) if "osm" in entry else place.area(entry["area"])
        out.append((entry["name"], shape.buffer(entry.get("around", 15)), place.year(entry["from"])))
    return out


def inca(features: list[Feature], geography: dict, taken: set[str], seed: int = 1450) -> list[Building]:
    """The houses of the Inca sites: whole with thatch, then walls without a roof."""
    rng = np.random.default_rng(seed)
    found = sites(features, geography)
    tree = shapely.STRtree([shape for _, shape, _ in found])
    out = []
    seen = set()
    for f in features:
        if f.id in taken or f.id in seen or "building" not in f.tags or not f.shape.geom_type.endswith("Polygon"):
            continue
        seen.add(f.id)
        for shape in shapely.get_parts(place.plane(f.shape)):
            hits = tree.query(shape.centroid, predicate="within")
            if not len(hits):
                continue
            start = found[int(hits[0])][2] + int(rng.integers(0, 30))
            out += house(shape, start, rng)
    for entry in geography["houses"]:
        x, y = place.spot(entry["at"])
        width, depth = entry["size"]
        shape = place.rectangle(x, y, width, depth, entry.get("turn", 0))
        out += house(shape, place.year(entry["from"]) + int(rng.integers(0, 20)), rng)
    return out


def house(shape: shapely.Polygon, start: int, rng: np.random.Generator) -> list[Building]:
    """A house with thatch, and its walls once the roof is gone."""
    outline = clean(shape, 0.3)
    if outline is None or outline.area < 6:
        return []
    fall = int(rng.integers(*ROOFS_FALL))
    tall = float(rng.uniform(3.0, 3.8))
    seed = int(rng.integers(1, 32000))
    out = [roofed(Building(outline, "inca", tall, start, fall, seed=seed, paved=False), THATCH)]
    walls = clean(outline.difference(outline.buffer(-WALL, join_style="mitre")), 0.2)
    if walls is not None and walls.geom_type == "Polygon":
        out.append(Building(walls, "inca", tall * 0.95, fall, place.NOW, seed=seed, paved=False))
    return out


def farms(geography: dict, seed: int = 1880) -> list[Building]:
    """The huts of the farmers on the terraces, of field stone and thatch, in their years."""
    rng = np.random.default_rng(seed)
    out = []
    for entry in geography["farms"]:
        x, y = place.spot(entry["at"])
        width, depth = entry["size"]
        shape = place.rectangle(x, y, width, depth, entry.get("turn", 0))
        out.append(roofed(Building(shape, "hut", float(rng.uniform(2.4, 2.9)), place.year(entry["from"]), place.year(entry["to"]),
                                   seed=int(rng.integers(1, 32000)), paved=False), THATCH))
    return out
