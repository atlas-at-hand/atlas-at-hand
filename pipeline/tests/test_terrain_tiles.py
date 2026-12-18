"""Terrain tiles, and the case that the WebGL renderer must pass.

shared/gl-case/ is a small made-up release: two terrain sets, one slice, the land
mask and classes computed here without tiles, the world of made_up_world.py and the
town of made_up_city.py. web/e2e draws the
same files and compares. Set ATLAS_WRITE_GL_CASE=1 to write the files again after
changing a format.
"""

import gzip
import io
import json
import os
from pathlib import Path

import numpy as np
from made_up_city import write_city
from made_up_world import write_world
from PIL import Image

from atlas.catalogue import LegendEntry, Product, Snapshot, Uncertainty, ValueClass, Values, build_catalogue, write_product
from atlas.derivations.common import RELIEF_RAMP, THICKNESS_RAMP, write_grid
from atlas.derivations import reservoirs
from atlas.derivations.landscape import change_image, wild_image, with_dry, write_picture
from atlas.derivations.sea_ice import SEA_ICE_COLOUR
from atlas.grids import compand, expand
from atlas.paths import REPO
from atlas.terrain import interpolate_to_grid, upsample_nearest
from atlas.terrain_tiles import Grid, base_paths, window, write_set

CASE = REPO / "shared" / "gl-case"
TILE, BORDER = 10, 3
SHAPE = (40, 80)
LAKE_LEVEL = 600


def read_image(path: Path) -> tuple[np.ndarray, np.ndarray]:
    rgb = np.asarray(Image.open(io.BytesIO(path.read_bytes())).convert("RGB")).astype(np.int32)
    return rgb[..., 0] * 256 + rgb[..., 1] - 32768, rgb[..., 2]


