"""Numbers stored in images, for the web app's renderer (web/src/gl/).

Lossless WebP images carry numbers, not colours. Red and green are the high and
low byte of an int16 offset by 32768, and blue is free for a surface class. The
browser decodes them off the main thread and the GPU turns them into heights.
web/src/gl/shaders.ts holds the inverse.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image


def compand(elevation: np.ndarray) -> np.ndarray:
    """Display heights: whole metres to 200 m above or below sea level, then steps growing with height.

    The step is 1 + (|z| - 200) / 200 m, so 5 m at 1000 m and 20 m at 4000 m.
    """
    z = elevation.astype(np.float32)
    size = np.abs(z)
    far = 200 + 200 * np.log1p(np.maximum(size - 200, 0) / 200)
    return np.rint(np.sign(z) * np.where(size > 200, far, size)).astype(np.int16)


def expand(code: np.ndarray) -> np.ndarray:
    """The height in metres for each companded code."""
    size = np.abs(code.astype(np.float32))
    far = 200 + 200 * np.expm1((size - 200) / 200)
    return np.sign(code) * np.where(size > 200, far, size)


def encode(values: np.ndarray, classes: np.ndarray | None = None, *, method: int = 4, quality: int = 50) -> bytes:
    """Whole numbers within int16, and optionally a class per cell, as a lossless WebP."""
    unsigned = (np.rint(values).astype(np.int32) + 32768).astype(np.uint16)
    rgb = np.zeros((*values.shape, 3), dtype=np.uint8)
    rgb[..., 0], rgb[..., 1] = unsigned >> 8, unsigned & 255
    if classes is not None:
        rgb[..., 2] = classes
    out = io.BytesIO()
    Image.fromarray(rgb, "RGB").save(out, "WEBP", lossless=True, method=method, quality=quality)
    return out.getvalue()


def mean_blocks(grid: np.ndarray, factor: int) -> np.ndarray:
    """The mean of each factor x factor block."""
    rows, cols = grid.shape
    blocks = grid.reshape(rows // factor, factor, cols // factor, factor)
    return blocks.mean(axis=(1, 3), dtype=np.float64).astype(np.float32)
