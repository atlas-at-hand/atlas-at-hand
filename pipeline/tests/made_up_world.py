"""A made-up world in World at War's formats, sent through the real derivation.

Red holds the west (40 W to 10 E) and Blue the east (10 E to 50 E) of a block of land
from 5 N to 40 N, with land that is no area beyond it, to 70 E. An island with a hole
lies at 100 E to 120 E. Two peoples
live in the south-west, one inside the other. Red and Blue fight a war in 1648. It is part of shared/gl-case/ (see test_terrain_tiles.py), so
the web tests draw the same files.
"""

import json
import shutil
from pathlib import Path

from atlas.derivations.world_at_war import states
from atlas.importers import world_at_war as source
from atlas.sources import get_source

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
    "buckets": {"borders": ["-9520", "1600"], "catalogue": ["-9520", "1600"]},
    # Real codes, since the browser knows the names. Vatican City is too small for a place of its own.
    "countries": {"se": ["europe", 20, 22, 4000, 3000], "no": ["europe", 110, -20, 900, 900], "va": ["europe"]},
    "commanders": [{"id": "general-rust", "name": "General Rust", "b": "1600-00-00", "d": "1660-05-01", "ca": "s", "n": 1}],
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
    # A change of Red's capital in 1500, and a seat that Blue shares with it from then on.
    "capitals": [{"name": "Rustburg", "ll": [0, 12], "owner": 0}, {"name": "Crimson", "ll": [-5, 30], "owner": 0},
                 {"name": "Crimson", "ll": [-5, 30], "owner": 1, "role": "Summer seat"}, {"name": "Azure", "ll": [25, 30], "owner": 1}],
    "capitalTimeline": [{"key": "-9520-00-00", "added": [0], "removed": []}, {"key": "0014-08-19", "added": [3], "removed": []},
                        {"key": "1500-00-00", "added": [1, 2], "removed": [0]}],
    "labels": [
        {"t": "Middle Sea", "ll": [0, -10], "cls": "lbl-sea", "minZoom": 0.1, "from": None, "until": None, "anchor": "middle"},
        {"t": "High Pass", "ll": [60, 30], "cls": "lbl-reg lbl-dim lbl-small", "sym": "pass", "minZoom": 3, "from": "1000-00-00", "until": "1800-00-00", "anchor": "middle"},
        # Where the Battle of the River was.
        {"t": "Midway", "ll": [10, 30], "cls": "lbl-reg", "minZoom": 0.1, "from": "1648-00-00", "until": "1649-00-00", "anchor": "end"},
    ],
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


def made_step(**parts):
    """A step as World at War's build writes it, with what is not given left empty."""
    return {"when": "1648-00-00", "countries": None, "body": [], "facts": [], "link": None, "markers": [], "arrows": [],
            "areas": [], "sideNames": None, "moveNames": None, "view": [5, 22, 6000, 4000], **parts}


