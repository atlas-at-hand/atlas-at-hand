"""Copenhagen: the looks of houses through time, the allotment huts left out, and the harbour's basins that are not ponds."""

import numpy as np
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.derivations.copenhagen import fabric, inland, modern
from atlas.importers.osm import Feature


def outline(use: str, size: float = 20.0, **tags) -> Outline:
    shape = shapely.box(0, 0, size, size)
    return Outline("w1", {"building": use, **tags}, shape, shape.centroid)


def test_today_s_houses_look_like_their_age():
    rng = np.random.default_rng(1)
    kinds = {year: modern.looks(outline("apartments", 30, **{"building:levels": "5"}), year, 15.0, 5.0, rng)[0] for year in (1700, 1800, 1890, 1950)}
    assert kinds == {1700: "canal", 1800: "biedermeier", 1890: "gruenderzeit", 1950: "council"}
    assert modern.looks(outline("detached", 10), 1930, 7.0, None, rng)[0] in ("villa", "semi")


def test_allotment_huts_and_sheds_are_left_out():
    with place.visit(place.COPENHAGEN):
        features = [Feature(f"w{i}", {"building": use}, shapely.transform(shapely.box(0, 0, 12, 12), lambda c: np.column_stack(place.to_globe(c[:, 0] + i * 50, c[:, 1]))))
                    for i, use in enumerate(("allotment_house", "shed", "carport", "apartments"))]
        assert [o.tags["building"] for o in modern.outlines(features, set())] == ["apartments"]


def test_old_houses_are_timbered_then_brick_with_gables_then_plastered():
    rng = np.random.default_rng(2)
    lot = shapely.box(0, 0, 8, 13)
    assert fabric._house(lot, 1500, 1600, 100, False, rng).kind == "timbered"
    assert fabric._house(lot, 1650, 1728, 100, True, rng).kind == "canal"
    assert fabric._house(lot, 1740, 1850, 100, True, rng).kind == "biedermeier"
    assert fabric._house(lot, 1880, 2026, 100, True, rng).kind == "gruenderzeit"


def test_a_basin_open_to_the_harbour_is_not_a_pond():
    sea = shapely.box(0, 0, 100, 100)
    basin, pond = shapely.box(100, 10, 140, 30), shapely.box(300, 300, 340, 340)
    assert inland([basin, pond], sea) == [pond]
