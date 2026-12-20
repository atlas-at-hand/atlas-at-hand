from pathlib import Path
import numpy as np
import pytest
from affine import Affine
from PIL import Image

from atlas.catalogue import Product, Snapshot, Uncertainty, Values
from atlas.derivations import paleomist as paleomist_derivation
from atlas.importers import ice7g_na, paleomist
from atlas.masks import wrapped_labels
from atlas.surface import SurfaceClass


def product(**overrides):
    fields = dict(
        id="x.terrain", layer="terrain", variant="surface", reconstruction="X", reconstruction_id="x",
        source_id="x", evidence_class="reconstruction", method="m", spatial_resolution_m=1,
        uncertainty=Uncertainty(state="unknown"), epoch=1950, epoch_assumed=True, attribution="a",
        citation="c", publishable=False, rectangle=(-180, -90, 180, 90), legend=(),
        values=Values(quantity="elevation", units="m", base=("x/base.tif",)),
        snapshots=(Snapshot(year=0, original_date="0", original_unit="ka BP", grid="a.webp",
                            values="a.tif"),),
    )
    return Product(**(fields | overrides))


def test_products_must_use_a_variant_of_their_layer():
    product()
    product(layer="coastline", variant="default")
    with pytest.raises(ValueError):
        product(variant="default")
    with pytest.raises(ValueError):
        product(layer="coastline", variant="bedrock")


def paleomist_slice(paleo, base, ice):
    as_grid = lambda v: np.array(v, dtype=np.float32).reshape(1, len(v))
    return paleomist.Slice(age_ka=0, paleo_topography=as_grid(paleo), base_topography=as_grid(base),
                           ice_thickness=as_grid(ice), sea_level=as_grid([0] * len(paleo)))


def test_paleomist_classes_float_thin_ice_on_deep_sea_floor():
    # Sea, land, ice resting on the ground, ice too thin to rest on 600 m of water, and a smoothing tail.
    data = paleomist_slice(paleo=[-100, 50, 1500, -300, -99.5], base=[-100, 50, 500, -600, -100],
                           ice=[0, 0, 1000, 300, 0.5])
    assert paleomist_derivation.classify(data).tolist() == [[
        SurfaceClass.OCEAN, SurfaceClass.LAND, SurfaceClass.GROUNDED_ICE, SurfaceClass.FLOATING_ICE, SurfaceClass.OCEAN]]
    surface = paleomist_derivation.surface(data, paleomist_derivation.classify(data))
    # Below floating ice the height is how far the ice falls short of resting on the ground, or the sea floor.
    assert surface[0, 3] == pytest.approx(300 - 600 * 1028 / 910)
    assert surface[0, [0, 1, 2]].tolist() == [-100, 50, 1500]


def test_paleomist_nodes_reach_cells_bilinearly_before_classes():
    # Nodes every 90 degrees: rows at 90, 0 and -90, columns at -180, -90, 0 and 90 east.
    nodes = np.array([[0, 0, 0, 0], [0, 10, 20, 30], [0, 0, 0, 0]], dtype=np.float32)
    smooth = paleomist_derivation.bilinear(nodes, (4, 8))
    # Centre at 22.5 N and -67.5 E: a quarter of the way from the node row at 0 to the pole, between -90 and 0 east.
    assert smooth[1, 2] == pytest.approx(0.75 * (0.75 * 10 + 0.25 * 20))
    # Longitudes wrap: the centre at 157.5 E lies between 90 E (30) and -180 (0).
    assert smooth[1, 7] == pytest.approx(0.75 * (0.25 * 30))
    # Ice from 0 to 6 m thick on the nodes: classes follow the thickness interpolated to the cells.
    data = paleomist.Slice(age_ka=5, paleo_topography=nodes * 0, base_topography=nodes * 0 + 100,
                           ice_thickness=nodes * 0.2, sea_level=nodes * 0)
    cells = paleomist_derivation.to_cells(data, (4, 8))
    assert cells.paleo_topography[1, 2] == pytest.approx(100 + 0.2 * smooth[1, 2])
    expected = np.where(cells.ice_thickness >= 1, SurfaceClass.GROUNDED_ICE, SurfaceClass.LAND)
    assert (paleomist_derivation.classify(cells) == expected).all() and (expected == SurfaceClass.LAND).any()