# Newest first, to check that the order of the list is kept as given.
WARS = [
    {"id": "island-war", "name": "Island War", "sk": "1648-00-00", "ek": "1648-10-24", "tier": "B", "countries": ["no", "se"], "n": 3,
     "cm": ["general-rust"]},
    {"id": "old-feud", "name": "Old feud", "sk": "-9520-00-00", "ek": "9999-00-00", "tier": "C", "countries": ["se", "va"], "n": 0,
     "ca": "s", "end": "ongoing"},
]
CATALOGUE = {
    "-9520": {"old-feud": {"summary": "", "steps": []}},
    "1600": {"island-war": {"summary": "", "steps": [
        {"t": "Red marches", "d": "March 1648", "w": "1648-03-00", "m": ["general-rust"]},
        {"t": "Blue sails", "d": "June 1648", "w": "1648-06-00", "c": ["no"]},
        {"t": "The island is Blue", "d": "24 October 1648", "w": "1648-10-24", "m": ["general-rust"]},
    ]}},
}
WAR_FILES = {
    "island-war": {
        "id": "island-war", "name": "Island War", "start": "1648", "end": "1648-10-24", "tier": "B",
        "summary": "Red and Blue fight over the island.",
        "sides": [{"id": "r", "name": "The Reds", "ink": "red", "polities": [0], "moves": "Red moves", "success": None},
                  {"id": "b", "name": "The Blues", "ink": "blue", "polities": [1], "moves": None, "success": "Blue success"}],
        "notes": ["Nobody wrote this down."],
        "sources": [{"title": "A book"}, {"title": "A page", "url": "https://example.org/war"}],
        "steps": [
            # In March, Blue does not hold the island yet, though it does at the end of the year.
            made_step(title="Red marches", date="March 1648", borders="1648-03-00", body=["Red crosses the river.", "Blue waits."],
                      facts=[["Red commander", "General Rust"]], link={"href": "#/war/old-feud", "text": "The old feud"},
                      markers=[{"kind": "battle", "side": "r", "name": "Battle of the River", "date": "3 March 1648",
                                "text": "Red won.", "ll": [10, 30], "lp": "r"}],
                      arrows=[{"side": "r", "phase": 1, "line": [[-10, 15], [0, 14], [20, 15]], "label": "Rust", "lab": [5, 11]},
                              {"side": "b", "phase": 2, "line": [[40, 30], [25, 30]], "label": None}],
                      areas=[{"style": "occupied", "side": "r", "label": None, "atoms": [1]},
                             {"style": "gained", "side": None, "label": "A free zone", "atoms": [],
                              "rings": [[[-35, 8], [-25, 8], [-25, 18], [-35, 18], [-35, 8]]]},
                             {"style": "front", "side": "b", "label": None, "atoms": [], "lines": [[[30, 8], [30, 38]]]}]),
            made_step(title="Blue sails", date="June 1648", borders="1648-06-00", view=[110, -20, 4000, 4000],
                      battle={"id": "x", "name": "The landing", "url": "https://example.org/landing"}),
            made_step(title="The island is Blue", date="24 October 1648", when="1648-10-24", borders="1648-10-24", outcome=True,
                      view=[110, -20, 4000, 4000], before="1647-99-99", changes=[{"side": "b", "atoms": [2], "from": -1, "to": 1, "lost": "r"}]),
        ],
    },
    "old-feud": {"id": "old-feud", "name": "Old feud", "start": "c. -480", "end": "ongoing", "tier": "C",
                 "summary": "They never liked each other.", "sides": [], "notes": [], "sources": [], "steps": []},
}
COMMANDER_FILES = {
    "general-rust": {
        "id": "general-rust", "name": "General Rust", "summary": "Rust led the Reds.", "notes": ["Nobody knows the first name."],
        "sources": [{"title": "A life", "url": "https://example.org/rust"}],
        "trips": [
            # Between the first step and the last, by land and back by sea.
            made_step(title="The way home", date="July 1648", when="1648-07-00", borders="1648-07-00", body=["Rust goes home."],
                      view=[0, 10, 6000, 4000],
                      journey=[{"by": "land", "line": [[20, 15], [5, 20], [-10, 15]]}, {"by": "sea", "line": [[-10, 15], [0, -5], [20, 5]]}]),
        ],
    },
}


def write_world(release_dir: Path, work: Path) -> None:
    """Derive the made-up world in `work`, and add it to a release. The catalogue is left to the caller."""
    files = {source.NEAR: NEAR, source.FAR: FAR, source.BORDERS: BORDERS, source.LABELS: LABELS, source.PEOPLES: PEOPLES, source.WARS: WARS,
             **{source.war_file(name): war for name, war in WAR_FILES.items()},
             **{source.bucket_file(name): chunk for name, chunk in CHUNKS.items()},
             **{source.catalogue_file(name): chunk for name, chunk in CATALOGUE.items()},
             **{source.commander_file(name): person for name, person in COMMANDER_FILES.items()}}
    built = work / "built"
    for name, value in files.items():
        path = built / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
    record = get_source(source.SOURCE_ID).model_copy(update={"id": NAME})
    states(record, built, work, "case")
    made = work / "web" / "case"
    for folder in (NAME, "vectors"):
        shutil.copytree(made / folder, release_dir / folder, dirs_exist_ok=True)
