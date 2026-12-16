"""When each state of World at War was on the map, when it was largest, and where, for the search.

The map shows a year as it stood at its end, so a state that was gone before its first year was over is left out.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.sparse.csgraph import connected_components

KM = 6371.0
# Of a state's land, what lies further from the rest than this many kilometres is another part of it.
APART = 400
# The part of its main land that a state's place has to hold. The rest are far islands and outposts.
MOST_LAND = 0.98
# A state that holds less than this part of what it held at most is gone. A few areas were left behind by mistake.
SCRAP = 1e-4


def last_year(until: float) -> int:
    """The last year that ends before a date."""
    return math.ceil(until - 0.9999) - 1


def atoms(regions: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The size of every area on the unit sphere, its middle and its half width and height, in degrees."""
    scale, start = np.array(regions["scale"]), np.array(regions["translate"])
    arcs = [np.cumsum(np.array(a, float), axis=0) * scale + start for a in regions["arcs"]]
    sizes, middles, halves = [], [], []
    for atom in regions["atoms"]:
        size, low, high, first = 0.0, np.full(2, np.inf), np.full(2, -np.inf), None
        for part in atom["arcs"]:
            for ring in part:
                line = np.concatenate([arcs[a] if a >= 0 else arcs[~a][::-1] for a in ring])
                following = np.roll(line, -1, axis=0)
                step = np.radians(around(following[:, 0] - line[:, 0]))
                size += (step * (np.sin(np.radians(line[:, 1])) + np.sin(np.radians(following[:, 1]))) / 2).sum()
                # Areas on 180 degrees are cut there, and their parts belong side by side.
                first = line[0, 0] if first is None else first
                near = np.column_stack([first + around(line[:, 0] - first), line[:, 1]])
                low, high = np.minimum(low, near.min(axis=0)), np.maximum(high, near.max(axis=0))
        sizes.append(abs(size))
        middles.append((around((low[0] + high[0]) / 2), (low[1] + high[1]) / 2))
        halves.append((high - low) / 2)
    return np.array(sizes), np.array(middles), np.array(halves)


def around(degrees):
    """Degrees of longitude as -180 to 180."""
    return (degrees + 180) % 360 - 180


def main_land(held: np.ndarray, sizes: np.ndarray, middles: np.ndarray, halves: np.ndarray, seat: tuple[float, float] | None) -> np.ndarray:
    """Of the areas held, those that lie together with the capital, or else the largest group of them."""
    lon, lat = middles[held].T
    across = np.cos(np.radians(lat))
    apart_x = np.maximum(0, np.abs(around(lon[:, None] - lon)) - halves[held, 0][:, None] - halves[held, 0]) * np.minimum(across[:, None], across)
    apart_y = np.maximum(0, np.abs(lat[:, None] - lat) - halves[held, 1][:, None] - halves[held, 1])
    _, group = connected_components(np.hypot(apart_x, apart_y) * math.pi / 180 * KM < APART)
    if seat is not None:
        from_seat = np.hypot(np.maximum(0, np.abs(around(lon - seat[0])) - halves[held, 0]) * across, np.maximum(0, np.abs(lat - seat[1]) - halves[held, 1]))
        if from_seat.min() * math.pi / 180 * KM < APART:
            return held[group == group[from_seat.argmin()]]
    return held[group == np.bincount(group, sizes[held]).argmax()]


def place(held: np.ndarray, sizes: np.ndarray, middles: np.ndarray, halves: np.ndarray, seat: tuple[float, float] | None = None) -> list[float]:
    """The middle of a state's main land, and its width and height in kilometres."""
    held = main_land(held, sizes, middles, halves, seat)
    weight = sizes[held]
    lon, lat = np.radians(middles[held]).T
    x, y, z = ((weight * axis).sum() for axis in (np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)))
    middle = np.degrees([math.atan2(y, x), math.atan2(z, math.hypot(x, y))])
    away = np.column_stack([around(middles[held, 0] - middle[0]), middles[held, 1] - middle[1]])
    order = np.argsort(np.hypot(away[:, 0] * np.cos(np.radians(middle[1])), away[:, 1]))
    near = order[: np.searchsorted(np.cumsum(weight[order]), MOST_LAND * weight.sum()) + 1]
    low, high = (away[near] - halves[held][near]).min(axis=0), (away[near] + halves[held][near]).max(axis=0)
    middle += (low + high) / 2
    width, height = (high - low) * math.pi / 180 * KM * np.array([np.cos(np.radians(middle[1])), 1])
    return [round(float(around(middle[0])), 2), round(float(middle[1]), 2), max(1, round(float(width))), max(1, round(float(height)))]