def test_regions_join_across_180_degrees_at_corners():
    mask = np.zeros((4, 6), bool)
    mask[1, 0] = mask[2, 5] = mask[1, 3] = True
    labels, _ = wrapped_labels(mask, corners=True)
    assert labels[1, 0] == labels[2, 5] != labels[1, 3]
    assert sorted(np.unique(labels).tolist()) == [0, 1, 2]


def observed_ice(ice, shelf, thickness):
    return paleomist_derivation.Observed(ice=np.array(ice, bool), shelf=np.array(shelf, bool),
                                         thickness=np.array(thickness, np.float32))


def test_paleomist_observed_ice_needs_ten_metres_and_floats_by_gebco():
    # 30 arc-second rows: a shelf 300 m thick on 600 m of water, ice on land, a lake and a metre of rounding.
    surface = np.array([[33, 33, 1500, 1500, 5, 5, -4000, -4000]], np.float32).repeat(2, axis=0)
    sub_ice = np.array([[-600, -600, 500, 500, -20, -20, -4001, -4001]], np.float32).repeat(2, axis=0)
    seen = paleomist_derivation.observed(surface, sub_ice, (1, 4))
    assert seen.ice.tolist() == [[True, True, True, False]]
    assert seen.shelf.tolist() == [[True, False, False, False]]
    assert seen.thickness[0, :2].tolist() == [633, 1000]
    assert seen.classes.tolist() == [[SurfaceClass.FLOATING_ICE, SurfaceClass.GROUNDED_ICE, SurfaceClass.GROUNDED_ICE, 0]]


def test_paleomist_adds_todays_shelf_while_the_model_keeps_its_ice_beside_it():
    # One row of cells: the model's ice of today in the first five, a shelf it lacks in the next two, then open
    # sea, wide enough to be no hole in the ice.
    def row(ice, shelf, sea):
        return [[ice] * 5 + list(shelf) + [sea] * 22]

    seen = observed_ice(row(1, (1, 1), 0), row(0, (1, 1), 0), row(900, (400, 300), 0))
    present = np.array(row(2, (0, 0), 0), np.uint8)
    now = paleomist_derivation.today(seen, present)
    assert (now.regions[0, 5:7] > 0).all() and not now.regions[0, 7:].any()
    assert now.added(present, 2.5)[0, :9].tolist() == [False] * 5 + [True, True, False, False]
    # The model's grounding line lies landward of today's: open water stays.
    retreated = np.array([[2, 2, 2, 0, 0] + [0] * 24], np.uint8)
    assert not now.added(retreated, 2.5).any()

    def slice_of(age, thickness, base):
        thickness, base = np.array(thickness, np.float32), np.array(base, np.float32)
        return paleomist.Slice(age_ka=age, paleo_topography=base + thickness, base_topography=base,
                               ice_thickness=thickness, sea_level=base * 0)

    today_slice = slice_of(0, row(900, (0, 0), 0), row(100, (-600, -600), -900))
    classes, delta, thickness = paleomist_derivation.snapshot(today_slice, today_slice, now)
    assert classes[0, :9].tolist() == [2] * 5 + [3, 3, 0, 0] and not delta.any()
    assert thickness[0, :7].tolist() == [900] * 5 + [400, 300]
    # Earlier, the model grounds ice on the first cell of the shelf. Its change counts from the sea floor of today.
    earlier = slice_of(10, row(1200, (900, 0), 0), row(90, (-610, -610), -910))
    classes, delta, thickness = paleomist_derivation.snapshot(earlier, today_slice, now)
    assert classes[0, :9].tolist() == [2] * 6 + [3, 0, 0]
    assert delta[0, :7].tolist() == [290] * 5 + [890, -10]
    assert thickness[0, 5:7].tolist() == [900, 300]


def test_ice7g_bedrock_subtracts_thickness_only_under_grounded_ice():
    as_grid = lambda v: np.array(v, dtype=np.float64).reshape(1, 4)
    data = ice7g_na.Slice(
        lat=np.array([0.0]), lon=np.array([0.5, 1.5, 2.5, 3.5]),
        topo=as_grid([2000, -600, 50, -40]), stgit=as_grid([1500, 300, 0, 0]),
    )
    # Grounded: surface minus thickness. Floating: Topo is already the sea floor. Ice-free: Topo.
    assert ice7g_na.model_bedrock(data).tolist() == [[500, -600, 50, -40]]


