import numpy as np
import pytest

from atlas import ice7g_fine, ice_margins
from atlas.importers import ice7g_na
from atlas.surface import SurfaceClass


def square(x0, y0, side, clockwise=True):
    ring = np.array([(x0, y0), (x0, y0 + side), (x0 + side, y0 + side), (x0 + side, y0), (x0, y0)], float)
    return ring if clockwise else ring[::-1]


def disc_mask(grid, radius_m, centre=(0.0, 0.0)):
    col, row = np.meshgrid(np.arange(grid.shape[1]) + 0.5, np.arange(grid.shape[0]) + 0.5)
    x, y = grid.transform @ (col, row)
    return np.hypot(x - centre[0], y - centre[1]) < radius_m


def test_records_keep_holes_open_and_join_records():
    shell, hole = square(0, 0, 100_000), square(30_000, 30_000, 40_000, clockwise=False)
    other = square(200_000, 0, 50_000)
    layer = [[shell, hole], [other]]
    grid = ice_margins.Grid.around(layer, 10_000)
    mask = grid.burn(layer)
    row, col, inside = grid.cells(np.array([10_000.0, 50_000.0, 225_000.0, 150_000.0]), np.array([10_000.0, 50_000.0, 25_000.0, 25_000.0]))
    assert inside.all()
    assert mask[row, col].tolist() == [True, False, True, False]
    # About 100 km² less the hole, plus the other square, in 25 km² cells.
    assert mask.sum() == pytest.approx((100 * 100 - 40 * 40 + 50 * 50) / 25, rel=0.02)
    assert grid.outline(layer).sum() == pytest.approx((100 * 100 + 50 * 50) / 25, rel=0.02)


def test_records_move_to_the_polar_grid():
    ring = np.array([(0.0, 80.0), (90.0, 80.0), (180.0, 80.0), (-90.0, 80.0), (0.0, 80.0)])
    (moved,) = ice_margins.records([(ring,)], "EPSG:4326")[0]
    # 10 degrees from the pole is about 1,110 km on the Lambert grid, towards -y at 0°E.
    assert np.hypot(moved[:, 0], moved[:, 1]) == pytest.approx(1_112_000, rel=0.01)
    assert moved[0, 1] < -1_000_000 and abs(moved[0, 0]) < 1


def made_up_source(keys: dict[float, float]) -> ice_margins.Source:
    """A source of discs around the pole: age in ka to radius in metres."""
    grid = ice_margins.Grid(ice_margins.Affine(5000, 0, -3_000_000, 0, -5000, 3_000_000), (1200, 1200))
    domain = disc_mask(grid, max(keys.values()) + ice_margins.DOMAIN_KM * 1000)
    return ice_margins.Source("made-up", {age: (lambda r=r: disc_mask(grid, r)) for age, r in keys.items()}, grid, domain)


def radius(mask):
    return np.sqrt(mask.sum() * 5000 ** 2 / np.pi)


def test_the_margin_moves_evenly_between_mapped_ages():
    source = made_up_source({10.0: 1_000_000, 12.0: 2_000_000})
    assert radius(source.at(10.0)) == pytest.approx(1_000_000, rel=0.01)
    assert radius(source.at(11.0)) == pytest.approx(1_500_000, rel=0.01)
    assert radius(source.at(11.5)) == pytest.approx(1_750_000, rel=0.01)
    assert source.covers(9.75) and source.covers(12.25)
    assert not source.covers(9.5) and not source.covers(12.5)


def test_margins_replace_the_model_only_in_their_domain_and_range():
    source = made_up_source({10.0: 1_000_000, 12.0: 1_000_000})
    margins = ice_margins.Margins.on([source], ice7g_fine.SHAPE)
    lat = 90 - (np.arange(ice7g_fine.SHAPE[0]) + 0.5) / ice7g_fine.CELLS_PER_DEGREE
    model = np.zeros(ice7g_fine.SHAPE, bool)
    model[lat > 70] = True  # out to about 2,200 km from the pole
    model[lat < -60] = True
    today = np.zeros(ice7g_fine.SHAPE, bool)
    today[lat > 88] = True
    out = margins.apply(model, 11.0, today)
    # Within about 1,000 km of the pole the source's ice; out to 1,150 km its domain without ice; then the model's.
    assert out[lat > 82].all()
    assert not out[(lat < 80.5) & (lat > 80)].any()
    assert out[(lat < 75) & (lat > 70)].all()
    assert (out[lat < 30] == model[lat < 30]).all()
    # Outside the source's range, and at present, the model stays.
    assert (margins.apply(model, 13.0, today) == model).all()
    assert (margins.apply(model, None, today) == model).all()
    # Where the model has ice today, it keeps its own.
    empty = made_up_source({10.0: 0.0, 12.0: 1_000_000})
    kept = ice_margins.Margins.on([empty], ice7g_fine.SHAPE).apply(model, 10.0, today)
    assert kept[lat > 88].all() and not kept[(lat < 87) & (lat > 80)].any()


