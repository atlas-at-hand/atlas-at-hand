"""Today's buildings of Mosul, with the years they were built.

Their outlines come from Overture Maps, as Baghdad's do (baghdad/modern.py). On the mounds of Nineveh the programs that drew
them took ruins and walls for houses, so there only what OpenStreetMap has as a house stays. In the old town, which the war of
2016 and 2017 left in ruins, a share of the houses of today was built again after it (`destroyed` in geography.yaml).
"""

from __future__ import annotations

from pathlib import Path

import shapely
from shapely.prepared import prep

from atlas.derivations.baghdad import modern as baghdad
from atlas.derivations.city import place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import dice
from atlas.importers.osm import Feature

SOURCE_ID = "overture-nineveh-2026"
# The years in which houses were built again after the war.
REBUILT = (2018, 2026)
# The height of a block of old houses that is drawn as one, in metres.
JOINED = 7.5


def outlines(data_dir: Path, features: list[Feature], taken: set[str], geography: dict) -> list[today.Outline]:
    """Overture's outlines, on the mounds only those that OpenStreetMap has too."""
    rows = baghdad.outlines(data_dir, features, taken, SOURCE_ID)
    site = prep(shapely.union_all([place.area(points) for points in geography["site"]]))
    known = {f.id for f in features if f.tags.get("building") not in (None, "ruins")}
    return [r for r in rows if not site.contains(r.middle) or r.name.split(".")[0] in known]


def buildings(rows: list[today.Outline], data_dir: Path, geography: dict) -> list[Building]:
    out = baghdad.buildings(rows, data_dir, geography)
    areas = [(prep(place.area(e["area"])), e["share"]) for e in geography["destroyed"]]
    old = prep(shapely.union_all([place.area(points) for points in geography["later"][0]["areas"]]))
    for b, row in zip(out, rows, strict=True):
        if b.kind == "hall" and row.tags["building"] == "yes" and old.contains(row.middle):
            # The programs drew a whole block of the old town as one building.
            b.kind, b.height = "dusty", min(b.height, JOINED)
        middle = b.shape.centroid
        share = next((share for area, share in areas if area.contains(middle)), 0)
        rng = dice(f"rebuilt {b.seed} {middle.x:.0f} {middle.y:.0f}")
        if share and rng.random() < share:
            b.start = max(b.start, int(rng.integers(*REBUILT)))
    return out
