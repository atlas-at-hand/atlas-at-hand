"""Riga: the open ground before the ramparts, the cadastre's years, the river of the old plans, and the two Latvian sources."""

import json
import lzma
import struct
import zipfile

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline
from atlas.derivations.riga import fabric, modern, waters
from atlas.importers import lgia_dtm, vzd_cadastre


@pytest.fixture(autouse=True)
def city():
    with place.visit(place.RIGA):
        yield


def _globe(shape: shapely.Polygon) -> list[list[float]]:
    return [list(place.to_globe(x, y))[::-1] for x, y in shape.exterior.coords]


def _house(x: float, start: int, end: int = place.NOW) -> Building:
    return Building(shapely.box(x, 0, x + 10, 10), "wooden", 6, start, end)


def test_no_house_stands_on_the_open_ground_before_the_ramparts():
    glacis = {"area": _globe(shapely.box(-50, -50, 50, 50)), "from": 1770, "to": 1857}
    kept = fabric.without_glacis([_house(0, 1700), _house(0, 1780), _house(100, 1700), _house(0, 1600, 1650)], glacis)
    assert [(b.start, b.end) for b in kept] == [(1700, 1770), (1700, place.NOW), (1600, 1650)]


def test_round_years_of_old_houses_are_spread_and_others_kept():
    rng = np.random.default_rng(1)
    assert modern.spread(1893, rng) == 1893
    assert modern.spread(1970, rng) == 1970
    drawn = [modern.spread(1900, rng) for _ in range(300)]
    assert min(drawn) >= 1875 and max(drawn) <= 1912 and len(set(drawn)) > 25


def test_an_outline_takes_its_facts_from_the_building_that_covers_most_of_it():
    def entry(west: float, year: int) -> vzd_cadastre.Entry:
        x, y = 505000 + west, 312000
        return vzd_cadastre.Entry(str(year), shapely.box(x, y, x + 20, y + 20), year, 5, "", "1122", "")

    entries = [entry(0, 1900), entry(18, 1950)]
    (lon,), (lat,) = modern.transform(vzd_cadastre.CRS, "EPSG:4326", [505010], [312010])
    x, y = place.to_plane(np.array(lon), np.array(lat))
    shapes = {"w1.0": shapely.box(x - 9, y - 9, x + 11, y + 9), "w2.0": shapely.box(x + 90, y, x + 110, y + 20)}
    rows = [Outline(name, {"building": "yes"}, shape, shape.centroid) for name, shape in shapes.items()]
    first, second = modern.known(rows, entries)
    assert first.year == 1900 and second is None


def test_the_river_is_the_plans_until_their_year_and_the_maps_after_it(tmp_path):
    today, then, frame = shapely.box(-2000, -300, 2000, 0), shapely.box(-2000, -600, 2000, 0), shapely.box(-500, -1000, 500, 500)
    plan = {"until": 1880, "frame": _globe(frame), "water": [[_globe(then.intersection(frame))]]}
    (tmp_path / waters.PLANS).write_text(json.dumps({"plans": [plan]}))
    ages = waters.waters({"dug": [], "lost": [], "ponds": {"from": 1950, "smaller": 1000}}, [], today, [], tmp_path).ages
    assert [until for until, _ in ages] == [1880, place.NOW]
    old, new = (shape for _, shape in ages)
    assert old.contains(shapely.Point(0, -450)) and not new.contains(shapely.Point(0, -450))
    # Beyond the plan's frame the river is today's.
    assert not old.contains(shapely.Point(1200, -450)) and old.contains(shapely.Point(1200, -150))


def test_the_huts_of_a_camp_stand_apart_and_only_in_its_years():
    camp = {"name": "", "at": [56.87, 24.30], "turn": 30, "from": 1942, "to": 1945, "huts": [2, 3]}
    huts = fabric.camps({"camps": [camp]})
    assert {(b.start, b.end) for b in huts} == {(1942, 1945)}
    assert len(huts) == 6 and all(a.shape.distance(b.shape) > 5 for i, a in enumerate(huts) for b in huts[:i])


def test_every_landmark_lies_inside_the_square():
    for entry in place.content("landmarks"):
        if "at" in entry:
            x, y = place.spot(entry["at"])
            assert max(abs(x), abs(y)) < place.HALF, entry["id"]


def test_the_ground_model_is_read_from_its_archive(tmp_path):
    # The points come in columns from the west, each from the north.
    text = "".join(f"{x} {y} {x + y / 1000:.2f}\n" for x in (10, 30, 50, 70) for y in (50, 30, 10)).encode()
    packed = lzma.compress(text, lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "dict_size": lgia_dtm.DICTIONARY}])
    path = tmp_path / lgia_dtm.FILE
    path.write_bytes(lgia_dtm.SIGNATURE.ljust(lgia_dtm.START, b"\0") + packed + b"the archive's own header")
    grid, west, north = lgia_dtm.read(path, 20, 0, 80, 40)
    assert (west, north) == (20, 40)
    assert grid.tolist() == [[30.03, 50.03, 70.03], [30.01, 50.01, 70.01]]
    path.write_bytes(b"something else")
    with pytest.raises(ValueError, match="not a 7-Zip archive"):
        lgia_dtm.read(path, 20, 0, 80, 40)


def _shapefile(ring: list[tuple[float, float]]) -> bytes:
    body = struct.pack("<i4d2ii", 5, 0, 0, 0, 0, 1, len(ring), 0) + np.array(ring, "<f8").tobytes()
    return bytes(100) + struct.pack(">2i", 1, len(body) // 2) + body


def _table(name: str, value: str) -> bytes:
    field = name.encode().ljust(11, b"\0") + b"C" + bytes(4) + bytes([len(value)]) + bytes(15)
    start = 32 + 32 + 1
    return bytes(4) + struct.pack("<IHH", 1, start, len(value) + 1) + bytes(20) + field + b"\r" + b" " + value.encode()


REGISTER = """<Root xmlns="http://ivis.eps.gov.lv/XMLSchemas/100007/CadastreRegistry/v1-0"><BuildingItemData>
<BuildingBasicData><BuildingCadastreNr>01000010001001</BuildingCadastreNr><BuildingName>Dzīvojamā māja</BuildingName>
<BuildingUseKind><BuildingUseKindId>1122</BuildingUseKindId></BuildingUseKind><BuildingGroundFloors>5</BuildingGroundFloors>
<BuildingExploitYear>1903</BuildingExploitYear></BuildingBasicData>
<ConstructionDataList><BuildingElementName>Sienas un karkasi</BuildingElementName><MaterialKindName>Ķieģeļu mūris</MaterialKindName></ConstructionDataList>
</BuildingItemData></Root>"""


def test_a_building_of_the_cadastre_has_its_outline_and_its_facts(tmp_path):
    folder, register = tmp_path / vzd_cadastre.MAP, tmp_path / vzd_cadastre.REGISTER
    with zipfile.ZipFile(folder, "w") as archive:
        archive.writestr("0100001/KKBuilding.shp", _shapefile([(0, 0), (0, 10), (20, 10), (20, 0), (0, 0)]))
        archive.writestr("0100001/KKBuilding.dbf", _table("CODE", "01000010001001"))
    with zipfile.ZipFile(register, "w") as archive:
        archive.writestr("building/0001000_1.xml", REGISTER)
        archive.writestr("building/0002000_1.xml", "<Root/>")
    entry, = vzd_cadastre.read(folder, register)
    assert (entry.year, entry.floors, entry.use, entry.walls) == (1903, 5, "1122", "Ķieģeļu mūris")
    assert entry.shape.area == 200
