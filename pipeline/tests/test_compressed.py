import gzip
import itertools

import numpy as np

from atlas import compressed
from atlas.derivations import landscape, reservoirs


def test_blocks_hold_their_pixels_down_each_column():
    image = np.arange(64).reshape(8, 8)
    found = compressed.blocks(image)
    assert found.shape == (4, 16)
    # The second block of the first row: column 4 from the top, then column 5.
    assert found[1, :5].tolist() == [4, 12, 20, 28, 5]


def test_r11_has_8_levels_for_16_values():
    values = np.stack([np.full(16, 1500), 1024 + np.arange(16) * 2])
    found = compressed.unpack(compressed.encode(values))
    assert (found[0] == 1500).all()
    # 16 heights 2 m apart come back up to 4 m off: a terrain tile's coast would move by that much (docs/memory.md).
    assert np.abs(found[1] - values[1]).max() == 4


def test_the_opacities_of_dams_and_dry_land_come_back_side_by_side():
    codes = set(landscape.OPACITIES)
    assert codes == {255, landscape.DRY, *(255 - round(short * 255) for short in reservoirs.SHORT.values())}
    assert len(codes) == 5
    rng = np.random.default_rng(1)
    for count in range(1, 6):
        for chosen in itertools.combinations(sorted(codes), count):
            opacity = rng.choice(chosen, (8, 8)).astype(np.uint8)
            data = np.frombuffer(compressed.opacity_r11(opacity, landscape.OPACITIES), np.uint8).reshape(-1, 8)
            found = compressed.unpack(data) * 255 / 2047
            assert np.abs(found - compressed.blocks(opacity)).max() < 0.5


def test_a_tile_holds_colours_then_opacity_at_every_mipmap_level():
    rng = np.random.default_rng(2)
    cells = rng.integers(0, 256, (16, 16, 4), dtype=np.uint8)
    cells[..., 3] = rng.choice([255, 128, 83], (16, 16))
    data = gzip.decompress(compressed.picture_tile(cells, 3, landscape.OPACITIES))
    # 16, 8 and 4 pixels: 9, 4 and 1 blocks of 6 x 6 of 16 bytes for colours, and 16, 4 and 1 of 4 x 4 of 8 bytes for opacity.
    assert len(data) == 14 * 16 + 21 * 8
    opacity = np.frombuffer(data[14 * 16 : 14 * 16 + 16 * 8], np.uint8).reshape(-1, 8)
    assert np.abs(compressed.unpack(opacity) * 255 / 2047 - compressed.blocks(cells[..., 3])).max() < 0.5
