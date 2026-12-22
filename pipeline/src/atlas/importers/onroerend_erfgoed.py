"""The listed buildings of Bruges and Damme with the century each is from: the inventory of built heritage of the
Flemish heritage agency (Inventaris Onroerend Erfgoed).

Its map service gives the outline of every building, but no dates. Its web interface gives the buildings of a
municipality for one term of its list of dates ("17de eeuw", "tweede helft 19de eeuw"), 50 to a page, so the atlas asks
for each term and stores which buildings have it (`dates.json`). A wider term also returns the buildings of the narrower
ones below it. A building has the dates of all its parts, such as a core of the 15th century and a front of the 19th.
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path

import shapely
from shapely.geometry import shape

from atlas.fetch import USER_AGENT, Download

SOURCE_ID = "onroerend-erfgoed-bruges-2026"
SITE = "https://inventaris.onroerenderfgoed.be/erfgoedobjecten"
MUNICIPALITIES = ("Brugge", "Damme")
# South, west, north and east of the ground with listed buildings.
BOX = (51.095, 3.035, 51.345, 3.425)
OUTLINES = ("https://geo.onroerenderfgoed.be/geoserver/vioe_geoportaal/wfs?service=WFS&version=2.0.0&request=GetFeature"
            "&typeNames=vioe_geoportaal:bouwkundig_element&outputFormat=application/json&srsName=EPSG:4326"
            f"&bbox={','.join(map(str, BOX))},urn:ogc:def:crs:EPSG::4326&sortBy=erfgoed_id")
# The numbers of the inventory's terms, with the years each spans.
_CENTURIES = {c: ((c - 1) * 100, c * 100) for c in range(11, 22)}
_ORDER = ("eerste helft", "eerste kwart", "tweede kwart", "tweede helft", "derde kwart", "vierde kwart")
_SPANS = ((0, 50), (0, 25), (25, 50), (50, 100), (50, 75), (75, 100))
# From the 11th to the 13th century the list has no quarters at first, so its numbers do not run evenly.
_FIRST = {13: 1025, 14: 1031, 15: 1037, 16: 1043, 17: 1049, 18: 1055, 19: 1061}
TERMS: dict[int, tuple[int, int]] = {
    **_CENTURIES,
    1021: (1000, 1050), 1022: (1050, 1100), 1023: (1100, 1150), 1024: (1150, 1200),
    **{first + i: ((century - 1) * 100 + a, (century - 1) * 100 + b) for century, first in _FIRST.items() for i, (a, b) in enumerate(_SPANS)},
    1067: (1900, 1950), 1068: (1900, 1914), 1069: (1914, 1918), 1070: (1918, 1940), 1071: (1940, 1945),
    1072: (1950, 2000), 1073: (1945, 2000), 1074: (1975, 2000), 1075: (2000, 2026), 1076: (2000, 2025),
}


def _ask(url: str) -> tuple[list[dict], int]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        total = re.search(r"/(\d+)$", answer.headers.get("Content-Range", ""))
        return json.load(answer), int(total.group(1)) if total else 0


def _dates(target: Path) -> None:
    """The numbers of the buildings that have each term, with a pause between the requests."""
    out: dict[str, list[int]] = {}
    for term in TERMS:
        found: set[int] = set()
        for municipality in MUNICIPALITIES:
            page, total = 1, 1
            while (page - 1) * 50 < total:
                answer, total = _ask(f"{SITE}?gemeente={municipality}&datering={term}&per_pagina=50&pagina={page}")
                found.update(entry["id"] for entry in answer)
                page += 1
                time.sleep(0.3)
        out[str(term)] = sorted(found)
    target.write_text(json.dumps(out))


DOWNLOADS = [
    Download("outlines.geojson", OUTLINES, None),
    Download("dates.json", f"{SITE}?gemeente={'+'.join(MUNICIPALITIES)}&datering=<each term>&per_pagina=50", None, _dates),
]


def buildings(outlines: Path, dates: Path) -> list[tuple[int, str, shapely.Geometry, list[tuple[int, int]]]]:
    """The number, name and outline (longitude and latitude) of each building, and the spans of years it is dated to,
    from the earliest. A span is left out where a narrower one lies within it."""
    of: dict[int, list[tuple[int, int]]] = {}
    for term, ids in json.loads(dates.read_text()).items():
        for number in ids:
            of.setdefault(number, []).append(TERMS[int(term)])
    out = []
    for feature in json.loads(outlines.read_text())["features"]:
        known = feature["properties"]
        spans = set(of.get(known["erfgoed_id"], []))
        kept = sorted(s for s in spans if not any(o != s and s[0] <= o[0] and o[1] <= s[1] for o in spans))
        out.append((known["erfgoed_id"], known["naam"] or "", shapely.make_valid(shape(feature["geometry"])), kept))
    return out
