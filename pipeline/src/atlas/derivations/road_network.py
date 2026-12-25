"""How a network of roads grows, so that roads appear as whole ways from town to town and not as loose pieces.

A town joins the network by the shortest ways to the nearest towns that are in it already (`routes`). Every other road
appears once a road that leads to it is there (`grown`).
"""

from __future__ import annotations

import heapq
from collections.abc import Sequence

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

from atlas.derivations.road_use import sphere

# Metres within which ends of roads meet, since the sources of two countries seldom meet to the metre.
MEET = 150.0
# How many towns a new one is joined to, out of how many near ones, and how much longer than a straight line a way may be.
LINKS, LOOKED_AT, DETOUR = 3, 8, 2.5
# The widest gap in kilometres over which `spreading` goes on.
GAP_KM = 60.0


def ends(lines: Sequence[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """The crossings at which each line starts and ends, as numbers, and the place of each crossing."""
    points = np.concatenate([[line[0] for line in lines], [line[-1] for line in lines]])
    places, at = np.unique(points, axis=0, return_inverse=True)
    pairs = cKDTree(sphere(places)).query_pairs(MEET, output_type="ndarray")
    count, group = connected_components(csr_matrix((np.ones(len(pairs)), pairs.T), (len(places), len(places))), directed=False)
    middle = np.zeros((count, 2))
    middle[group] = places
    return group[at.reshape(-1)].reshape(2, -1).T, middle


def routes(joints: np.ndarray, crossings: int, cost: np.ndarray, towns: np.ndarray, year: np.ndarray, places: np.ndarray) -> tuple[list[np.ndarray], np.ndarray]:
    """The roads of each way that joins a town to an earlier one. `cost` is a road's length in kilometres, longer where
    a way would rather avoid it and infinite where it may not go. `towns` are crossings, with the year each joins. Gives
    the year of each way too, which is that of the town it was built for."""
    usable = np.flatnonzero(np.isfinite(cost) & (joints[:, 0] != joints[:, 1]))
    low, high = joints[usable].min(axis=1), joints[usable].max(axis=1)
    order = np.lexsort((cost[usable], high, low))
    first = order[np.append(True, (np.diff(low[order]) != 0) | (np.diff(high[order]) != 0))]
    low, high, road = low[first], high[first], usable[first]
    shape = (crossings, crossings)
    both = (np.append(low, high), np.append(high, low))
    graph = csr_matrix((np.tile(np.maximum(cost[road], 1e-3), 2), both), shape)
    number = csr_matrix((np.tile(road + 1, 2), both), shape)

    ranks = np.argsort(year, kind="stable")
    towns, at = towns[ranks], sphere(places[towns[ranks]])
    away, near = cKDTree(at).query(at, k=min(len(towns), 60))
    out, years = [], []
    for i in range(1, len(towns)):
        earlier = near[i] < i
        others, straight = near[i][earlier][:LOOKED_AT], away[i][earlier][:LOOKED_AT] / 1000
        if len(others) == 0:
            continue
        limit = DETOUR * straight[min(LINKS, len(straight)) - 1] + 20
        far, before = dijkstra(graph, indices=towns[i], limit=limit, return_predecessors=True)
        reached = [other for other in others[np.argsort(far[towns[others]])] if np.isfinite(far[towns[other]])]
        for other in reached[:LINKS]:
            way = [towns[other]]
            while way[-1] != towns[i]:
                way.append(before[way[-1]])
            if len(way) > 1:
                out.append(np.asarray(number[way[:-1], way[1:]]).reshape(-1).astype(int) - 1)
                years.append(year[ranks[i]])
    return out, np.array(years)


def spreading(joints: np.ndarray, places: np.ndarray, km: np.ndarray, opens: np.ndarray, known: np.ndarray, pace: np.ndarray, start: int) -> np.ndarray:
    """The year of each road when roads are built onwards from those that are there, `pace` kilometres a year. `opens` is
    the first year in which one may be built, and `known` marks the roads whose year that is. The network begins at the
    crossing `start`. Parts of it that do not meet are joined over a gap of up to GAP_KM."""
    count = len(places)
    usable = joints[:, 0] != joints[:, 1]
    _, part = connected_components(csr_matrix((np.ones(usable.sum()), joints[usable].T), (count, count)), directed=False)
    away, near = cKDTree(sphere(places)).query(sphere(places), k=min(count, 12), distance_upper_bound=GAP_KM * 1000)
    a, column = np.nonzero(np.isfinite(away) & (part[np.minimum(near, count - 1)] != part[:, None]))
    gaps = np.column_stack([a, near[a, column]])
    pairs = np.concatenate([joints, gaps])
    # Nobody waits for a gap, but to cross one takes as long as to build a road over it.
    takes = np.concatenate([km / pace, away[a, column] / 1000 / pace.max()])
    begins = np.concatenate([opens, np.full(len(gaps), -np.inf)])

    order = np.argsort(pairs.reshape(-1), kind="stable")
    bounds = np.searchsorted(pairs.reshape(-1)[order], np.arange(count + 1)).tolist()
    roads, pairs, takes, begins = (order // 2).tolist(), pairs.tolist(), takes.tolist(), begins.tolist()
    year, reached = np.full(len(pairs), np.inf).tolist(), np.full(count, np.inf).tolist()
    heap = [(begins[i], node) for i in np.flatnonzero(known) for node in pairs[i]]
    heap.append((min(begins[: len(joints)]), start))
    heapq.heapify(heap)
    while heap:
        now, node = heapq.heappop(heap)
        if now >= reached[node]:
            continue
        reached[node] = now
        for road in roads[bounds[node] : bounds[node + 1]]:
            begun = max(now, begins[road])
            year[road] = min(year[road], begun)
            for other in pairs[road]:
                if begun + takes[road] < reached[other]:
                    heapq.heappush(heap, (begun + takes[road], other))
    out = np.array(year[: len(joints)])
    return np.where(known, opens, out)


def grown(joints: np.ndarray, crossings: int, year: np.ndarray, first: np.ndarray, sure: np.ndarray) -> np.ndarray:
    """The year of each road, put off until a road that leads to it is there. The roads marked `first` are the network's
    start and do not wait, and neither do those whose year is `sure`."""
    order = np.argsort(joints.reshape(-1), kind="stable")
    starts = np.searchsorted(joints.reshape(-1)[order], np.arange(crossings + 1))
    roads = (order // 2).tolist()
    out, done, open_ = year.tolist(), np.zeros(len(year), bool).tolist(), np.ones(crossings, bool).tolist()
    pairs, sure_, starts = joints.tolist(), sure.tolist(), starts.tolist()
    heap = [(out[i], node) for i in np.flatnonzero(first) for node in pairs[i]]
    heapq.heapify(heap)
    # Islands without a town begin with their own earliest road.
    waiting = iter(np.argsort(year, kind="stable").tolist())
    while True:
        while heap:
            now, node = heapq.heappop(heap)
            if not open_[node]:
                continue
            open_[node] = False
            for road in roads[starts[node] : starts[node + 1]]:
                if done[road]:
                    continue
                done[road] = True
                if not sure_[road]:
                    out[road] = max(out[road], now) if not first[road] else out[road]
                for other in pairs[road]:
                    heapq.heappush(heap, (max(now, out[road]), other))
        road = next((road for road in waiting if not done[road]), None)
        if road is None:
            return np.array(out)
        heap = [(out[road], node) for node in pairs[road]]