def write_case(out: Path) -> None:
    rng = np.random.default_rng(20261215)
    surface = (np.kron(rng.integers(-4000, 4000, (10, 20)), np.ones((4, 4), int)) // 8
               + rng.integers(-60, 60, SHAPE)).astype(np.int16)
    mask = np.zeros((10, 20), bool)
    mask[7:, 3:9] = True
    under = (surface - 900).astype(np.int16)
    shared = Grid(surface)
    sizes = {"tile": TILE, "border": BORDER, "levels": 2, "overviews": (4, 2)}
    write_set(out, "surface", shared, **sizes)
    write_set(out, "other", Grid(surface, under, mask), shared, **sizes)

    # Multiples of 64 m stay whole when interpolated at the eighths between cell centres.
    delta = rng.integers(-10, 10, (10, 20)) * 64
    classes = rng.integers(0, 4, (10, 20)).astype(np.uint8)
    write_grid(out / "model/21ka/surface.webp", delta, classes)
    write_grid(out / "model/0ka/surface.webp", np.zeros_like(delta), np.ones_like(classes))
    write_grid(out / "model/21ka/ice-thickness.webp", np.where(classes >= 2, 1500, 0), classes)
    write_grid(out / "model/0ka/ice-thickness.webp", np.zeros_like(delta), np.ones_like(classes))

    # Sea ice over the north, in a source that has no sea west of 90 W.
    share = np.where(np.arange(10)[:, None] < 5, 500, -500) * np.ones((1, 20), int)
    write_grid(out / "model/21ka/sea-ice.webp", share, np.ones((10, 1), int) * (np.arange(20) >= 5))
    write_grid(out / "model/0ka/sea-ice.webp", np.full((10, 20), -500), np.ones((10, 20), int))

    # Green ground west of Greenwich and tan ground east of it, dry below sea level east of 90 E, and more red at 21 ka.
    west = np.broadcast_to(np.arange(80) < 40, SHAPE)
    ground = np.where(west[..., None], (40, 80, 30), (150, 120, 80)).astype(np.uint8)
    # A reservoir in the west, whose dam is there today but not at 21 ka.
    short = np.zeros(SHAPE, np.uint8)
    short[:28, 14:38] = round(reservoirs.SHORT[2004] * 255)
    picture = with_dry(ground, np.broadcast_to(np.arange(80) >= 60, SHAPE), short)
    write_picture(out, picture, tile=TILE, border=BORDER, levels=2, overviews=(4, 2), quality=None)
    # A lake up to 600 m in the south-west at 21 ka.
    level = np.zeros((10, 20))
    level[7:9, :3] = LAKE_LEVEL
    # Dark green woods instead of later farmland in the south-east at 21 ka.
    woods = np.zeros((10, 20, 1))
    woods[7:, 10:] = 1
    for age, red, lake in ((21, 60, level), (0, 0, None)):
        (out / f"model/{age}ka/change.webp").write_bytes(change_image(np.full((10, 20, 3), (red, 0, 0)), lake))
        (out / f"model/{age}ka/wild.webp").write_bytes(wild_image(np.full((10, 20, 3), (10, 60, 10)), woods * (age > 0), quality=None))

    def product(name: str, layer: str, variant: str, grid: str, **fields) -> Product:
        return Product(
            id=f"model.{name}", layer=layer, variant=variant, reconstruction="Test model", reconstruction_id="model",
            source_id="test", evidence_class="derived_estimate", method="Made up.", spatial_resolution_m=None,
            uncertainty=Uncertainty(state="unknown"), epoch=1950, epoch_assumed=True, attribution="Made-up test data",
            citation="None.", publishable=True, rectangle=(-180, -90, 180, 90),
            snapshots=tuple(Snapshot(year=1950 - age * 1000, original_date=str(age), original_unit="ka BP",
                                     grid=f"model/{age}ka/{grid}.webp",
                                     wild=f"model/{age}ka/wild.webp" if layer == "biome" else None,
                                     dams=reservoirs.window(2004) if layer == "biome" and age == 0 else None) for age in (21, 0)),
            **fields)

    labels = ("Ocean", "Land", "Grounded ice", "Floating ice")
    ice = (LegendEntry(label=labels[2], colour="#f4f8fb"), LegendEntry(label=labels[3], colour="#8fcbe3"))
    for item in (
        product("terrain", "terrain", "surface", "surface", legend=(), ramp=RELIEF_RAMP, terrain="terrain/surface.json"),
        product("bedrock", "terrain", "bedrock", "surface", legend=(), ramp=RELIEF_RAMP, terrain="terrain/other.json"),
        product("coastline", "coastline", "default", "surface", terrain="terrain/other.json", floating_is_sea=True,
                legend=(LegendEntry(label="Coastline", colour="#1e2a33"),)),
        product("ice", "ice", "extent", "surface", legend=ice, values=Values(
            quantity="surface_class", classes=tuple(ValueClass(value=i, label=v) for i, v in enumerate(labels)))),
        product("sea-ice", "sea_ice", "default", "sea-ice", legend=(LegendEntry(label="Sea ice all year", colour=SEA_ICE_COLOUR),)),
        product("landscape", "biome", "default", "change", legend=(), picture="landscape/picture.json"),
        product("ice-thickness", "ice", "thickness", "ice-thickness", legend=(), ramp=THICKNESS_RAMP,
                values=Values(quantity="thickness", units="m")),
    ):
        write_product(out, item)
    build_catalogue(out)

    # The same rule without tiles, textures or half floats.
    base = expand(compand(np.where(upsample_nearest(mask, SHAPE), under, surface)))
    lat = -90 + (np.arange(10) + 0.5) * 18
    # interpolate_to_grid takes south-to-north rows and longitudes from 0.
    model = np.roll(delta[::-1], -10, axis=1).astype(np.float32)
    z = base + interpolate_to_grid(model, lat, (np.arange(20) + 0.5) * 18, SHAPE)
    fine = upsample_nearest(classes, SHAPE)
    land = (z > 0) & (fine != 3)
    # Leave out cells too close to sea level for half floats to agree on.
    sure = (np.abs(z) > 4) | (fine == 3)
    (out / "expected.json").write_text(json.dumps({
        "land": ["".join("?" if not s else str(int(v)) for v, s in zip(*row)) for row in zip(land, sure)],
        "classes": ["".join(map(str, row)) for row in fine],
        "low": ["".join(str(int(v)) for v in row) for row in z < LAKE_LEVEL],
    }, indent=1) + "\n")