def test_despeckle_takes_small_patches_and_holes_and_joins_across_180_degrees():
    from atlas.masks import despeckle

    ice = np.zeros((8, 12), bool)
    ice[1, 1] = True  # a speck
    ice[4:8, 0:2] = ice[4:8, 11] = True  # one patch across 180 degrees
    ice[0:4, 5:10] = True
    ice[1, 7] = False  # a small hole
    out = despeckle(ice, cells=3, holes=3)
    assert not out[1, 1] and out[1, 7] and out[4:8, 11].all() and out[4:8, 0:2].all()


def test_ice7g_fine_keeps_a_lone_ice_cell_round_and_near_its_size():
    from atlas import ice7g_fine

    lat, lon = np.arange(-89.5, 90), np.arange(0.5, 360)
    stgit = np.zeros((180, 360))
    stgit[90, 10] = 500  # the cell from 0 to 1 N, 10 to 11 E
    data = ice7g_na.Slice(lat, lon, np.full((180, 360), 1000.0), stgit)
    ice = ice7g_fine.ice_mask(data, ice7g_fine.level_relief(ice7g_na.Slice(lat, lon, data.topo, np.zeros((180, 360))), 1000))
    rows, cols = np.nonzero(ice)
    # Rows 534 to 539 and columns 1140 to 1145 are the model cell on the 10 arc-minute grid.
    assert 0.7 * 36 < ice.sum() < 1.5 * 36
    assert abs(rows.mean() - 536.5) < 0.5 and abs(cols.mean() - 1142.5) < 0.5
    # Rounded: the corners of the cell are not ice.
    assert not ice[534, 1140] and not ice[539, 1145]


def test_bilinear_points_keeps_leading_axes_and_wraps():
    from atlas.regrid import bilinear_points

    lat = np.array([-45.0, 45.0])
    lon = np.array([45.0, 135.0, 225.0, 315.0])
    grid = np.stack([np.zeros((2, 4)), np.array([[0, 0, 0, 8], [0, 0, 0, 8]], dtype=float)])
    out = bilinear_points(grid, lat, lon, np.array([0.0, 45.0]), np.array([0.0, 315.0]))
    assert out.shape == (2, 2)
    assert out[1].tolist() == [4.0, 8.0]


def test_model_rsl_interpolates_in_time_and_flips_the_sign():
    from atlas.derivations.gapslip import ModelSeries

    lat = np.array([-45.0, 45.0])
    lon = np.array([90.0, 270.0])
    # Height above sea level grows by 100 m at 10 ka, so sea level was 100 m lower.
    delta = np.stack([np.zeros((2, 2)), np.full((2, 2), 100.0)])
    series = ModelSeries("M", "m", np.array([0.0, 10.0]), delta, lat, lon)
    out = series.rsl(np.array([5.0, 10.0, 12.0]), np.zeros(3), np.zeros(3))
    assert out[:2].tolist() == [-50.0, -100.0] and np.isnan(out[2])

    # Ice in one cell at 10 ka flags points that draw on that cell.
    ice = np.zeros((2, 2, 2))
    ice[1, 1, 1] = 1  # north-east cell at 10 ka
    iced = ModelSeries("M", "m", np.array([0.0, 10.0]), delta, lat, lon, ice)
    flags = iced.near_ice(np.array([5.0, 5.0]), np.array([30.0, -45.0]), np.array([200.0, 90.0]))
    assert flags.tolist() == [True, False]


def test_judging_index_and_limiting_points():
    from atlas.derivations.gapslip import judge

    assert judge("index", -50, 2, 3, -52) == {"rsl": -52, "residual": -2, "consistent": True, "near_ice": False}
    assert judge("index", -50, 2, 3, -54)["consistent"] is False
    # Marine-limiting: sea level was at least rsl - lower.
    assert judge("marine_limiting", -50, 2, 3, -40)["consistent"] is True
    assert judge("marine_limiting", -50, 2, 3, -60)["consistent"] is False
    # Terrestrial-limiting: sea level was at most rsl + upper.
    assert judge("terrestrial_limiting", -50, 2, 3, -60)["consistent"] is True
    assert judge("index", -50, 2, 3, float("nan"))["residual"] is None


