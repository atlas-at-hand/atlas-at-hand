"""Display tiles in Cesium's geographic tiling scheme.

Level z has 2^(z+1) by 2^z tiles of 256 pixels, each covering 180 / 2^z
degrees. Tile rows count from the north, matching {y} in Cesium's
UrlTemplateImageryProvider.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from affine import Affine
from PIL import Image
from rasterio.warp import Resampling, reproject

TILE = 256
EARTH_MEAN_RADIUS_M = 6_371_008.8

# Elevation (m, relative to the slice's sea level) to colour.
SEA_STOPS = [(-8000, "#0b1f3a"), (-4000, "#173a63"), (-1000, "#2c6596"), (-200, "#5f9bc4"), (0, "#a9d0e6")]
LAND_STOPS = [(0, "#5c8a4f"), (300, "#9cb36a"), (1000, "#d2c48a"), (2000, "#b48a5c"), (3500, "#8c6a55"), (5000, "#f2f0ec")]


def level_shape(level: int) -> tuple[int, int]:
    return TILE * 2**level, TILE * 2 ** (level + 1)


def level_transform(level: int) -> Affine:
    height, width = level_shape(level)
    return Affine(360 / width, 0, -180, 0, -180 / height, 90)


def resample(grid: np.ndarray, transform: Affine, level: int, method: Resampling) -> np.ndarray:
    """Resample a global EPSG:4326 grid to the pixel grid of a tile level."""
    out = np.full(level_shape(level), np.nan, dtype=np.float32)
    reproject(
        grid.astype(np.float32), out,
        src_transform=transform, src_crs="EPSG:4326", src_nodata=np.nan,
        dst_transform=level_transform(level), dst_crs="EPSG:4326", dst_nodata=np.nan,
        resampling=method, num_threads=4,
    )
    return out


def _ramp(values: np.ndarray, stops: list[tuple[float, str]]) -> np.ndarray:
    levels = np.array([s for s, _ in stops], dtype=float)
    colours = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for _, c in stops], dtype=float)
    return np.stack([np.interp(values, levels, colours[:, k]) for k in range(3)], axis=-1)


def hypsometric(elevation: np.ndarray) -> np.ndarray:
    """RGB floats 0-255. Land and sea split at 0, the slice's sea level."""
    rgb = np.where((elevation > 0)[..., None], _ramp(elevation, LAND_STOPS), _ramp(elevation, SEA_STOPS))
    return rgb


def hillshade(elevation: np.ndarray, level: int, azimuth: float = 315, altitude: float = 45) -> np.ndarray:
    """Shading 0-1 for a level's pixel grid, with east-west gradients wrapping round the globe."""
    height, width = elevation.shape
    cell = math.radians(180 / height)
    lat = np.radians(90 - (np.arange(height) + 0.5) * 180 / height)
    dx = EARTH_MEAN_RADIUS_M * cell * np.maximum(np.cos(lat), 0.01)[:, None]
    dy = EARTH_MEAN_RADIUS_M * cell
    filled = np.nan_to_num(elevation, nan=0.0)
    gx = (np.roll(filled, -1, axis=1) - np.roll(filled, 1, axis=1)) / (2 * dx)
    gy = (np.vstack([filled[1:], filled[-1:]]) - np.vstack([filled[:1], filled[:-1]])) / (2 * dy)
    # Exaggerate relief more at coarse levels, where slopes average out.
    exaggeration = 2.0 ** max(0, 6 - level)
    slope = np.arctan(exaggeration * np.hypot(gx, gy))
    # The direction the surface faces, downslope, as an angle anticlockwise from east.
    # gx points east and gy points south (rows grow southward), so downslope is (-gx, gy)
    # in east-north terms.
    aspect = np.arctan2(gy, -gx)
    zenith, az = math.radians(90 - altitude), math.radians(450 - azimuth)
    shade = np.cos(zenith) * np.cos(slope) + np.sin(zenith) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(shade, 0, 1)


def shaded_relief(elevation: np.ndarray, level: int) -> np.ndarray:
    """Hypsometric tint multiplied by hillshade, as RGB uint8."""
    shade = hillshade(elevation, level)
    rgb = hypsometric(np.nan_to_num(elevation, nan=0.0)) * (0.55 + 0.45 * shade[..., None] / max(math.cos(math.radians(45)), 1e-6))
    return np.clip(rgb, 0, 255).astype(np.uint8)


def write_level(image: np.ndarray, level: int, out_dir: Path, extension: str) -> int:
    """Cut a level's global image into tiles at out_dir/{z}/{x}/{y}.<extension>."""
    height, width = level_shape(level)
    if image.shape[:2] != (height, width):
        raise ValueError(f"level {level} image must be {width}x{height}")
    mode = "RGBA" if image.shape[-1] == 4 else "RGB"
    count = 0
    for x in range(width // TILE):
        column = out_dir / str(level) / str(x)
        column.mkdir(parents=True, exist_ok=True)
        for y in range(height // TILE):
            tile = Image.fromarray(image[y * TILE:(y + 1) * TILE, x * TILE:(x + 1) * TILE], mode)
            if extension == "webp":
                tile.save(column / f"{y}.webp", quality=82, method=4)
            else:
                tile.save(column / f"{y}.{extension}", optimize=True)
            count += 1
    return count


def outline(mask: np.ndarray, level: int, colour: str, width_px: int = 1) -> np.ndarray:
    """RGBA image of the boundary of a boolean global mask at a level's resolution.

    The mask is sampled by nearest neighbour, and boundary pixels are mask pixels
    with a 4-neighbour outside the mask. East-west neighbours wrap.
    """
    height, width = level_shape(level)
    rows = (np.arange(height) * mask.shape[0]) // height
    cols = (np.arange(width) * mask.shape[1]) // width
    sampled = mask[rows][:, cols]
    edge = np.zeros_like(sampled)
    for _ in range(width_px):
        inside = sampled & ~edge
        neighbours_out = (
            ~np.roll(inside, 1, axis=1) | ~np.roll(inside, -1, axis=1)
            | ~np.vstack([inside[:1], inside[:-1]]) | ~np.vstack([inside[1:], inside[-1:]])
        )
        edge |= inside & neighbours_out
    image = np.zeros((height, width, 4), dtype=np.uint8)
    image[edge] = [int(colour[i:i + 2], 16) for i in (1, 3, 5)] + [255]
    return image


# Ice thickness (m) to colour, light to dark. Cells without ice stay transparent.
THICKNESS_STOPS = [(0, "#eaf3f9"), (500, "#b9d6ea"), (1500, "#6fa3d0"), (2500, "#3b6fb0"), (3500, "#26457f"), (4500, "#1a2552")]
THICKNESS_ALPHA = 225


def thickness_rgba(thickness: np.ndarray) -> np.ndarray:
    """RGBA uint8. NaN means no ice and becomes transparent."""
    ice = np.isfinite(thickness)
    rgba = np.zeros((*thickness.shape, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(_ramp(np.nan_to_num(thickness), THICKNESS_STOPS), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(ice, THICKNESS_ALPHA, 0)
    return rgba