def test_the_shared_renderer_case_is_what_the_pipeline_writes(tmp_path, monkeypatch):
    def write(out: Path) -> None:
        write_world(out, tmp_path / "work")
        write_city(out)
        write_case(out)

    if os.environ.get("ATLAS_WRITE_GL_CASE"):
        write(CASE)
    # The release takes the name of its directory.
    made = tmp_path / CASE.name
    write(made)
    names = {str(p.relative_to(made)) for p in made.rglob("*") if p.is_file()}
    assert names == {str(p.relative_to(CASE)) for p in CASE.rglob("*") if p.is_file()}
    for name in sorted(names):
        if name.endswith(".webp"):
            # Encoders may pack the same numbers into different bytes.
            a, b = (np.asarray(Image.open(root / name).convert("RGBA")) for root in (made, CASE))
            np.testing.assert_array_equal(a, b)
        elif name.endswith((".bin", ".gz")):
            a, b = (gzip.decompress((root / name).read_bytes()) for root in (made, CASE))
            assert a == b, name
        else:
            a, b = (json.loads((root / name).read_text()) for root in (made, CASE))
            for document in (a, b):
                if isinstance(document, dict):
                    document.pop("generated_at", None)
            assert a == b, name
    expected = json.loads((made / "expected.json").read_text())
    land = "".join(expected["land"])
    assert land.count("?") < 0.02 * len(land)
    assert min(land.count("0"), land.count("1")) > 0.2 * len(land)


def test_a_set_stores_only_the_tiles_that_differ(tmp_path):
    write_case(tmp_path)
    index = json.loads((tmp_path / "terrain/other.json").read_text())
    # The other surface fills rows 28 to 39 and columns 12 to 35, so with borders
    # it touches tile rows 2 to 3 and columns 0 to 3 at the fine level.
    assert {n for n in index["own"] if n.startswith("1/")} == {f"1/{r}/{c}" for r in (2, 3) for c in (0, 1, 2, 3)}
    stored = {str(p.relative_to(tmp_path / "terrain/other"))[:-5] for p in (tmp_path / "terrain/other/1").rglob("*.webp")}
    assert stored == {n for n in index["own"] if n.startswith("1/")}
    assert json.loads((tmp_path / "terrain/surface.json").read_text())["own"] == []


def test_tile_borders_wrap_east_and_west_and_repeat_at_the_poles():
    grid = np.arange(8 * 16, dtype=np.int16).reshape(8, 16)
    corner = window(Grid(grid), 0, 0, tile=4, border=1)
    assert corner.shape == (6, 6)
    np.testing.assert_array_equal(corner[0], corner[1])
    np.testing.assert_array_equal(corner[1], [15, 0, 1, 2, 3, 4])
    last = window(Grid(grid), 1, 3, tile=4, border=1)
    np.testing.assert_array_equal(last[-1], [123, 124, 125, 126, 127, 112])
    np.testing.assert_array_equal(last[-1], last[-2])


def test_a_grid_switches_to_the_other_surface_under_the_mask():
    main, other = np.zeros((4, 8), np.int16), np.ones((4, 8), np.int16)
    mask = np.array([[False] * 4, [True, False, False, True]])
    grid = Grid(main, other, mask)
    np.testing.assert_array_equal(grid.rows(1, 3), [[0] * 8, [1, 1, 0, 0, 0, 0, 1, 1]])


def test_ice7g_base_takes_the_sub_ice_grid_only_where_gebco_ice_floats():
    from atlas.terrain_tiles import ice7g_grid

    # One model cell of floating ice over four GEBCO cells: a shelf 40 m high over 600 m of sea,
    # grounded ice 300 m high on ground 500 m deep, open sea, and land.
    surface = np.array([[40, 300], [-200, 100]], np.int16)
    sub_ice = np.array([[-600, -500], [-200, 100]], np.int16)
    grid = ice7g_grid(surface, sub_ice, np.array([[True]]))
    np.testing.assert_array_equal(grid.rows(0, 2), [[-600, 300], [-200, 100]])


def test_the_inspector_reads_a_sets_own_raster_first():
    assert base_paths("surface") == ("terrain/surface.tif",)
    assert base_paths("sub-ice") == ("terrain/sub-ice.tif", "terrain/surface.tif")
