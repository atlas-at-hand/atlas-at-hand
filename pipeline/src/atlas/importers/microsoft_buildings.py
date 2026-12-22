"""Outlines of buildings that Microsoft's programs found in pictures from the air and from satellites (GlobalMLBuildingFootprints).

The world is cut into squares by quadkey (level 9, about 70 km wide near the tropics) and by country, one gzipped file of
GeoJSON lines each. https://github.com/microsoft/GlobalMLBuildingFootprints links the list of all files,
dataset-links.csv. To add a city, give it a line in FILES, from that list, and a source record. Quirks are in the
source-import skill.
"""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from pathlib import Path

import shapely

from atlas.fetch import Download

_ROOT = "https://bfppub.z5.web.core.windows.net"
_RUN = "4b4e6876-7466-49a9-940f-834dab87ccde"


def name(quadkey: str) -> str:
    return f"{quadkey}.csv.gz"


def _file(release: str, country: str, quadkey: str, part: int) -> Download:
    return Download(name(quadkey), f"{_ROOT}/{release}/global-buildings.geojsonl/RegionName={country}/quadkey={quadkey}/part-{part:05}-{_RUN}.c000.csv.gz", None)


HAVANA = "microsoft-buildings-havana-2026"
# The release, the country and the number of each square's part. North of these two squares is only sea.
FILES = {HAVANA: ("2026-11-12", "Cuba", {"032023230": 62, "032023231": 167})}
DOWNLOADS = {source_id: [_file(release, country, quadkey, part) for quadkey, part in parts.items()]
             for source_id, (release, country, parts) in FILES.items()}


def read(path: Path, box: tuple[float, float, float, float]) -> Iterator[shapely.Polygon]:
    """The outlines whose first corner lies in a box of west, south, east and north, in longitude and latitude.

    A height or a confidence is refused, because the files read so far have none and nobody has judged them.
    """
    west, south, east, north = box
    with gzip.open(path, "rt", encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            shell, *holes = row["geometry"]["coordinates"]
            if not (west <= shell[0][0] <= east and south <= shell[0][1] <= north):
                continue
            if any(value is not None for value in row["properties"].values()):
                raise ValueError(f"{path.name}: an outline has {row['properties']}, which this importer drops")
            yield shapely.Polygon(shell, holes)