def names_of(polity: dict) -> list[tuple[str, float, float]]:
    """A state's names, each with the first and the last year that shows it."""
    out, start = [], -math.inf
    for until, name in polity.get("names", []):
        end = last_year(until)
        if end >= start:
            out.append((name, start, end))
        start = max(start, end + 1)
    return [*out, (polity["name"], start, math.inf)]


def states(regions: dict, polities: list[dict], years: list[int], changes: dict[int, dict], names: dict) -> list[list]:
    """
    [polity, name, spans, year, place] for every name a state had. Spans are its first and last years, the last one None
    while it is there today. The year is one when it was largest, and the place is where it was then. `names` are the capitals of names.json.
    """
    sizes, middles, halves = atoms(regions)
    owners = np.array(changes[min(changes)]["base"])
    area = np.zeros(len(polities))
    np.add.at(area, owners[owners >= 0], sizes[owners >= 0])
    count = np.bincount(owners[owners >= 0], minlength=len(polities))
    # For each state, what it held: the first year, the change that gave it, and how much.
    held: list[list[tuple[int, int, float]]] = [[] for _ in polities]
    touched: set[int] = set()
    at = 0
    entries = [entry for start in sorted(changes) for entry in changes[start]["entries"]]
    for i, (year, entry) in enumerate(zip(years, entries, strict=True)):
        moves = entry["owners"]
        for atom, owner in zip(moves[::2], moves[1::2]):
            old = owners[atom]
            if old >= 0:
                area[old] -= sizes[atom]
                count[old] -= 1
                touched.add(int(old))
            if owner >= 0:
                area[owner] += sizes[atom]
                count[owner] += 1
                touched.add(owner)
            owners[atom] = owner
        if i + 1 == len(years) or years[i + 1] != year:
            for polity in touched:
                held[polity].append((year, i, float(area[polity]) if count[polity] else 0.0))
            touched.clear()

    found, wanted = [], {}
    for polity, times in enumerate(held):
        least = SCRAP * max((size for _, _, size in times), default=0)
        ends = [*(year - 1 for year, _, _ in times[1:]), math.inf]
        by_name: dict[str, list[tuple[float, float, int, float]]] = {}
        for name, first, last in names_of(polities[polity]):
            for (start, change, size), end in zip(times, ends):
                if size > least and max(first, start) <= min(last, end):
                    by_name.setdefault(name, []).append((max(first, start), min(last, end), change, size))
        for name, parts in by_name.items():
            spans: list[list] = []
            for start, end, _, _ in parts:
                if spans and spans[-1][1] == start - 1:
                    spans[-1][1] = end
                else:
                    spans.append([start, end])
            # Rounded, since adding and taking away leaves tiny differences.
            start, _, change, _ = max(parts, key=lambda part: (round(part[3], 9), -part[0]))
            wanted.setdefault(change, []).append((polity, len(found)))
            found.append([polity, name, [[a, None if b == math.inf else b] for a, b in spans], start, None])

    owners = np.array(changes[min(changes)]["base"])
    seated: dict[int, tuple[float, float]] = {}
    seat_changes, n_seats = names["changes"], 0
    for i, entry in enumerate(entries):
        while n_seats < len(seat_changes) and seat_changes[n_seats]["date"] < years[i] + 1:
            for seat in seat_changes[n_seats]["added"]:
                seated[names["capitals"][seat]["polity"]] = names["capitals"][seat]["at"]
            n_seats += 1
        moves = entry["owners"]
        owners[moves[::2]] = moves[1::2]
        for polity, n in wanted.get(i, []):
            found[n][4] = place(np.flatnonzero(owners == polity), sizes, middles, halves, seated.get(polity))
    return found
