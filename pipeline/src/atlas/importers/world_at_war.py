"""World at War's built map data: who held which land on any date since 3000 BCE.

The files are the ones its site loads. atoms.topo.json and atoms-far.json are one
TopoJSON topology cut in two: the second file's arcs follow the first one's, and
its shapes fill in the placeholders. Border changes come in files by date.
The atlas takes over World at War's content and build in step 5 of
docs/plan-webgl-and-world-at-war.md, and this module goes then.
"""

from __future__ import annotations

import re

from atlas.chronology import Era, from_era
from atlas.fetch import Download

SOURCE_ID = "world-at-war-2026-12-14"
SITE = "https://matsakelarsson.github.io/world-at-war/data/"

# The start of each border file, as B.buckets.borders in borders.json lists them.
BUCKETS = (
    *(f"-{start}" for start in (7000, 7100, 7300, 7500, *range(7600, 10000, 100))),
    "0000", "0100", "0200", "0300", "0400", "0500", "0600", "0641", "0698", "0700", "0800", "0900",
    "1000", "1100", "1200", "1243", "1300", "1400", "1500", "1540", "1600", "1649", "1700", "1756",
    "1800", "1822", "1855", "1885", "1900", "1918", "1939", "1949", "1994", "2000",
)
NEAR, FAR = "atoms.topo.json", "atoms-far.json"
BORDERS, LABELS, PEOPLES = "borders.json", "labels.json", "peoples.json"


def bucket_file(bucket: str) -> str:
    return f"borders/{bucket}.json"


DOWNLOADS = [
    Download(name, SITE + name, None)
    for name in (NEAR, FAR, BORDERS, LABELS, PEOPLES, *(bucket_file(bucket) for bucket in BUCKETS))
]

_KEY = re.compile(r"^(-?)(\d{4})-(\d{2})-(\d{2})$")


def key_year(key: str) -> int:
    """The astronomical year of a date key.

    World at War writes a year before 1 as "-" and 10000 minus the year, so that
    keys sort as text: "-9520-00-00" is 480 BCE.
    """
    match = _KEY.match(key)
    if match is None:
        raise ValueError(f"not a date key: {key!r}")
    before, digits, month, day = match.groups()
    if (int(month), int(day)) > (12, 31):
        raise ValueError(f"{key!r} is the end of a period, not a date")
    return from_era(10000 - int(digits), Era.BCE) if before else from_era(int(digits), Era.CE)


def join_topology(near: dict, far: dict) -> dict:
    """The whole topology, arc for arc, from its two files."""
    objects = {name: list(value["geometries"]) for name, value in near["objects"].items()}
    for index, shape in far["atoms"]:
        objects["atoms"][index] = {**objects["atoms"][index], **shape}
    for name in ("world", "lakes", "rivers"):
        objects[name] += far[name]
    return {"transform": near["transform"], "arcs": near["arcs"] + far["arcs"], "objects": objects}
