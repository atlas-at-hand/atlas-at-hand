"""What fires, sieges and the wars ended in Warsaw, and the ruins that the Second World War left.

content/warsaw/geography.yaml (`destroyed`) has for each event its year, its area and the share of the houses in it that
it ended. Each house throws its own dice. A house that the war ended leaves a burned-out shell, or in the ghetto, which
the Germans demolished house by house after the uprising of 1943, a heap of rubble, until the rubble was cleared or a
new house took the ground. The areas and shares are estimates.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import shapely
from shapely.prepared import prep

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building


@dataclass
class Event:
    name: str
    year: int
    share: float
    until: int
    rebuilt: float
    # Ruins stand until a year between these, for the events of the Second World War.
    cleared: tuple[int, int] | None
    rubble: bool
    area: object

    def holds(self, at: shapely.Point) -> bool:
        return self.area.contains(at)


class War:
    def __init__(self, entries: list[dict]):
        self.events = sorted((Event(e["name"], place.year(e["year"]), e["share"], place.year(e["until"]), e["rebuilt"],
                                    tuple(e["cleared"]) if "cleared" in e else None, bool(e.get("rubble")), prep(place.area(e["area"])))
                              for e in entries), key=lambda e: e.year)

    def at(self, point: shapely.Point) -> list[Event]:
        """The events that reached a place: for each year the first entry that holds it."""
        out, years = [], set()
        for event in self.events:
            if event.year not in years and event.holds(point):
                out.append(event)
                years.add(event.year)
        return out

    def spans(self, at: shapely.Point, start: int, end: int, rng: np.random.Generator) -> Iterator[tuple[int, int, Event | None]]:
        """The years in which houses stand on a lot, one span after each event that ended the last, and the event that ended each."""
        for event in self.at(at):
            if start < event.year < end and rng.random() < event.share:
                yield start, event.year, event
                if rng.random() >= event.rebuilt:
                    return
                start = event.year + int(rng.integers(1, max(2, event.until - event.year)))
        yield start, end, None


def ruins(ended: list[tuple[Building, Event]], later: list[Building], seed: int = 1944, since: int = 1945, gaps: tuple[float, float] = (2, 6)) -> list[Building]:
    """Burned-out shells and heaps of rubble of the houses that the war ended, until the rubble was cleared or a later
    house, built in the year `since` or after it, took their ground. Two lanes broken through each shell are twice `gaps` wide."""
    rng = np.random.default_rng(seed)
    out = []
    for b, event in ended:
        # A house that something later ended before the war leaves nothing.
        if event.cleared is None or b.shape.area < 30 or b.end != event.year:
            continue
        cleared = int(rng.integers(event.cleared[0], event.cleared[1] + 1))
        if event.rubble:
            # The houses were blown up and burned one by one, and their bricks lay in heaps over the streets' lines.
            heap = b.shape.buffer(-rng.uniform(0.5, 2.0))
            for piece in place.polygons(heap):
                if piece.area > 10:
                    out.append(Building(piece, "ruin", rng.uniform(1.2, 3.5), b.end, cleared, seed=b.seed, paved=False))
            continue
        if rng.random() > 0.8:
            continue
        walls = b.shape.difference(b.shape.buffer(-rng.uniform(0.7, 1.1)))
        (x, y), turn = b.shape.centroid.coords[0], rng.uniform(0, np.pi)
        cuts = shapely.union_all([shapely.LineString([(x - 60 * np.cos(a), y - 60 * np.sin(a)), (x + 60 * np.cos(a), y + 60 * np.sin(a))]).buffer(rng.uniform(*gaps))
                                  for a in (turn, turn + rng.uniform(1.0, 2.1))])
        top = b.height + b.rise * 0.5
        for piece in place.polygons(walls.difference(cuts)):
            if piece.area > 3 and rng.random() < 0.8:
                out.append(Building(piece, "ruin", top * rng.uniform(0.3, 0.85), b.end, cleared, seed=b.seed, paved=False))
    return _until_built(out, later, since)


def _until_built(ruined: list[Building], later: list[Building], since: int) -> list[Building]:
    """A ruin ends when a house built after the war needs its ground."""
    after = [b for b in later if b.start >= since]
    if not after or not ruined:
        return ruined
    tree = shapely.STRtree([b.shape for b in after])
    starts = np.array([b.start for b in after])
    ends = np.array([b.end for b in ruined])
    mine, theirs = tree.query([b.shape for b in ruined], predicate="intersects")
    np.minimum.at(ends, mine, starts[theirs])
    out = []
    for b, end in zip(ruined, ends.tolist(), strict=True):
        b.end = int(end)
        if b.end - b.start >= 1:
            out.append(b)
    return out
