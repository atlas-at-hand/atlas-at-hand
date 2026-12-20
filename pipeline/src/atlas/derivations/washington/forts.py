"""The forts of the Civil War around Washington as walls of earth (surface `bank`), with a ditch outside.

Most were earthworks of a few hundred metres around, with a bastion or a point at each corner. Their plans differ and
few are drawn here: `forts` in content/washington/geography.yaml gives each one's place, its width across, its number of
sides and how it is turned, and this makes a trace of that size with its corners pushed out, which is an estimate.
"""

from __future__ import annotations

import numpy as np
import shapely

from atlas.derivations.city import place


def trace(x: float, y: float, across: float, sides: int, turn: float) -> shapely.LineString:
    """A closed line around a place: `sides` faces, each corner a point that stands out from the faces beside it."""
    angles = np.radians(turn) + np.arange(2 * sides) * np.pi / sides
    reach = np.where(np.arange(2 * sides) % 2 == 0, across / 2, across / 2 * np.cos(np.pi / sides) * 0.86)
    ring = np.column_stack([x + reach * np.sin(angles), y + reach * np.cos(angles)])
    return shapely.LineString([*ring, ring[0]])


def walls(entries: list[dict]) -> list[dict]:
    out = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        out.append({"name": entry["name"], "from": entry.get("from", 1861), "to": entry.get("to", 1866), "width": 9, "height": 3.5, "surface": "bank",
                    "ditch": 5, "lines": [trace(x, y, entry.get("across", 110), entry.get("sides", 5), entry.get("turn", 0))]})
    return out
