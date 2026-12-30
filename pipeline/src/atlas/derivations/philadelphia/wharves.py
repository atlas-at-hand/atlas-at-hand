"""The wharves and piers of the Delaware, the railways on posts and the yards of tracks, laid out by rule.

From the 1680s on merchants built wharves of logs filled with earth from the bank below Front Street. They grew longer
as ships did, and from the 1890s on the city and the railways built long piers with sheds. `wharves` in
content/philadelphia/geography.yaml gives a line along the bank, the years, and how long, how wide and how far apart the
wharves of an age were. The next age filled the ground between them and built its own in front. Each runs out into the water of its time at a right angle to the line. Nobody has counted them here,
so their places and sizes are estimates, except for the few of today that OpenStreetMap has as land.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.importers.osm import Feature

# Metres of a wharf that lie on the bank, and of open water that must lie beyond its end.
ASHORE, BEYOND = 6.0, 40.0
# How far from the line along the bank the water can begin.
SEARCH = 700.0
# Metres between the posts of a railway above the street, and the height of its tracks.
POSTS, TRACKS = 16.0, 7.0


def _line(kind: str, entry: dict, points: np.ndarray, low: np.ndarray, high: np.ndarray, **more) -> dict:
    """A strip for the index, as city/landmarks.py writes its bridges."""
    return {"kind": kind, "name": entry["name"], "from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": entry["width"],
            "height": round(float((high - low).max()), 1), "surface": entry["surface"], **more, "points": np.round(np.column_stack([points, low, high]), 1).tolist()}


def wharves(entries: list[dict], water: shores.Waters, tide: float) -> tuple[list[dict], list[Building]]:
    """The wharves as low strips of wood or concrete, and the sheds on them. Those of an age end together, or over the years of `fades`,
    and one that would begin farther than `bank` metres from the line, as behind a pier of today, is left out. `ashore` is how far one reaches back over the bank, for the slipways of a yard."""
    lines, sheds = [], []
    for number, entry in enumerate(entries):
        rng = np.random.default_rng(1690 + number)
        along, start = place.line(entry["points"]), place.year(entry["from"])
        # The bank of the time when these wharves were new.
        river = next((shape for until, shape in water.ages if start + 5 <= until), None) or water.today
        near = river.intersection(along.buffer(SEARCH + 200))
        at = rng.uniform(5, entry["apart"])
        while at < along.length:
            p, q = along.interpolate(at), along.interpolate(at + 1)
            at += entry["apart"] * rng.uniform(0.75, 1.3)
            ahead = np.array([q.x - p.x, q.y - p.y])
            out = np.array([ahead[1], -ahead[0]]) / max(np.hypot(*ahead), 1e-9)
            foot, length = np.array([p.x, p.y]), entry["long"] * rng.uniform(0.7, 1.15)
            wet = [s for s in shapely.get_parts(shapely.LineString([foot, foot + out * SEARCH]).intersection(near)) if s.length > length + BEYOND]
            if not wet or shapely.Point(foot).distance(shapely.Point(wet[0].coords[0])) > entry.get("bank", SEARCH):
                continue
            begin = wet[0].coords[0] - out * entry.get("ashore", ASHORE)
            end = wet[0].coords[0] + out * length
            points = np.array([begin, end])
            top = np.full(2, tide + entry.get("high", 1.7))
            first = start + int(rng.integers(0, entry.get("spread", 15)))
            last = place.year(entry["to"]) - int(rng.integers(0, entry.get("fades", 1)))
            # The top of a wall is of its own stuff, and that of a bridge is paved.
            lines.append(_line("wall" if entry["surface"] == "wood" else "bridge", {**entry, "from": first, "to": last}, points, np.full(2, tide - 2), top, span=round(length + ASHORE, 1)))
            if "shed" in entry:
                shape = shapely.LineString([begin + out * 4, end - out * 4]).buffer(entry["width"] / 2 - 2.5, cap_style="flat")
                sheds.append(Building(shapely.geometry.polygon.orient(shape), "hall", entry["shed"] + rng.uniform(-1, 1), first, last, seed=int(rng.integers(1, 32000)), paved=False))
    return lines, sheds


def railways(entries: list[dict], features: list[Feature], ground) -> list[dict]:
    """Railways on posts or walls above the streets: `osm` names one of today's, of which `area` takes a part, and `points` draws one that is gone.
    `high` is its height above the street, or the heights at its two ends."""
    out = []
    for entry in entries:
        if "osm" in entry:
            pieces = [place.plane(f.shape) for f in features if f.shape.geom_type == "LineString" and f.tags.get("name") == entry["osm"] and f.tags.get("railway") and f.tags.get("bridge")]
            box = place.area(entry["area"]) if "area" in entry else shapely.box(-place.HALF, -place.HALF, place.HALF, place.HALF)
            # The two tracks lie beside each other, and one strip carries both.
            found = _middle(shapely.union_all(pieces).intersection(box), entry["width"])
        else:
            found = [place.line(entry["points"])]
        for line in found:
            points = np.array(line.segmentize(25).coords)
            base = np.asarray(ground.at(points[:, 0], points[:, 1]), float)
            # Tracks run evenly over the ups and downs of the street.
            reach = min(9, len(base) // 2 * 2 - 1)
            even = np.convolve(np.pad(base, reach // 2, mode="edge"), np.ones(reach) / reach, mode="valid") if reach > 2 else base
            along = np.append(0, np.cumsum(np.hypot(*np.diff(points, axis=0).T)))
            high = np.maximum(even, base) + np.interp(along, [0, along[-1]], np.broadcast_to(entry.get("high", TRACKS), 2))
            out.append(_line("bridge", entry, points, base - 1, high, span=entry.get("span", POSTS)))
    return out


def _middle(tracks: BaseGeometry, width: float) -> list[shapely.LineString]:
    """One line for each run of tracks that lie within `width` metres of each other."""
    whole = shapely.line_merge(tracks)
    left = sorted((s for s in shapely.get_parts(whole) if s.length > 60), key=lambda s: -s.length)
    out: list[shapely.LineString] = []
    done: BaseGeometry = shapely.Polygon()
    for line in left:
        for rest in shapely.get_parts(line.difference(done)):
            if rest.geom_type == "LineString" and rest.length > 60:
                out.append(rest.simplify(1.5))
        done = done.union(line.buffer(width))
    return out


def yards(entries: list[dict]) -> list[dict]:
    """The tracks of the railways' yards, side by side in the direction `turn` inside each area."""
    out = []
    for entry in entries:
        area, turn = place.area(entry["area"]), np.radians(entry["turn"])
        ahead, side = np.array([np.sin(turn), np.cos(turn)]), np.array([np.cos(turn), -np.sin(turn)])
        middle, reach = np.array(area.centroid.coords[0]), area.length
        for shift in np.arange(-reach / 2, reach / 2, entry.get("apart", 11)):
            foot = middle + side * shift
            for piece in shapely.get_parts(shapely.LineString([foot - ahead * reach, foot + ahead * reach]).intersection(area)):
                if piece.length > 80:
                    out.append({"from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": 5, "surface": "rail", "points": np.round(np.array(piece.coords), 1).tolist()})
    return out
