"""The dated roads of OpenHistoricalMap: every way of a class of road that has a start, with its line and its tags.

The project's servers give what the map holds today, so the stored files are the only copy of what the atlas used.
Quirks are in .claude/skills/source-import/SKILL.md.
"""

from __future__ import annotations

import gzip
import json
import re
import shutil
import urllib.parse
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from atlas.fetch import USER_AGENT, Download

SOURCE_ID = "openhistoricalmap-roads-2026"
CLASSES = ("motorway", "trunk", "primary", "secondary")

_SERVER = "https://overpass-api.openhistoricalmap.org/api/interpreter"
# Terms that some mappers name for single roads and that the atlas does not take.
_CLOSED = re.compile(r"\bNC\b|\bND\b|permission|all rights reserved", re.I)


def _query(kind: str) -> str:
    return f'[out:json][timeout:300];way["highway"="{kind}"]["start_date"];out tags geom qt;'


def _ask(kind: str, target: Path) -> None:
    """The server's answer as it compresses it, which is a tenth of its size."""
    request = urllib.request.Request(
        _SERVER, urllib.parse.urlencode({"data": _query(kind)}).encode(), {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=600) as answer, target.open("wb") as file:
        if answer.headers.get("Content-Encoding") != "gzip":
            raise RuntimeError(f"{kind}: the server did not compress its answer")
        shutil.copyfileobj(answer, file)
    # A query that ran out of time still answers with 200, and says so at its end.
    if remark := _read(target).get("remark"):
        raise RuntimeError(f"{kind}: {remark}")


DOWNLOADS = [Download(f"{kind}.json.gz", f"{_SERVER}?data={urllib.parse.quote(_query(kind))}", None, write=partial(_ask, kind)) for kind in CLASSES]


@dataclass(frozen=True)
class Dated:
    kind: str
    # Years as the source writes them, negative for BCE.
    start: int
    end: int | None
    name: str | None
    line: tuple[tuple[float, float], ...]


def _read(path: Path) -> dict:
    with gzip.open(path, "rt") as file:
        return json.load(file)


def year(date: str | None) -> int | None:
    """The year of a date such as 1926-11-11, 0090 or -0312."""
    found = re.match(r"(-?\d{4})(?:-|$)", date or "")
    return int(found[1]) if found else None


def read_roads(path: Path) -> Iterator[Dated]:
    for way in _read(path)["elements"]:
        tags = way["tags"]
        start = year(tags.get("start_date"))
        line = tuple((point["lon"], point["lat"]) for point in way.get("geometry", ()) if point)
        if start is None or len(line) < 2 or _CLOSED.search(tags.get("license", "")):
            continue
        yield Dated(tags["highway"], start, year(tags.get("end_date")), tags.get("name") or tags.get("ref"), line)
