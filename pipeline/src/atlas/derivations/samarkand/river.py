"""The Zarafshan, the Siab, the Dargom and the canals of the oasis of Samarkand, and the water that came later.

OpenStreetMap maps the Zarafshan as areas of water and the Siab, the Dargom and the canals as lines, which become
strips of the widths in content/samarkand/geography.yaml. All of them are water at all dates: the canals of the oasis
are much older than any map, though not each of today's. Ponds, fish ponds and reservoirs came in the 20th century, and
the rowing canal at Konigil later (damascus/river.py makes the ages).
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.shores import Waters
from atlas.derivations.damascus import river as damascus
from atlas.importers.osm import Feature

# Water that is smaller than this, in square metres, is a pool or a tank.
SMALLEST = 4000


def _lines(features: list[Feature], river: dict) -> tuple[list, list]:
    """The open and the covered strips of the running water of today."""
    main, named, widths = set(river["main"]["names"]), river["named"], river["widths"]
    open_, covered = [], []
    for f in features:
        kind = f.tags.get("waterway")
        if kind not in widths or not f.shape.geom_type.endswith("LineString"):
            continue
        name = f.tags.get("name")
        width = river["main"]["width"] if name in main else named.get(name, widths[kind])
        strip = place.plane(f.shape).buffer(width / 2, cap_style="round")
        hidden = f.tags.get("tunnel") in ("culvert", "yes") or f.tags.get("covered") == "yes" or f.tags.get("layer", "0").startswith("-")
        (covered if hidden else open_).append(strip)
    return open_, covered


def today(features: list[Feature], inland: list[shapely.Polygon], river: dict, rowing: BaseGeometry) -> tuple[BaseGeometry, BaseGeometry, BaseGeometry]:
    """The open running water of today, what runs in pipes, and all water of today that is large enough to read as water."""
    window = shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
    open_, covered = _lines(features, river)
    rivers = [shapely.make_valid(place.plane(f.shape)) for f in features
              if f.tags.get("water") in ("river", "stream") and f.shape.geom_type.endswith("Polygon")]
    running = shapely.union_all([*open_, *rivers]).intersection(window).difference(rowing)
    piped = shapely.union_all(covered).intersection(window).difference(running)
    ponds = [p for p in inland if p.area > SMALLEST and not running.contains(p.representative_point())]
    return running, piped, shapely.union_all([running, *ponds, rowing]).intersection(window)


def waters(geography: dict, running: BaseGeometry, piped: BaseGeometry, whole: BaseGeometry, rowing: BaseGeometry) -> Waters:
    """Today's water and that of each age, without the rowing canal before it was dug."""
    found = damascus.waters(geography, running, piped, whole)
    since = place.year(geography["river"]["rowing"])
    ages = [(until, shape.difference(rowing) if until < since else shape) for until, shape in found.ages]
    if since > ages[-1][0]:
        ages.append((since - 1, found.today.difference(rowing)))
    return Waters(found.today, ages)