def test_slice_grids_take_mapped_margins_but_leave_the_present_alone():
    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    zeros = np.zeros((180, 360))
    present = ice7g_na.Slice(lat, lon, zeros + 100, zeros)
    # The model's ice: everything north of 75°N, 1000 m thick.
    north = (lat > 75)[:, None] & np.ones((1, 360), bool)
    past = ice7g_na.Slice(lat, lon, np.where(north, 1100.0, 100.0), np.where(north, 1000.0, 0.0))
    source = made_up_source({10.0: 1_000_000, 12.0: 1_000_000})
    relief = ice7g_fine.level_relief(present, 100)
    relief = ice7g_fine.Relief(relief.present, relief.ground, relief.bedrock, ice_margins.Margins.on([source], ice7g_fine.SHAPE))
    fine_lat = 90 - (np.arange(ice7g_fine.SHAPE[0]) + 0.5) / ice7g_fine.CELLS_PER_DEGREE
    iced = lambda fine: np.isin(fine.classes, [SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE])

    plain = ice7g_fine.slice_grids(past, present, ice7g_fine.level_relief(present, 100))
    mapped = ice7g_fine.slice_grids(past, present, relief, 11.0)
    # The disc of 1,000 km reaches to about 81°N and its domain to 79.6°N; the model's ice to 75°N.
    assert iced(plain)[(fine_lat < 80.5) & (fine_lat > 80)].all()
    assert not iced(mapped)[(fine_lat < 80.5) & (fine_lat > 80)].any()
    assert iced(mapped)[(fine_lat < 79) & (fine_lat > 76)].all()
    assert iced(mapped)[fine_lat > 82].all()
    # The model's thickness stays where the ice stays, and none is made up.
    assert mapped.thickness[fine_lat > 82].max() == pytest.approx(1000, abs=1)
    assert (mapped.thickness[(fine_lat < 80.5) & (fine_lat > 80)] == 0).all()
    # Without an age, as at present, the grids are the model's.
    same = ice7g_fine.slice_grids(past, present, relief)
    assert (same.classes == plain.classes).all() and (same.delta == plain.delta).all()
    today = ice7g_fine.slice_grids(present, present, relief, 0.0)
    assert (today.classes == ice7g_fine.slice_grids(present, present, ice7g_fine.level_relief(present, 100)).classes).all()


def test_shapefile_polygons_read_every_ring_and_skip_empty_records():
    import struct

    from atlas import shapefile

    def record(number, rings):
        points = np.concatenate(rings)
        starts = np.cumsum([0] + [len(r) for r in rings[:-1]])
        body = struct.pack("<i4d2i", 5, *points.min(axis=0), *points.max(axis=0), len(rings), len(points))
        body += struct.pack(f"<{len(rings)}i", *starts) + points.astype("<f8").tobytes()
        return struct.pack(">2i", number, len(body) // 2) + body

    def empty(number):
        return struct.pack(">2i", number, 2) + struct.pack("<i", 0)

    shell, hole = square(0, 0, 10), square(2, 2, 3, clockwise=False)
    body = record(1, [shell, hole]) + empty(2) + record(3, [square(20, 0, 5)])
    header = struct.pack(">7i", 9994, 0, 0, 0, 0, 0, (100 + len(body)) // 2) + struct.pack("<2i4d4d", 1000, 5, 0, 0, 25, 10, 0, 0, 0, 0)
    read = shapefile.polygons(header + body)
    assert len(read) == 2
    assert [len(r) for r in read] == [2, 1]
    assert (read[0][1] == hole).all()
    with pytest.raises(ValueError):
        shapefile.polygons(header[:32] + struct.pack("<i", 1) + header[36:] + body)