def test_catalogue_lists_the_baseline_reconstruction_first(tmp_path):
    import json

    from atlas.catalogue import build_catalogue

    (tmp_path / "products").mkdir()
    # Any valid product will do; the web fixture has one.
    fixture = Path(__file__).parents[2] / "web" / "e2e" / "fixtures" / "catalogue.json"
    base = json.loads(fixture.read_text())["products"][0]
    for pid, rid in (("a.ice", "paleomist"), ("b.ice", "ice-7g_na"), ("c.ice", "other")):
        (tmp_path / "products" / f"{pid}.json").write_text(json.dumps({**base, "id": pid, "reconstruction_id": rid}))
    assert [p.reconstruction_id for p in build_catalogue(tmp_path).products] == ["ice-7g_na", "paleomist", "other"]


def test_worker_count_respects_memory_and_override(monkeypatch):
    from atlas.derivations import common

    monkeypatch.setattr(common.os, "cpu_count", lambda: 16)
    gib = 1024**3
    assert common.worker_count({}, available=5 * gib) == 10
    assert common.worker_count({}, available=128 * gib) == 16
    assert common.worker_count({}, available=gib // 4) == 1
    assert common.worker_count({"ATLAS_WORKERS": "3"}, available=1 * gib) == 3
    with pytest.raises(ValueError):
        common.worker_count({"ATLAS_WORKERS": "0"})


def test_available_memory_reads_meminfo(tmp_path):
    from atlas.derivations.common import available_memory_bytes

    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal:       65536000 kB\nMemAvailable:   2048 kB\n")
    assert available_memory_bytes(meminfo) == 2048 * 1024
    assert available_memory_bytes(tmp_path / "missing") is None


def test_near_ice_counts_only_records_with_a_model_value():
    from atlas.derivations.gapslip import ModelSeries, judge, summarise

    series = ModelSeries("M", "m", np.array([0.0]), np.zeros((1, 2, 2)), np.array([0.0, 1.0]), np.array([0.0, 1.0]))

    def feature(model):
        return {"properties": {"type": "index", "models": {"m": model}}}

    features = [
        feature(judge("index", -50, 2, 3, -51, near_ice=True)),
        feature(judge("index", -50, 2, 3, float("nan"), near_ice=True)),
        feature(judge("index", -50, 2, 3, -51)),
    ]
    summary = summarise(series, features)
    assert summary.near_ice == 1
    assert summary.index_points == 1


def test_slice_grids_hold_the_change_the_bedrock_and_the_thickness(tmp_path, monkeypatch):
    """A made-up 1-degree slice with a block of grounded ice, on the 10 arc-minute grid."""
    import rasterio

    from atlas import ice7g_fine
    from atlas.derivations import ice7g
    from atlas.derivations.common import SHARED

    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    zeros = np.zeros((180, 360))
    # A block of grounded ice, 1500 m thick, from 20 to 60°E and 50 to 70°N, on ground 300 m lower than at present.
    block = np.zeros((180, 360), bool)
    block[140:160, 20:60] = True
    data = ice7g_na.Slice(lat, lon, np.where(block, 1300.0, 100.0), np.where(block, 1500.0, 0.0))
    monkeypatch.setattr(ice7g_na, "read_slice", lambda path: data)
    monkeypatch.setitem(SHARED, "data_dir", tmp_path)
    present = ice7g_na.Slice(lat, lon, zeros + 100, zeros)
    monkeypatch.setitem(SHARED, "present", present)
    monkeypatch.setitem(SHARED, "relief", ice7g_fine.level_relief(present, 100))
    ice7g._slice_grids("a" * 64, "21", tmp_path, {"source_id": "x"})

    def at(name, lat, lon):
        with rasterio.open(tmp_path / "21ka" / name) as dataset:
            value = next(dataset.sample([(lon, lat)]))[0]
            return None if value == dataset.nodata else int(value)

    assert at("surface-change.tif", 60.5, 40.5) == 1200
    assert at("surface-classes.tif", 60.5, 40.5) == SurfaceClass.GROUNDED_ICE
    assert at("surface-classes.tif", 60.5, -40.5) == SurfaceClass.LAND
    # The edge lies halfway between the centres of the model's cells at 19.5 and 20.5°E.
    assert at("surface-classes.tif", 60.5, 19.6) < SurfaceClass.GROUNDED_ICE
    assert at("surface-classes.tif", 60.5, 20.4) == SurfaceClass.GROUNDED_ICE
    assert at("bedrock-change.tif", 60.5, 40.5) == -300
    assert at("bedrock-change.tif", 60.5, -40.5) == 0
    assert at("ice-thickness.tif", 60.5, 40.5) == 1500
    assert at("ice-thickness.tif", 60.5, -40.5) is None
    for name in ("surface.webp", "bedrock.webp", "ice-thickness.webp"):
        assert Image.open(tmp_path / "21ka" / name).size == (2160, 1080)


def test_paleomist_rounded_ice_drops_lone_cells_and_cuts_corners_by_kilometres():
    # Ten arc-minute cells near 80 S, where a cell is 18.5 km tall and 3.2 km wide.
    thickness = np.zeros((1080, 2160), np.float32)
    thickness[1020:1080, :] = 500
    thickness[1000:1020, 100:400] = 500
    thickness[900, 50] = 500
    ice = paleomist_derivation.rounded_ice(thickness)
    assert not ice[900, 50] and ice[1040, 0] and ice[1010, 250]
    # The corner of the step is cut back in both directions.
    assert not ice[1000, 100] and not ice[1000, 399]


def test_ice7g_fine_takes_the_ice_of_a_date_over_the_shelf_and_not_over_deep_water():
    """A made-up sheet on land from 10 to 20°E, with a shelf to the east and deep water to the west."""
    from atlas import ice7g_fine
    from atlas.terrain import interpolate_to_grid

    lat, lon = np.arange(180) - 89.5, np.arange(360) + 0.5
    rows, cols = np.ix_((lat > 50) & (lat < 70), (lon > 10) & (lon < 20))
    topo = np.full((180, 360), -2000.0)
    topo[rows, cols] = 300
    present = ice7g_na.Slice(lat, lon, topo, np.zeros((180, 360)))
    stgit = np.zeros((180, 360))
    stgit[rows, cols] = 1000
    past = ice7g_na.Slice(lat, lon, np.where(stgit > 0, 1300, topo), stgit)
    # GEBCO's ground: the land, a shelf 150 m deep from 20 to 21.5°E, and deep water around them.
    fine_lat = 90 - (np.arange(ice7g_fine.SHAPE[0]) + 0.5) / ice7g_fine.CELLS_PER_DEGREE
    fine_lon = -180 + (np.arange(ice7g_fine.SHAPE[1]) + 0.5) / ice7g_fine.CELLS_PER_DEGREE
    north = (fine_lat > 50) & (fine_lat < 70)
    ground = np.full(ice7g_fine.SHAPE, -2000.0)
    ground[np.ix_(north, (fine_lon > 10) & (fine_lon < 20))] = 300
    ground[np.ix_(north, (fine_lon > 20) & (fine_lon < 21.5))] = -150
    bedrock = interpolate_to_grid(topo, lat, lon, ice7g_fine.SHAPE)
    relief = ice7g_fine.Relief(present, ground, bedrock)

    ice = ice7g_fine.ice_mask(past, relief)
    row = int((90 - 60.1) * ice7g_fine.CELLS_PER_DEGREE)
    at = lambda east: ice[row, int((east + 180) * ice7g_fine.CELLS_PER_DEGREE)]
    level = ice7g_fine.ice_mask(past, ice7g_fine.level_relief(present, 300))
    level_at = lambda east: level[row, int((east + 180) * ice7g_fine.CELLS_PER_DEGREE)]
    # Without relief the edges lie at the model's: 10 and 20°E.
    assert level_at(10.2) and not level_at(9.8) and level_at(19.8) and not level_at(20.2)
    # The shelf takes the ice beyond the model's edge, and deep water does not.
    assert at(20.3) and not at(9.8)
    # Today's ice, which there is none of, keeps the model's edges.
    assert not ice7g_fine.ice_mask(present, relief).any()


def test_rounding_on_the_globe_reaches_as_far_east_to_west_as_north_to_south():
    from atlas.grids import round_on_globe

    grid = np.zeros((180, 360))
    grid[30, 100] = grid[90, 100] = 1  # at 60.5°N and at 0.5°S
    out = round_on_globe(grid, 2.0)
    # At 60°N a cell is half as wide, so the Gaussian spans twice the cells east to west, and none of the sum is lost.
    assert abs(out[30].sum() + out[29].sum() + out[31].sum() - out[90].sum() - out[89].sum() - out[91].sum()) < 1e-3
    assert out[30, 104] > 2 * out[90, 104]
