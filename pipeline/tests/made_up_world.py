"""A made-up world in World at War's formats, sent through the real derivation.

Red holds the west (40 W to 10 E) and Blue the east (10 E to 50 E) of a block of land
from 5 N to 40 N, with land that is no area beyond it, to 70 E. An island with a hole
lies at 100 E to 120 E. Two peoples
live in the south-west, one inside the other. It is part of shared/gl-case/ (see test_terrain_tiles.py), so
the web tests draw the same files.
"""

import hashlib
import json
import shutil
from pathlib import Path

from atlas.derivations.world_at_war import states
from atlas.fetch import LockedFile, SourceLock, raw_path
from atlas.importers import world_at_war as source
from atlas.sources import get_source

BUCKETS = ("-9520", "1600")
NAME = "made-up-world"


def arc(*points):
    """Longitudes and latitudes as TopoJSON steps from -180, -90."""
    last, steps = (-180, -90), []
    for point in points:
        steps.append([point[0] - last[0], point[1] - last[1]])
        last = point
    return steps


def polygon(*rings, **properties):
    return {"type": "Polygon", "arcs": list(rings), "properties": properties}


NEAR = {
    "type": "Topology",
    "transform": {"scale": [1, 1], "translate": [-180, -90]},
    "arcs": [
        arc((10, 40), (10, 5)),
        arc((10, 5), (-40, 5), (-40, 40), (10, 40)),
        arc((10, 40), (50, 40)),
        arc((50, 40), (50, 5)),
        arc((50, 5), (10, 5)),
        arc((50, 40), (70, 40), (70, 5), (50, 5)),
        arc((-20, 20), (-20, 26), (-12, 26), (-12, 20), (-20, 20)),
        arc((-30, 30), (0, 32)),
    ],
    "objects": {
        "atoms": {"type": "GeometryCollection", "geometries": [
            polygon([0, 1], id="west"), polygon([-1, 2, 3, 4], id="east"), {"type": None, "properties": {"id": "island"}},
        ]},
        "world": {"type": "GeometryCollection", "geometries": [polygon([-4, 5])]},
        "lakes": {"type": "GeometryCollection", "geometries": [polygon([6], r=0, w=0)]},
        "rivers": {"type": "GeometryCollection", "geometries": [
            {"type": "MultiLineString", "arcs": [[7]], "properties": {"name": "Long", "r": 0}}]},
    },
}
FAR = {
    "arcs": [
        arc((100, -10), (100, -29), (120, -29), (120, -10), (100, -10)),
        arc((108, -18), (112, -18), (112, -22), (108, -22), (108, -18)),
        arc((30, 20), (31, 21), (32, 20), (30, 20)),
        arc((20, 10), (24, 10)),
    ],
    "atoms": [[2, {"type": "Polygon", "arcs": [[8], [9]]}]],
    "world": [],
    "lakes": [polygon([10], r=9)],
    "rivers": [{"type": "LineString", "arcs": [11], "properties": {"name": "Short", "r": 0, "w": 1}}],
}
BORDERS = {
    "polities": [
        {"id": "red", "name": "Red", "color": "#e07060", "ink": "red", "countries": [], "auto": False},
        {"id": "blue", "name": "Blue", "color": "#6080e0", "ink": "blue", "names": [["1700-00-00", "Old Blue"]]},
    ],
    "keys": ["-9520-00-00", "0014-08-19", "1648-10-24", "1900-01-01"],
    "buckets": {"borders": list(BUCKETS)},
}
CHUNKS = {
    "-9520": {"start": 0, "base": [-1, -1, -1], "entries": [
        {"d": "480 BCE", "s": "Red takes everything.", "c": [0, 0, 1, 0]},
        {"d": "19 August 14", "s": "Blue takes the east.", "c": [1, 1]},
    ]},
    "1600": {"start": 2, "base": [0, 1, -1], "entries": [
        {"d": "24 October 1648", "s": "Blue settles the island.", "c": [2, 1]},
        {"d": "1 January 1900", "s": "Blue takes the west.", "c": [0, 1]},
    ]},
}
LABELS = {
    "water": [{"periods": [["1850-00-00", None]]}, {"periods": [[None, "1850-00-00"]]}],
    "marshes": [{"kind": "marsh", "from": None, "until": "1800-00-00", "rings": [[[35, 10], [45, 10], [45, 18], [35, 18], [35, 10]]]}],
}
PEOPLES = {"peoples": [
    # Listed first, but drawn on top, since it is smaller.
    {"id": "small", "name": "Small people", "color": "#cfe0f0", "note": "They live among the large people.",
     "sources": [{"title": "A book"}], "ranges": [{"k": "0500-00-00", "e": "1500-00-00", "rings": [[[-64, -44], [-56, -44], [-56, -36], [-64, -36]]]}]},
    {"id": "large", "name": "Large people", "color": "#f3cbd3", "note": "", "sources": [],
     # The second ring is a hole.
     "ranges": [{"k": "-9520-00-00", "e": "1500-00-00", "rings": [
         [[-90, -60], [-30, -60], [-30, -20], [-90, -20]], [[-85, -55], [-70, -55], [-70, -40], [-85, -40]]]}],
     "moves": [{"k": "1000-00-00", "e": "1100-00-00", "path": [[-150, 0], [-110, 0]]}]},
], "lines": [{
    "id": "t", "name": "Treaty", "colors": ["#f3cbd3", "#e5e3c8"], "periods": [["1884-11-15", "1910-05-14"]],
    "lines": [[[-30, -20], [0, -20]]],
}]}


def write_world(release_dir: Path, work: Path, monkeypatch) -> None:
    """Derive the made-up world in `work`, and add it to a release. The catalogue is left to the caller."""
    monkeypatch.setattr(source, "BUCKETS", BUCKETS)
    files = {source.NEAR: NEAR, source.FAR: FAR, source.BORDERS: BORDERS, source.LABELS: LABELS, source.PEOPLES: PEOPLES,
             **{source.bucket_file(name): chunk for name, chunk in CHUNKS.items()}}
    locked = []
    for name, value in files.items():
        data = json.dumps(value).encode()
        digest = hashlib.sha256(data).hexdigest()
        path = raw_path(work, digest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        locked.append(LockedFile(name=name, url="https://example.org/" + name, md5=None, md5_verified=False,
                                 sha256=digest, size=len(data), retrieved_on="2026-12-15"))
    record = get_source(source.SOURCE_ID).model_copy(update={"id": NAME})
    states(record, SourceLock(source_id=NAME, files=tuple(locked)), work, "case")
    made = work / "web" / "case"
    for folder in (NAME, "vectors"):
        shutil.copytree(made / folder, release_dir / folder, dirs_exist_ok=True)
