"""Lyon: IGN's buildings and their years, the houses of each age, the rivers before their dykes, and that the hand-written
content holds together."""

import json

import numpy as np
import pytest
import shapely

from atlas.derivations import lyon
from atlas.derivations.city import place
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.city.shores import Waters
from atlas.derivations.lyon import fabric, modern
from atlas.importers import bd_topo_lyon
from atlas.importers.bd_topo_lyon import Record


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.LYON):
        yield


def district(name, old=False):
    return fabric.District(Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400), None, old)


def row(year=None, height=12.0, floors=4, nature="Indifférenciée", use="Résidentiel", area=300.0):
    side = area**0.5
    return modern.Outline(Record("BATIMENT1", shapely.Point(4.83, 45.76), year, height, floors, nature, use), shapely.box(0, 0, side, side), shapely.Point(side / 2, side / 2))


def test_a_building_is_read_with_its_year_height_and_floors(tmp_path):
    file = tmp_path / "page.json"
    file.write_text(json.dumps({"features": [{
        "geometry": {"type": "MultiPolygon", "coordinates": [[[[842000, 6519000, 170], [842010, 6519000, 170], [842010, 6519010, 170], [842000, 6519000, 170]]]]},
        "properties": {"cleabs": "BATIMENT1", "nature": "Eglise", "usage_1": None, "date_d_apparition": "1850-01-01Z", "nombre_d_etages": 2, "hauteur": 9.4}}]}))
    found, = bd_topo_lyon.read(file)
    assert (found.id, found.year, found.height, found.floors, found.nature, found.use) == ("BATIMENT1", 1850, 9.4, 2, "Eglise", "")
    assert found.shape.centroid.x == pytest.approx(4.826, abs=0.01)
    assert found.shape.centroid.y == pytest.approx(45.757, abs=0.01)


def test_a_round_year_is_spread_and_an_exact_one_is_kept():
    reached, rng = fabric.Reached([]), np.random.default_rng(0)
    spread = {modern.year(row(1900), None, 0, reached, rng) for _ in range(200)}
    assert min(spread) >= 1878 and max(spread) <= 1914 and len(spread) > 20
    assert modern.year(row(1967), None, 0, reached, rng) == 1967


def test_a_round_year_in_an_old_quarter_means_the_years_of_the_quarter():
    zone = modern.Zone("Vieux Lyon", (1480, 1650), None)
    years = [modern.year(row(1800), zone, 0, fabric.Reached([]), np.random.default_rng(i)) for i in range(100)]
    assert min(years) >= 1480 and np.median(years) < 1700


@pytest.mark.parametrize(("year", "changes", "kind"), [
    (1550, {}, "tuscan"), (1780, {}, "milanese"), (1935, {}, "gemeindebau"), (1970, {"height": 40.0}, "panel"), (2015, {"height": 90.0}, "glass"),
    (1870, {"nature": "Eglise"}, "church"), (1980, {"use": "Industriel"}, "hall")])
def test_todays_houses_look_their_age(year, changes, kind):
    assert modern.looks(row(**changes), year, modern.Zone("The peninsula", (1600, 1800), None), np.random.default_rng(0)).kind == kind


def test_the_weavers_houses_are_taller_than_those_of_a_village_street():
    rng = np.random.default_rng(3)
    weavers = [fabric._house(shapely.box(0, 0, 9, 14), 1820, 1900, district(fabric.WEAVERS[1]), rng).height for _ in range(50)]
    others = [fabric._house(shapely.box(0, 0, 9, 14), 1790, 1900, district("Monplaisir"), rng).height for _ in range(50)]
    assert min(weavers) >= 15 > max(others)


@pytest.mark.parametrize(("name", "start", "kinds"), [
    ("Vaise", -500, {"danish_thatched"}), ("The colony", 120, {"domus", "house", "insula"}), ("The town by the Saône", 600, {"house", "danish_thatched", "timbered"})])
def test_houses_before_the_medieval_streets_look_their_age(name, start, kinds):
    rng = np.random.default_rng(1)
    quarter = Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400)
    assert {fabric._early(quarter, shapely.box(0, 0, 20, 24), start, start + 90, rng).kind for _ in range(120)} == kinds


def test_the_rivers_were_wider_before_their_quays():
    corners = [place.to_globe(x, y) for x, y in ((-9000, -9000), (9000, -9000), (9000, 9000), (-9000, 9000))]
    river = shapely.box(-100, -12_000, 100, 12_000)
    geography = {"rivers": {"banks": [{"until": 1800, "by": 30, "area": [[lat, lon] for lon, lat in corners]}]}}
    found = lyon.widened(geography, Waters(river, [(1800, river), (place.NOW, river)]))
    assert found.before(1700).contains(shapely.Point(125, 0))
    assert not found.before(1900).contains(shapely.Point(125, 0))


def test_every_quarter_named_in_the_code_is_in_the_content():
    geography = place.content("geography")
    assert {d["name"] for d in geography["districts"]} >= {*fabric.WEAVERS, *fabric.TALL}
    assert {e["name"] for e in geography["early"]} >= {*fabric.COLONY, "The Canabae", "Condate"}


def test_the_old_places_are_empty_of_new_houses_at_their_end():
    for entry in place.content("geography")["early"]:
        assert entry["levels"][-1][1] == 0, entry["name"]
