"""Varanasi: the bank under the ghats, the flights of steps along it, the lakes that were drained, and the lesser temples."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, lots, place, today
from atlas.derivations.varanasi import fabric, ghats, river, temples


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.VARANASI):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


# A river 500 metres wide with its west bank along x = 0, and level ground at 80 metres with the water at 66.
GANGES = shapely.box(0, -5000, 500, 5000)


def plain() -> ground.Ground:
    grids = []
    for half, cells in ((place.HALF, 650), (place.INNER, 800)):
        x, _ = ground.centres(half, cells)
        grids.append(np.where((x > 0) & (x < 500), 66.0, 80.0))
    return ground.Ground(*grids)


def geography(*ghats_: tuple[str, float]) -> dict:
    return {"ghats": {"from": spot(0, -400), "to": spot(0, 400), "list": [{"name": name, "at": spot(0, y), "from": 1750} for name, y in ghats_]}}


def test_the_bank_runs_north_with_the_water_on_its_right():
    bank = ghats.bank_of(geography(("A", -200), ("B", 200)), GANGES, plain())
    assert bank.line.coords[0][1] < bank.line.coords[-1][1]
    assert bank.level == pytest.approx(66, abs=0.1)
    assert bank.heights == pytest.approx(np.full(len(bank.heights), 14), abs=0.2)
    assert bank.land.contains(shapely.Point(-20, 0)) and not bank.land.contains(shapely.Point(20, 0))


def test_the_ground_rises_evenly_from_the_water_to_the_top_of_the_steps():
    surface = plain()
    bank = ghats.bank_of(geography(("A", -200), ("B", 200)), GANGES, surface)
    shaped = ghats.shaped(surface, bank)
    heights = shaped.at(np.array([-3.0, -ghats.RUN / 2, -ghats.RUN - ghats.BLEND - 20]), np.zeros(3))
    assert heights[0] < 68
    assert heights[1] == pytest.approx(66 + 7 - ghats.UNDER, abs=0.8)
    assert heights[2] == pytest.approx(80, abs=0.1)
    # Away from the ghats the bank keeps its height.
    assert shaped.at(np.array([-15.0]), np.array([2500.0]))[0] == pytest.approx(80, abs=0.1)


def test_each_ghat_reaches_halfway_to_its_neighbours_and_faces_the_river():
    places = geography(("A", -200), ("B", 0), ("C", 200))
    bank = ghats.bank_of(places, GANGES, plain())
    entries = [{"id": "b", "ghat": "B", "phases": [[1750, "now", "whole"]], "shape": {"umbrellas": 3}}]
    (own,), lesser, land = ghats.placed(entries, places, bank)
    assert own["shape"] == {"kind": "ghat", "width": pytest.approx(200, abs=2), "depth": ghats.RUN + 4, "height": pytest.approx(14, abs=0.2), "umbrellas": 3}
    assert own["turn"] == pytest.approx(90, abs=0.5)
    x, y = place.spot(own["at"])
    assert (x, y) == (pytest.approx(4 - (ghats.RUN + 4) / 2, abs=1), pytest.approx(0, abs=2))
    assert len(lesser) == len(land) == 2
    # Together they leave no gap.
    whole = shapely.union_all([place.rectangle(x, y, own["shape"]["width"], own["shape"]["depth"], own["turn"]), *(shape for shape, *_ in land)])
    assert whole.buffer(0.5).geom_type == "Polygon" and whole.bounds[1] < -380 and whole.bounds[3] > 380


def test_a_palace_stands_over_its_ghat_with_its_front_on_the_steps():
    places = geography(("A", -200), ("B", 200))
    bank = ghats.bank_of(places, GANGES, plain())
    entry = {"id": "p", "above": "B", "along": 10, "turn": 0, "phases": [[1800, "now", "whole"]], "shape": {"kind": "mahal", "width": 30, "depth": 20, "height": 20, "base": 9}}
    (palace,), lesser, _ = ghats.placed([entry], places, bank)
    x, y = place.spot(palace["at"])
    start, end = ghats.spans(places, bank)["B"]
    assert x == pytest.approx(-(ghats.RUN - ghats.FRONT) - 10, abs=1) and y == pytest.approx(bank.line.coords[0][1] + (start + end) / 2 + 10, abs=2)
    assert palace["turn"] == pytest.approx(90, abs=0.5) and palace["base"] == "low"
    # The ghat itself is still among the lesser ones.
    assert len(lesser) == 2


def test_a_plain_palace_stands_over_each_ghat_that_has_none_of_its_own():
    places = geography(("A", -200), ("B", 0), ("C", 200))
    bank = ghats.bank_of(places, GANGES, plain())
    entry = {"id": "p", "above": "B", "turn": 0, "phases": [[1800, "now", "whole"]], "shape": {"kind": "mahal", "width": 30, "depth": 20, "height": 20, "base": 9}}
    out, land = ghats.palaces([entry], places, bank)
    assert len(out) == len(land) == 2
    assert all(p["phases"][0]["from"] >= 1700 and p["turn"] == pytest.approx(90, abs=0.5) for p in out)
    places["ghats"]["open"] = ["A"]
    assert len(ghats.palaces([entry], places, bank)[0]) == 1


def test_ghats_out_of_order_or_unknown_are_errors():
    places = geography(("A", 200), ("B", -200))
    bank = ghats.bank_of(places, GANGES, plain())
    with pytest.raises(ValueError, match="B does not lie north of A"):
        ghats.spans(places, bank)
    places = geography(("A", -200), ("B", 200))
    with pytest.raises(ValueError, match="no ghat of the list is called C"):
        ghats.placed([{"id": "c", "ghat": "C"}], places, bank)


def test_a_lake_is_there_until_it_is_drained():
    whole = GANGES
    made = river.waters({"lakes": [{"name": "Lake", "until": 1826, "area": square(-2000, 0, 400)}]}, whole)
    lake = shapely.Point(-1800, 200)
    assert made.before(1700).contains(lake) and not made.today.contains(lake)
    assert made.years == [1826]


def test_nothing_of_the_sand_lies_in_the_river():
    bank = river.sandbank({"sand": [square(300, -1000, 1500)]}, GANGES)
    assert bank.contains(shapely.Point(1000, 0)) and not bank.contains(shapely.Point(400, 0))


def test_houses_by_the_river_are_taller_from_the_marathas_on():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 14, 13)
    mean = {near: np.mean([fabric.house("city", lot, 1760, 1900, near, rng).height for _ in range(200)]) for near in (True, False)}
    assert mean[True] > mean[False] + 3
    assert {fabric.house("city", lot, -700, -500, True, rng).kind for _ in range(20)} == {"mudbrick"}


def test_lesser_temples_stand_on_the_outlines_of_the_map_and_face_east():
    shape = shapely.box(100, 100, 114, 108)
    rows = [today.Outline("w1.0", {"building": "yes", "amenity": "place_of_worship", "religion": "hindu"}, shape, shape.centroid),
            today.Outline("w2.0", {"building": "yes", "amenity": "place_of_worship", "religion": "muslim"}, shape, shape.centroid)]
    (temple,), names, land = temples.minor(rows, plain(), shapely.box(0, 0, 500, 500), shapely.Polygon())
    assert names == {"w1.0"} and temple["shape"]["kind"] == "nagara"
    assert temple["turn"] == pytest.approx(90)
    assert 1735 <= land[0][1] < 1900


def test_temples_by_rule_keep_their_years_and_their_distance():
    places = {"shrines": [{"area": square(-600, -300, 600), "from": 1735, "to": "now", "count": 30}, {"area": square(-600, -300, 600), "from": 600, "to": 1194, "count": 10}]}
    made, land = temples.by_rule(places, GANGES, plain(), shapely.box(-100, -300, 0, 300))
    assert len(made) == 40
    assert sum(t["phases"][0]["to"] <= 1194 for t in made) == 10
    spots = shapely.points([t["at"][:2] for t in made])
    assert min(shapely.distance(a, b) for i, a in enumerate(spots) for b in spots[:i]) >= 24
    assert all(not shapely.box(-100, -300, 0, 300).contains(p) for p in spots)


def test_the_new_shapes_take_the_land_that_they_stand_on():
    drum = landmarks.footprint({"kind": "dhamek", "diameter": 28, "height": 43, "ring": 13}, "whole", 0, 0, 0, None)
    assert drum.area == pytest.approx(np.pi * 14**2, rel=0.02)
    steps = landmarks.footprint({"kind": "ghat", "width": 80, "depth": 38, "height": 12}, "whole", 0, 0, 90, None)
    assert steps.bounds == pytest.approx((-19, -40, 19, 40), abs=0.1)
    assert landmarks.footprint({"kind": "chaukhandi", "side": 60, "height": 20, "tiers": 3}, "whole", 0, 0, 0, None).area == pytest.approx(3600)


def test_every_ghat_of_the_list_is_named_once_and_those_with_a_text_are_in_it():
    names = [g["name"] for g in place.content("geography")["ghats"]["list"]]
    assert len(names) == len(set(names))
    own = [e["ghat"] for e in place.content("landmarks") if "ghat" in e]
    assert len(own) == len(set(own)) and set(own) <= set(names)


def test_the_city_of_each_year_holds_the_one_before():
    shapes = [shape for _, shape in lots.outlines(place.content("geography")["later"])]
    assert all(b.buffer(1).contains(a) for a, b in zip(shapes, shapes[1:], strict=False))
