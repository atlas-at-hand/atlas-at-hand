"""Blue Marble: Next Generation, satellite pictures of the land by month.

Quirks are in the source-import skill.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from atlas.fetch import Download

SOURCE_ID = "blue-marble-ng-2004"
WIDTH, HEIGHT = 21600, 10800
BASE = "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base"
JANUARY, JULY = (f"world.2004{month}.3x{WIDTH}x{HEIGHT}.jpg" for month in ("01", "07"))
DOWNLOADS = [Download(JANUARY, f"{BASE}/january/{JANUARY}", None), Download(JULY, f"{BASE}/july/{JULY}", None)]


def read_picture(path: Path) -> np.ndarray:
    """Red, green and blue as bytes, from 90 N and 180 W."""
    limit, Image.MAX_IMAGE_PIXELS = Image.MAX_IMAGE_PIXELS, WIDTH * HEIGHT
    try:
        with Image.open(path) as image:
            if image.size != (WIDTH, HEIGHT):
                raise ValueError(f"expected {WIDTH} x {HEIGHT} pixels, not {image.size}")
            return np.asarray(image.convert("RGB"))
    finally:
        Image.MAX_IMAGE_PIXELS = limit
