"""The monuments of Bagan that OpenStreetMap has as a point without an outline: some two hundred small temples and pagodas.

The reader of the other cities (importers/osm.py) takes lines and areas only, so this one goes over the extract's points by itself.
"""

from __future__ import annotations

import json
from pathlib import Path

import osmium

from atlas.derivations import city
from atlas.derivations.city import place
from atlas.fetch import raw_path
from atlas.importers import osm_myanmar

# A point this close to another one, in metres, is the same monument mapped twice.
SAME = 6.0


def _monument(tags: dict[str, str]) -> bool:
    return tags.get("historic") == "ruins" or tags.get("amenity") == "place_of_worship" or tags.get("building") in ("ruins", "temple")


def points(data_dir: Path) -> list[tuple[str, float, float]]:
    """The id of every point that marks a monument, with its place on the plane. They are kept in data/derived, because reading takes a while."""
    file = city.lock(osm_myanmar.SOURCE_ID).get(osm_myanmar.FILE)
    kept = data_dir / "derived" / f"{place.here().id}-points-{file.sha256[:12]}.json"
    if not kept.exists():
        (west, east), (south, north) = place.to_globe([-place.HALF, place.HALF], [-place.HALF, place.HALF])
        found = []
        for node in osmium.FileProcessor(osmium.io.File(str(raw_path(data_dir, file.sha256)), "pbf"), osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("historic", "amenity", "building")):
            if west < node.lon < east and south < node.lat < north and _monument({t.k: t.v for t in node.tags}):
                found.append([f"n{node.id}", node.lat, node.lon])
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(found))
    out: list[tuple[str, float, float]] = []
    for name, lat, lon in json.loads(kept.read_text()):
        x, y = place.spot([lat, lon])
        if all((x - a) ** 2 + (y - b) ** 2 > SAME**2 for _, a, b in out):
            out.append((name, float(x), float(y)))
    return out
