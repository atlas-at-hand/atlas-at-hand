import io

import numpy as np
from PIL import Image

from atlas.grids import compand, encode, expand, mean_blocks


def test_mean_blocks():
    np.testing.assert_array_equal(mean_blocks(np.array([[1, 3, 10, 10], [5, 7, 10, 11]], np.int16), 2), [[4, 10.25]])


def test_companding_is_exact_near_sea_level_and_within_half_a_step_elsewhere():
    z = np.arange(-11000, 9000, dtype=np.int16)
    back = expand(compand(z))
    near = np.abs(z) <= 200
    np.testing.assert_array_equal(back[near], z[near])
    step = 1 + np.maximum(np.abs(z.astype(float)) - 200, 0) / 200
    assert np.all(np.abs(back - z) <= step * 0.51)


def decode(body: bytes) -> tuple[np.ndarray, np.ndarray]:
    rgb = np.asarray(Image.open(io.BytesIO(body)).convert("RGB")).astype(np.int32)
    return rgb[..., 0] * 256 + rgb[..., 1] - 32768, rgb[..., 2]


def test_encoding_is_lossless():
    rng = np.random.default_rng(1)
    values, classes = rng.integers(-32768, 32767, (40, 30)), rng.integers(0, 4, (40, 30))
    for a, b in zip(decode(encode(values, classes)), (values, classes)):
        np.testing.assert_array_equal(a, b)


def test_encoding_rounds_to_whole_metres():
    np.testing.assert_array_equal(decode(encode(np.array([[-1269.7, 0.4], [3624.8, -0.6]])))[0], [[-1270, 0], [3625, -1]])
