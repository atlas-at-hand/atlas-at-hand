"""Madrid: reading the cadastre and IGN's ground, the floors of today's buildings, their looks, and the ruins of the front."""

import zipfile

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.madrid import fabric, modern, waters
from atlas.importers import catastro, ign_mdt


@pytest.fixture(autouse=True)
def madrid():
    with place.visit(place.MADRID):
        yield


def test_the_ground_is_read_from_the_text_inside_the_answer(tmp_path):
    answer = tmp_path / "mdt.asc"
    answer.write_bytes(
        b"--wcs\r\nContent-Type: application/asc\r\n\r\n"
        b"ncols 3\nnrows 2\nxllcorner 426000\nyllcorner 4460500\ncellsize 5\nnodata_value -9999\n"
        b"650.5 651.25 652\n640 -9999 641.75\n--wcs--\r\n")
    grid, corner = ign_mdt.read(answer)
    assert grid.shape == (2, 3) and np.isnan(grid[1, 1])
    assert grid[0, 1] == pytest.approx(651.25)
    # The first row is the northern one.
    assert corner @ (0, 0) == pytest.approx((426000, 4460510))


GML = '<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:bu-core2d="http://inspire.jrc.ec.europa.eu/schemas/bu-core2d/2.0" ' \
      'xmlns:bu-ext2d="http://inspire.jrc.ec.europa.eu/schemas/bu-ext2d/2.0">{}</gml:FeatureCollection>'
SURFACE = '<gml:PolygonPatch><gml:exterior><gml:LinearRing><gml:posList>{}</gml:posList></gml:LinearRing></gml:exterior>{}</gml:PolygonPatch>'
HOLE = '<gml:interior><gml:LinearRing><gml:posList>{}</gml:posList></gml:LinearRing></gml:interior>'


def ring(x0, y0, x1, y1):
    return f"{x0} {y0} {x1} {y0} {x1} {y1} {x0} {y1} {x0} {y0}"


def test_the_cadastre_gives_years_uses_floors_and_patios(tmp_path):
    building = ('<bu-ext2d:Building gml:id="ES.SDGC.BU.1"><bu-core2d:conditionOfConstruction>functional</bu-core2d:conditionOfConstruction>'
                '<bu-core2d:beginning>1900-01-01T00:00:00</bu-core2d:beginning><bu-ext2d:currentUse>1_residential</bu-ext2d:currentUse>'
                f'{SURFACE.format(ring(0, 0, 30, 20), HOLE.format(ring(10, 5, 20, 15)))}</bu-ext2d:Building>')
    part = f'<bu-ext2d:BuildingPart gml:id="ES.SDGC.BU.1_part1"><bu-ext2d:numberOfFloorsAboveGround>5</bu-ext2d:numberOfFloorsAboveGround>{SURFACE.format(ring(0, 0, 30, 20), "")}</bu-ext2d:BuildingPart>'
    archive = tmp_path / "A.ES.SDGC.BU.28900.zip"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("A.ES.SDGC.BU.28900.building.gml", GML.format(building).encode("iso-8859-1"))
        out.writestr("A.ES.SDGC.BU.28900.buildingpart.gml", GML.format(part).encode("iso-8859-1"))
    (found,), (piece,) = catastro.read(archive)
    assert (found.id, found.year, found.use, found.condition) == ("ES.SDGC.BU.1", 1900, "1_residential", "functional")
    assert found.shape.area == pytest.approx(600 - 100)
    assert (piece.id, piece.floors) == ("ES.SDGC.BU.1_part1", 5)


def test_a_building_has_the_floors_of_its_highest_third_and_keeps_its_low_wings():
    tall, wing = shapely.box(0, 0, 20, 20), shapely.box(20, 0, 50, 20)
    record = modern.Record("b", shapely.box(0, 0, 50, 20), 1965, "1_residential", [(tall, 9), (wing, 1)])
    main, low = modern._floors(record)
    assert main == 9 and [f for _, f in low] == [1]
    body, lower = modern._split(record, main, low)
    assert sum(p.area for p in body) == pytest.approx(400, rel=0.02) and lower[0][1] == 1


@pytest.mark.parametrize(("start", "floors", "use", "kind"), [
    (1750, 3, "", "plastered"), (1890, 5, "", None), (1925, 2, "house", "villa"), (1968, 7, "", None), (2006, 40, "", "glass"), (1975, 2, "industrial", "hall")])
def test_todays_houses_look_their_age(start, floors, use, kind):
    house = modern.House("h", shapely.box(0, 0, 30, 30), start, floors, "", {"building": use or "apartments"}, [])
    found = modern.look(house, np.random.default_rng(0))[0]
    if kind:
        assert found == kind
    else:
        assert found in ({"umbertine", "haussmann", "plastered"} if start < 1940 else {"redbrick", "council", "slab"})


def test_a_house_on_the_front_leaves_broken_walls_until_the_ground_is_cleared():
    house = Building(shapely.box(0, 0, 20, 12), "plastered", 12, 1890, 1937)
    pieces = fabric.ruins(house, 1937, 1960, np.random.default_rng(3))
    assert pieces and all(p.start == 1937 and p.end <= 1951 and p.height < 12 for p in pieces)
    # Broken walls around a low heap of rubble in earth colours, not a solid block.
    walls = [p for p in pieces if p.kind == "ruin"]
    assert walls and sum(p.shape.area for p in walls) < 0.4 * house.shape.area
    assert any(p.kind == "adobe" and p.height < 3 for p in pieces)


def test_streams_wind_and_the_river_ran_in_narrow_channels_before_its_walls():
    stream = waters.course({"points": [[40.41, -3.72], [40.42, -3.71]], "width": 6})
    assert 8000 < stream.area < 16000
    river, line = shapely.box(-40, -3000, 0, 3000), shapely.LineString([(-20, -3000), (-20, 3000)])
    old = waters.wandering(river, line)
    # Narrower than the river held by today's weirs, winding away from its line, and split around bars of sand.
    assert old.area < 0.5 * river.area
    assert old.difference(line.buffer(12)).area > 0.2 * old.area
    assert any(len(p.interiors) for p in shapely.get_parts(old))


def test_a_house_outside_the_old_town_has_one_before_it_from_1850_at_the_earliest():
    class Early:
        def year(self, _):
            return 1700

    town = shapely.box(-500, -500, 0, 500)
    out, inside = (modern.House(n, shapely.box(x, 0, x + 20, 15), 1960, 6, "", {"building": "apartments"}, []) for n, x in (("a", 100), ("b", -100)))
    gone = fabric.before([out, inside], Early(), shapely.Polygon(), town)
    assert gone and all(b.start >= 1850 and b.end <= 1960 and b.shape.intersects(out.shape) for b in gone)


def test_the_suburbs_fill_from_the_old_town_outwards_and_along_the_roads():
    from atlas.derivations.city.quarters import Quarter

    old = shapely.box(-100, -100, 100, 100)
    suburb = Quarter("suburb", shapely.box(-600, -600, 600, 600).difference(old), np.array([1400, 1600]), np.array([0.1, 0.9]), 300)
    geography = {"streets": []}
    ranks = fabric.outward(geography, [Quarter("old", old, np.array([900, 1000]), np.array([0.2, 0.8]), 300), suburb])
    near, edge = shapely.box(110, -20, 130, 0), shapely.box(570, -20, 590, 0)
    found = np.mean([ranks(suburb, [near, edge], np.random.default_rng(i)) for i in range(40)], axis=0)
    assert found[0] < found[1] - 0.3
