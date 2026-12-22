"""The sea, the harbour, the Almendares and the reservoirs of Havana in every age.

Today's coast is OpenStreetMap's coastline, and the rivers and lakes are its water areas. Earlier water is today's with
the land that was won from the sea since (`fills` in content/havana/geography.yaml): the strip behind the seawall of the
Malecón, the wharves of the harbour, and the marsh where the cathedral stands. Nearly every lake around Havana is a
reservoir or an old quarry, so all of them are dry ground before the year `lakes`.
"""

from __future__ import annotations

import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.hue.water import Change
from atlas.importers.osm import Feature

# Smaller water of today is tanks and quarry ponds, which would show as specks.
SMALLEST = 2_500


def today(sea: BaseGeometry, inland: list) -> BaseGeometry:
    """The sea with the harbour, the Almendares and the lakes that are large enough to read as water."""
    return shapely.union_all([sea, *(p for p in inland if p.area > SMALLEST)]).buffer(2).buffer(-2)


def fills(entries: list[dict], sea: BaseGeometry) -> list[Change]:
    """Land that was water until its `year`. `band` keeps only what lies within that many metres of today's sea."""
    out = []
    for entry in entries:
        shape = place.area(entry["area"])
        if band := entry.get("band"):
            shape = shape.intersection(sea.buffer(band))
        shape = shape.difference(sea)
        shapely.prepare(shape)
        out.append(Change(shape, place.here().first, place.year(entry["year"]), wet=True))
    return out


def lakes(features: list[Feature], whole: BaseGeometry, year: int) -> Change:
    """The reservoirs and quarry ponds, which were dry ground until `year`. Rivers and the sea are not among them."""
    found = [place.plane(f.shape) for f in features
             if f.shape.geom_type.endswith("Polygon") and f.tags.get("natural") == "water" and f.tags.get("water") not in ("river", "canal")]
    return Change(shapely.union_all([shapely.make_valid(s) for s in found]).buffer(4).intersection(whole), place.here().first, year, wet=False)


def changes(geography: dict, features: list[Feature], whole: BaseGeometry, sea: BaseGeometry) -> list[Change]:
    return [*fills(geography["fills"], sea), lakes(features, whole.difference(sea.buffer(5)), place.year(geography["lakes"]))]


def land_since(made: list[Change], at: shapely.Point) -> int | None:
    """The year by which a place was land, if it was once water."""
    return max((c.end for c in made if c.wet and c.shape.contains(at)), default=None)
