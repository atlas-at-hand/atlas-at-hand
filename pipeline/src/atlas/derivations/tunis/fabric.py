"""The houses of Carthage and Tunis before today's, of which nobody knows each, so they are estimates (city/quarters.py).

Punic Carthage, Roman Carthage, the medina of Tunis and the villages around are laid out by rule inside outlines drawn by
hand in content/tunis/geography.yaml, as many in each century as a quarter is thought to have had. The Roman city stands
on its grid of streets, which `grid` draws from its middle on the Byrsa, its turn and the size of its blocks. The lanes
of the medina are much older than its houses, so its lots lie between today's lanes, and its houses stand wall to wall
around their courts, filling from the middle of each quarter and along the lanes first, by patches. Those of the medina
stand until today, because the outlines of today there are too rough to show its grain.
"""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.cairo.fabric import lanes, on_land
from atlas.derivations.cairo.river import Dry, rough
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard, halves
from atlas.derivations.city.quarters import Quarter, laid_out, quarters
from atlas.derivations.common import SHARED, worker_count
from atlas.derivations.fez.fabric import FILLS, storeys

# Carthage is sacked, the Roman colony begins, the Vandals and the Byzantines take it, the Arabs destroy it, the Hafsids
# make Tunis their capital, Spain and the Ottomans fight over it, and the protectorate begins: houses changed with each.
TURNS = (-145, -28, 439, 533, 698, 1229, 1574, 1881)
# The year in which the houses of a layer ended.
LAST = {"punic": -145, "roman": 698}
# Styles whose houses stand wall to wall between today's lanes.
MEDINA = ("medina", "hara", "kasbah")
# Square metres of a block between the lanes before an alley this many metres wide cuts it.
BLOCK, ALLEY = 1600, 2.4
# Graves lie across the way to Mecca, which lies east of Tunis, so they run about north and south.
GRAVES = 15.0


def grid(entry: dict) -> list[BaseGeometry]:
    """The streets of the Roman city: cardines along `turn` every `insula[0]` metres and decumani across them every
    `insula[1]` metres, from the crossing of the main ones at `at`, inside `area`."""
    x, y = place.spot(entry["at"])
    a = np.radians(entry["turn"])
    along, across = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    narrow, long = entry["insula"]
    area = place.area(entry["area"])
    reach = 4000
    out = []
    for step, way, other in ((narrow, across, along), (long, along, across)):
        for k in range(-int(reach / step), int(reach / step) + 1):
            middle = np.array([x, y]) + way * k * step
            line = shapely.LineString([middle - other * reach, middle + other * reach]).intersection(area)
            if not line.is_empty:
                out.append(line)
    return out


def towns(geography: dict, features: list, dry: Dry, closed: BaseGeometry, roman: BaseGeometry, seed: int = 814) -> list[Building]:
    """Every town and quarter of the geography, in three layers that overlap: Punic Carthage, Roman Carthage and Tunis.
    `closed` is ground without houses in every age, and `roman` the streets of the Roman grid."""
    groups = {}
    for entry in geography["towns"]:
        groups.setdefault(entry["layer"], []).append(entry)
    styles = {entry["name"]: entry["style"] for entry in geography["towns"]}
    found = []
    for layer, entries in groups.items():
        for quarter in quarters(entries, lot=280):
            if styles[quarter.name] not in ("roman",) and not quarter.name.startswith("Core"):
                quarter.area = rough(quarter.area, 10 if styles[quarter.name] in MEDINA else 30, 180)
            found.append((layer, quarter))
    old = shapely.union_all([q.area for _, q in found if styles[q.name] in MEDINA])
    alleys = lanes(features, old, half=1.6)
    shut = {"tunis": shapely.union_all([closed, alleys]), "punic": closed, "roman": shapely.union_all([closed, roman])}
    middles = {entry["name"]: place.area(entry["area"]).centroid.coords[0] for entry in geography["towns"]}
    middles = {name: middles.get(f"Core of {name}", at) for name, at in middles.items()}
    near = alleys.buffer(9, quad_segs=2)
    shapely.prepare(near)
    SHARED.update(found=found, shut=shut, gardens=geography["gardens"], here=place.here(), styles=styles, middles=middles, near=near)
    order = sorted(range(len(found)), key=lambda i: -found[i][1].area.area)
    try:
        with ProcessPoolExecutor(min(len(found), worker_count()), mp_context=multiprocessing.get_context("fork")) as pool:
            done = dict(zip(order, pool.map(_quarter, order, [seed + i for i in order]), strict=True))
    finally:
        SHARED.clear()
    return on_land([house for i in range(len(found)) for house in done[i]], dry)


