"""The houses of the Kathmandu valley before today's, of which nobody knows each, so they are estimates (city/quarters.py).

In the towns of the Newars a house is of brick and carved wood, three or four storeys under a roof of tiles, and the
houses stand wall to wall in rows around courtyards (chok and bahal) between the lanes. Today's lanes in the old towns
follow the old ones, so the houses are laid out between them. Under the Licchavis they are lower, of two storeys. The
palaces hold wings of four storeys around their courts. In the villages and the country the farmhouses are of earth and
brick under thatch. The earthquakes of 1255, 1833 and 1934 end many of them, and others stand on their lots soon after.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely.geometry.base import BaseGeometry

from atlas.derivations.beijing.fabric import _village, lanes
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building, roofed
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.quarters import Quarter, farms, laid_out, quarters
from atlas.derivations.kyoto import noise
from atlas.derivations.kyoto.fabric import even
from atlas.importers.osm import Feature

# The earthquakes of 1255 and 1934 and the Gorkha conquest of 1768: houses changed with each.
TURNS = (1255, 1768, 1934)
# A house of brick and timber lasted a few generations. Longer spans keep the files small.
LASTS = (140, 300)
# Square metres of a lot in a Newar town, in a palace, and in a village.
LOT, PALACE, VILLAGE = 150, 900, 320
# Until this year houses had two storeys, after it three or four (the Malla towns).
LOW_UNTIL = 1200
# Farms among the fields: the years they began and ended, how many, and their sides in metres.
FARMS = (((-300, 400, 900, 1300), 300, (7, 11)), ((1100, 1700, 1960, 2000), 700, (7, 12)))
ROADS = {"trunk", "primary", "secondary", "tertiary", "unclassified"}
STREAMS = {"river", "canal", "stream"}
# Square metres of the patches in which a town fills or empties.
PATCH = 260.0


def house(style: str, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
    """A Newar house of brick under tiles, a wing of a palace around its court, or a farmhouse under thatch."""
    seed = int(rng.integers(1, 32000))
    if style == "palace":
        return roofed(Building(courtyard(shape, rng.uniform(7, 9)), "canal", rng.uniform(10, 13), start, end, seed=seed), 0.5)
    if style == "farm":
        form = shape.buffer(-rng.uniform(1.5, 3.0), join_style="mitre")
        form = form if form.geom_type == "Polygon" and form.area > 25 else shape
        return roofed(Building(shapely.geometry.polygon.orient(form), "kayabuki", rng.uniform(5, 7), start, end, seed=seed, paved=False), 0.6)
    storeys = rng.uniform(1.8, 2.4) if start < LOW_UNTIL else rng.uniform(2.8, 4.2)
    # Larger lots are rows of houses around a courtyard, the smaller one house of the row.
    form = courtyard(shape, rng.uniform(5.5, 7.0)) if shape.area > 420 else shape
    return roofed(Building(form, "canal", storeys * 2.8 + 0.8, start, end, seed=seed), 0.5)


def _ranks(seed: int):
    def ranks(quarter: Quarter, lots_: list[shapely.Polygon], rng: np.random.Generator) -> np.ndarray:
        """A town fills in patches around its squares, and its edge last."""
        x, y = shapely.get_coordinates(shapely.centroid(lots_)).T
        inside = shapely.distance(shapely.points(x, y), quarter.area.boundary)
        edge = np.clip(1 - inside / 160.0, 0, 1)
        return even(1.2 * noise.share(x, y, PATCH, seed) + 0.8 * edge + 0.3 * rng.random(len(x)))

    return ranks


def towns(geography: dict, features: list[Feature], closed: BaseGeometry, seed: int = 879) -> list[Building]:
    """The towns and the palaces, between today's lanes, which follow the old ones."""
    styles = {entry["name"]: entry.get("style", "newar") for entry in geography["towns"]}
    found = quarters(geography["towns"], lot=LOT)
    for quarter in found:
        quarter.lot = PALACE if styles[quarter.name] == "palace" else quarter.lot
    ground = lanes(features, shapely.union_all([q.area for q in found]), half=1.8)

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            # What stands at the end of the levels stays until a building of today takes its place.
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    out = []
    for i, quarter in enumerate(found):
        out += laid_out([quarter], shapely.union_all([closed, ground]), geography["gardens"], build, turns=TURNS, rng=np.random.default_rng(seed + i),
                        lot=LOT, block=max(1800.0, quarter.lot * 3), lasts=LASTS, ranks=_ranks(seed + i), gap=3.0 if styles[quarter.name] != "palace" else 8.0)
    return out


def villages(geography: dict, closed: BaseGeometry, features: list[Feature], seed: int = 1482) -> list[Building]:
    """Villages at the places that keep their names, strung along the nearest road or stream. The Newar villages
    (`style: newar`) are small towns of brick houses, the others farmhouses."""
    rng = np.random.default_rng(seed)
    lines = [f for f in features if f.shape.geom_type == "LineString" and (f.tags.get("highway") in ROADS or f.tags.get("waterway") in STREAMS)]
    ways, streams = [place.plane(f.shape) for f in lines], [f.tags.get("waterway") in STREAMS for f in lines]
    tree = shapely.STRtree(ways)
    entries, styles = [], {}
    for entry in geography["villages"]:
        at = shapely.Point(place.spot(entry["at"]))
        reach = entry["radius"] * float(np.exp(rng.normal(0, 0.3)))
        nearest = int(tree.nearest(at))
        ring = _village(at, reach, ways[nearest], streams[nearest], rng)
        years = np.array([place.year(year) for year, _ in entry["levels"]])
        style = entry.get("style", "farm")
        entries.append(Quarter(entry["name"], ring, years, np.array([share for _, share in entry["levels"]], float), LOT if style == "newar" else VILLAGE))
        styles[entry["name"]] = style

    def build(quarter: Quarter, shape: shapely.Polygon, start: int, end: int, rng: np.random.Generator) -> Building:
        if end >= quarter.years[-1] and quarter.shares[-1] > 0:
            end = place.NOW
        return house(styles[quarter.name], shape, start, end, rng)

    return laid_out(entries, closed, [], build, turns=TURNS, rng=rng, lot=VILLAGE, block=1800, lasts=LASTS, gap=4.0)


def country(water: BaseGeometry, near: BaseGeometry) -> list[Building]:
    """Farmhouses under thatch among the fields."""
    out = []
    for farm in farms(water, near, FARMS, seed=1769):
        farm.kind = "kayabuki"
        out.append(farm)
    return out
