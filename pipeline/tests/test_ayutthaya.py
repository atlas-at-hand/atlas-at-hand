"""What Ayutthaya has that no other city has: canals of the irrigation works that come late, and the lesser temples, whole
until the fall of 1767 and in ruins after it."""

import pytest
import shapely

from atlas.derivations.ayutthaya import ruins, waters
from atlas.derivations.city import place
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.AYUTTHAYA):
        yield


def _lonlat(points):
    return shapely.LineString([(lon, lat) for lat, lon in points])


def _square(lat: float, lon: float, east: float, north: float) -> shapely.Polygon:
    """A rectangle around a place, `east` and `north` metres across, in longitude and latitude."""
    x, y = place.spot([lat, lon])
    corners = [(x - east / 2, y - north / 2), (x + east / 2, y - north / 2), (x + east / 2, y + north / 2), (x - east / 2, y + north / 2)]
    return shapely.Polygon([place.to_globe(a, b) for a, b in corners])


def test_canals_are_as_old_as_the_city_but_the_irrigation_works():
    lat, lon = place.AYUTTHAYA.lat, place.AYUTTHAYA.lon
    old = Feature("w1", {"waterway": "canal", "name": "Khlong Old"}, _lonlat([[lat, lon - 0.05], [lat + 0.01, lon - 0.05]]))
    works = Feature("w2", {"waterway": "canal", "name:en": "1L-P6 Irrigation Canal", "name": "คลองส่งน้ำ 1ซ"}, _lonlat([[lat, lon + 0.05], [lat + 0.01, lon + 0.05]]))
    river = Feature("w3", {"waterway": "river", "name:en": "Pa Sak River"}, _lonlat([[lat, lon], [lat + 0.01, lon]]))
    geography = {"waters": {"irrigation": 1960, "entries": []}}
    dug = {f.id: year for f, _, year in waters.canals([old, works, river], geography)}
    assert dug == {"w1": place.AYUTTHAYA.first, "w2": 1960}


def test_a_lost_moat_is_water_only_in_its_years():
    lat, lon = place.AYUTTHAYA.lat, place.AYUTTHAYA.lon
    geography = {"waters": {"others": 1950, "irrigation": 1960, "entries": [
        {"name": "Moat", "from": 1550, "to": 1900, "channel": [[lat, lon, 40], [lat + 0.01, lon, 40]]}]}}
    found = waters.waters([], geography, [])
    middle = shapely.Point(place.spot([lat + 0.005, lon]))
    assert found.before(1500).is_empty or not found.before(1500).contains(middle)
    assert found.before(1700).contains(middle) and not found.today.contains(middle)


def test_a_temple_stands_whole_until_the_fall_and_in_ruins_after_it():
    lat, lon = place.AYUTTHAYA.lat, place.AYUTTHAYA.lon
    hall = Feature("w10", {"building": "yes", "historic": "ruins"}, _square(lat, lon, 14, 34))
    stupa = Feature("w11", {"building": "yes", "historic": "ruins", "man_made": "stupa"}, _square(lat + 0.001, lon, 9, 9))
    house = Feature("w12", {"building": "yes"}, _square(lat + 0.002, lon, 9, 9))
    precinct = [[lat - 0.0005, lon - 0.0005], [lat - 0.0005, lon + 0.0005], [lat + 0.0005, lon + 0.0005], [lat + 0.0005, lon - 0.0005]]
    built = ruins.ruins([hall, stupa, house], {"temples": [{"name": "Wat", "year": 1374, "area": precinct}]}, set())
    kinds = sorted((b.kind, b.start, b.end) for b in built if b.shape.intersects(shapely.Point(place.spot([lat, lon]))))
    assert [k for k, _, _ in kinds] == ["ruin", "wat"]
    assert kinds[1][1] >= 1374 and kinds[1][2] == ruins.FALL and kinds[0][1] == ruins.FALL and kinds[0][2] == place.NOW
    tops = {b.kind: b.rise for b in built if b.kind in ("stupa", "ruin") and b.rise > 0}
    assert tops["stupa"] > tops["ruin"] > 0
    assert len(built) == 4
    assert ruins.ruins([hall], {"temples": []}, {"w10"}) == []