def _ranks(quarter: Quarter, pieces: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
    """The order in which the lots of a quarter of the medina fill: its middle and the lanes first, by patches."""
    at = np.array([p.representative_point().coords[0] for p in pieces]).reshape(-1, 2)
    if not len(at):
        return np.zeros(0)
    far = np.hypot(*(at - np.array(SHARED["middles"][quarter.name])).T)
    near = shapely.contains_xy(SHARED["near"], at[:, 0], at[:, 1])
    patch = np.argsort(np.argsort(FILLS(*at.T))) / len(at)
    score = 0.5 * far / max(far.max(), 1.0) + 0.32 * patch + 0.18 * rng.random(len(at)) - 0.1 * near
    return (np.argsort(np.argsort(score)) + 0.5) / len(at)


def _quarter(i: int, seed: int) -> list[Building]:
    layer, quarter = SHARED["found"][i]
    style = SHARED["styles"][quarter.name]
    rng = np.random.default_rng(seed)

    def build(q: Quarter, shape: shapely.Polygon, start: int, end: int, r: np.random.Generator) -> Building:
        # The medina and its graveyards have been lived in and used until today.
        if style in (*MEDINA, "tombs") and end >= q.years[-1] and q.shares[-1] > 0:
            end = place.NOW
        # Punic Carthage burned in 146 BCE, and the Roman city ended in 698: no house outlives them.
        if layer in LAST:
            end = min(end, LAST[layer])
            start = min(start, end)
        return house(style, shape, start, end, r)

    with place.visit(SHARED["here"]):
        if style in MEDINA:
            return laid_out([quarter], SHARED["shut"][layer], SHARED["gardens"], build, turns=TURNS, rng=rng, lot=300, block=BLOCK, gap=ALLEY, ranks=_ranks)
        if style == "roman":
            return laid_out([quarter], SHARED["shut"][layer], SHARED["gardens"], build, turns=TURNS, rng=rng, lot=quarter.lot, block=1200, gap=1.0, lasts=(90, 260))
        return laid_out([quarter], SHARED["shut"][layer], SHARED["gardens"], build, turns=TURNS, rng=rng, lot=quarter.lot, block=1800, lasts=(80, 240))


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    throw, seed = rng.random(), int(rng.integers(1, 32000))
    if style == "tombs":
        # Low whitewashed graves close together, across the way to Mecca, and here and there a family's walled plot.
        middle, turn = shape.centroid, GRAVES + rng.normal(0, 3)
        if throw < 0.3:
            return Building(courtyard(place.rectangle(middle.x, middle.y, 6.8, 6.8, turn), 0.6), "adobe", rng.uniform(0.9, 1.3), start, end, seed=seed, paved=False)
        return Building(place.rectangle(middle.x, middle.y, rng.uniform(4, 6.5), 2.4, turn), "adobe", rng.uniform(0.5, 0.9), start, end, seed=seed, paved=False)
    if style == "punic":
        # Houses of rubble and mud brick under lime plaster around a small court with a cistern, flat-roofed, of two to
        # four storeys on the slopes of the Byrsa and by the sea.
        tall = storeys(shape, 2, rng)
        return Building(courtyard(shape, 4.2) if throw < 0.6 else shape, "adobe" if rng.random() < 0.55 else "mudbrick", tall, start, end, seed=seed)
    if style == "suburb":
        # The Megara: villas and farms among gardens inside the outer walls.
        part = _part(shape, rng)
        return Building(courtyard(part, 4) if throw < 0.4 else part, "adobe" if rng.random() < 0.6 else "mudbrick", rng.uniform(3.5, 7), start, end, seed=seed)
    if style == "roman":
        # Houses around an atrium or a peristyle under tiled roofs, and blocks of flats over shops along the main streets.
        if start < 439 or throw < 0.5:
            if throw < 0.55:
                return roofed(Building(courtyard(shape, 6), "domus", rng.uniform(6, 9), start, end, seed=seed), 0.42)
            return roofed(Building(shape, "insula", rng.uniform(9, 15), start, end, seed=seed), 0.4)
        # Under the Vandals and the Byzantines fewer and plainer houses, many of them in the old ones' rooms.
        return roofed(Building(_part(shape, rng), "byzantine", rng.uniform(5, 8), start, end, seed=seed), 0.45)
    if style == "village":
        # Whitewashed houses around a court, as in Sidi Bou Said, with flat roofs.
        part = _part(shape, rng)
        return Building(courtyard(part, 3.8) if throw < 0.6 else part, "adobe", rng.uniform(3.4, 7.5), start, end, seed=seed)
    if style == "kasbah":
        return Building(courtyard(shape, 4) if throw < 0.5 else shape, "mudbrick", rng.uniform(5, 9), start, end, seed=seed)
    if style == "hara":
        # The Hara, the Jewish quarter, crowded and higher, with windows on the lane.
        return Building(courtyard(shape, 4) if throw < 0.4 else shape, "bayed" if rng.random() < 0.6 else "adobe", storeys(shape, 2, rng), start, end, seed=seed)
    # Courtyard houses of one or two storeys, of stone and brick under lime plaster, whitewashed, blind to the lane, with
    # a court in the middle and flat roof terraces.
    return Building(courtyard(shape, 4.2) if throw < 0.82 else shape, "adobe" if rng.random() < 0.78 else "mudbrick", storeys(shape, 1, rng), start, end, seed=seed)


def _part(shape: shapely.Polygon, rng: np.random.Generator) -> shapely.Polygon:
    """The house on a lot, with its yard or garden beside it."""
    pieces = list(halves(shape, shape.area * 0.6, 0.0, rng))
    return shapely.geometry.polygon.orient(max(pieces, key=lambda p: p.area)) if pieces else shape


def villages(entries: list[dict], dry: Dry, closed: BaseGeometry, seed: int = 1200) -> list[Building]:
    """The villages around Tunis until the city reached them, each longer one way than the other, with a ragged edge."""
    rng = np.random.default_rng(seed)
    found = []
    for entry in entries:
        x, y = place.spot(entry["at"])
        turns = np.linspace(0, 2 * np.pi, 18, endpoint=False)
        stretch, turn = rng.uniform(0.55, 0.95), rng.uniform(0, np.pi)
        reach = entry["radius"] * rng.uniform(0.6, 1.15, len(turns))
        px, py = np.cos(turns) * reach, np.sin(turns) * reach * stretch
        ring = shapely.Polygon(np.column_stack([x + px * np.cos(turn) - py * np.sin(turn), y + px * np.sin(turn) + py * np.cos(turn)]))
        ring = rough(ring.buffer(30).buffer(-30), 25, 100)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        found.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), 320))
    build = lambda _, shape, start, end, r: house("village", shape, start, end, r)  # noqa: E731
    return on_land(laid_out(found, closed, [], build, turns=TURNS, rng=rng, lot=320, block=1500), dry)
