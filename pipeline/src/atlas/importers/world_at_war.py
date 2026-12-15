"""World at War's map data, built from world-at-war/ in this repository.

Its build checks content/ and writes the files its own site loads, which are read here.
atoms.topo.json and atoms-far.json are one TopoJSON topology cut in two: the second
file's arcs follow the first one's, and its shapes fill in the placeholders. Border
changes come in files by date, which borders.json lists.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from atlas.chronology import Era, from_era
from atlas.paths import REPO

SOURCE_ID = "world-at-war"
FOLDER = REPO / "world-at-war"

NEAR, FAR = "atoms.topo.json", "atoms-far.json"
BORDERS, LABELS, PEOPLES, WARS = "borders.json", "labels.json", "peoples.json", "wars.json"


def bucket_file(bucket: str) -> str:
    return f"borders/{bucket}.json"


def war_file(war_id: str) -> str:
    return f"wars/{war_id}.json"


def catalogue_file(bucket: str) -> str:
    return f"catalogue/{bucket}.json"


def commander_file(commander_id: str) -> str:
    return f"commanders/{commander_id}.json"


def build() -> Path:
    """Run World at War's checks and build, and return the folder with its data files."""
    if not (FOLDER / "node_modules").exists():
        raise FileNotFoundError("run `npm ci --ignore-scripts` in world-at-war/ first")
    # Content that fails a check stops here. $WAW_CONTENT would point the build at other content.
    env = {name: value for name, value in os.environ.items() if name != "WAW_CONTENT"}
    subprocess.run(["node", "tools/build.mjs"], cwd=FOLDER, env=env, check=True)
    return FOLDER / "dist" / "data"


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


def key_date(key: str) -> float:
    """A date key as a number that sorts as dates do: the astronomical year, with month and day behind the point.

    24 October 1648 is 1648.1024, the same day in 480 BCE -478.8976, and the end of 1648 is 1648.9999.
    """
    # Only the month and the day stand open as 99. A year can hold 99 as well.
    year = key_year(re.sub(r"-99(?=(-\d\d)?$)", "-00", key))
    return round(year + int(key[-5:-3]) / 100 + int(key[-2:]) / 10_000, 4)


def join_topology(near: dict, far: dict) -> dict:
    """The whole topology, arc for arc, from its two files."""
    objects = {name: list(value["geometries"]) for name, value in near["objects"].items()}
    for index, shape in far["atoms"]:
        objects["atoms"][index] = {**objects["atoms"][index], **shape}
    for name in ("world", "lakes", "rivers"):
        objects[name] += far[name]
    return {"transform": near["transform"], "arcs": near["arcs"] + far["arcs"], "objects": objects}
