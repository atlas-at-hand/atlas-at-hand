"""Satellite tiles in formats that phones' GPUs read without unpacking them: ASTC for colour, EAC R11 for opacity.

Each tile file holds the tile's mipmap levels as ASTC 6 x 6 (16 bytes per block of 6 x 6 pixels), then the
same levels of its opacity as EAC R11 (8 bytes per block of 4 x 4), gzipped. web/src/gl/device.ts reads them.

The colours come from ARM's astcenc (Apache-2.0), through astc-encoder-py (MIT). The opacity holds codes that
must come back exactly (landscape.OPACITIES), so EAC is encoded here, to within half a step of 8 bits wherever a
block holds only those codes. The same search measured what EAC would do to terrain heights (docs/memory.md).

An EAC block has a base, a multiplier and one of 16 tables of 8 modifiers, and each pixel picks one of the
table's 8 levels. The layout follows the Khronos Data Format Specification, section 21 (ETC2 and EAC).
"""

from __future__ import annotations

import gzip
from functools import cache

import astc_encoder
import numpy as np

MODIFIERS = np.array([
    [-3, -6, -9, -15, 2, 5, 8, 14], [-3, -7, -10, -13, 2, 6, 9, 12], [-2, -5, -8, -13, 1, 4, 7, 12],
    [-2, -4, -6, -13, 1, 3, 5, 12], [-3, -6, -8, -12, 2, 5, 7, 11], [-3, -7, -9, -11, 2, 6, 8, 10],
    [-4, -7, -8, -11, 3, 6, 7, 10], [-3, -5, -8, -11, 2, 4, 7, 10], [-2, -6, -8, -10, 1, 5, 7, 9],
    [-2, -5, -8, -10, 1, 4, 7, 9], [-2, -4, -8, -10, 1, 3, 7, 9], [-2, -5, -7, -10, 1, 4, 6, 9],
    [-3, -4, -7, -10, 2, 3, 6, 9], [-1, -2, -3, -10, 0, 1, 2, 9], [-4, -6, -8, -9, 3, 5, 7, 8],
    [-3, -5, -7, -9, 2, 4, 6, 8],
], np.int32)
# Pixels within a block in the order of their indices: down each column, columns left to right.
ORDER = np.array([4 * y + x for x in range(4) for y in range(4)])
# R11 steps within half a step of 8 bits.
CLOSE = 4


def blocks(image: np.ndarray) -> np.ndarray:
    """The 4 x 4 blocks of an image, row by row, each as 16 values in the order of their indices. Edges repeat to fill."""
    height, width = image.shape[:2]
    padded = np.pad(image, ((0, -height % 4), (0, -width % 4), *[(0, 0)] * (image.ndim - 2)), mode="edge")
    rows, columns = padded.shape[0] // 4, padded.shape[1] // 4
    out = padded.reshape(rows, 4, columns, 4, *image.shape[2:]).swapaxes(1, 2).reshape(rows * columns, 16, *image.shape[2:])
    return out[:, ORDER]


def levels(base: np.ndarray, multiplier: np.ndarray, table: np.ndarray) -> np.ndarray:
    """The 8 levels of each block of unsigned R11, from 0 to 2047."""
    step = np.where(multiplier == 0, 1, 8 * multiplier)
    return np.clip(8 * base[:, None] + 4 + MODIFIERS[table] * step[:, None], 0, 2047)


def pack(base: np.ndarray, multiplier: np.ndarray, table: np.ndarray, index: np.ndarray) -> np.ndarray:
    """Blocks of 8 bytes, big-endian as the GPU reads them."""
    bits = (base.astype(np.uint64) << 56) | (multiplier.astype(np.uint64) << 52) | (table.astype(np.uint64) << 48)
    for i in range(16):
        bits |= index[:, i].astype(np.uint64) << np.uint64(45 - 3 * i)
    return bits.astype(">u8").view(np.uint8).reshape(-1, 8)


def unpack(data: np.ndarray) -> np.ndarray:
    """The 16 values of each block of 8 bytes, in the order of their indices."""
    bits = np.frombuffer(np.ascontiguousarray(data).tobytes(), ">u8").astype(np.uint64)
    base, multiplier, table = ((bits >> np.uint64(s)) & np.uint64(m) for s, m in ((56, 255), (52, 15), (48, 15)))
    index = np.stack([(bits >> np.uint64(45 - 3 * i)) & np.uint64(7) for i in range(16)], axis=1).astype(np.intp)
    found = levels(base.astype(np.int32), multiplier.astype(np.int32), table.astype(np.intp))
    return np.take_along_axis(found, index, axis=1)


def finish(values: np.ndarray, chosen: np.ndarray) -> np.ndarray:
    """Blocks with the chosen base, multiplier and table, each value taking the nearest level."""
    base, multiplier, table = chosen.T
    found = levels(base, multiplier, table)
    index = np.abs(values[:, :, None] - found[:, None, :]).argmin(axis=2)
    return pack(base, multiplier, table, index)


def encode(values: np.ndarray) -> np.ndarray:
    """R11 blocks for blocks of 16 values each, with the least squared error the search finds.

    Every table and multiplier is tried with a few bases around the one that centres the table on the values.
    """
    values = values.astype(np.int32)
    count = len(values)
    best = np.full(count, np.iinfo(np.int64).max, np.int64)
    chosen = np.zeros((count, 3), np.int32)
    middle = (values.min(axis=1) + values.max(axis=1)) / 2
    for table in range(16):
        centre = (MODIFIERS[table].min() + MODIFIERS[table].max()) / 2
        for multiplier in range(16):
            step = 1 if multiplier == 0 else 8 * multiplier
            guess = np.rint((middle - 4 - centre * step) / 8).astype(np.int32)
            for shift in (-2, -1, 0, 1, 2):
                base = np.clip(guess + shift, 0, 255)
                found = levels(base, np.full(count, multiplier), np.full(count, table))
                error = ((values[:, :, None] - found[:, None, :]) ** 2).min(axis=2).sum(axis=1, dtype=np.int64)
                better = error < best
                best = np.where(better, error, best)
                chosen[better] = np.stack([base, np.full(count, multiplier), np.full(count, table)], axis=1)[better]
    return finish(values, chosen)


@cache
def _holding(wanted: tuple[int, ...]) -> tuple[int, int, int] | None:
    """A base, multiplier and table with a level within CLOSE of every wanted R11 value, if one exists."""
    target = np.array(wanted)
    base = np.arange(256)
    for table in range(16):
        for multiplier in range(16):
            found = levels(base, np.full(256, multiplier), np.full(256, table))
            hits = (np.abs(found[:, :, None] - target).min(axis=1) <= CLOSE).all(axis=1)
            if hits.any():
                return int(base[hits.argmax()]), multiplier, table
    return None


@cache
def _alone() -> np.ndarray:
    """For each R11 value, a base, multiplier and table that hold it exactly."""
    return np.array([_holding((value,)) for value in range(2048)], np.int32)


def opacity_r11(opacity: np.ndarray, codes: tuple[int, ...] = ()) -> bytes:
    """One level of 8-bit opacity as EAC R11, to within half a step of 8 bits where a block has one value or only
    `codes`, which one table must hold together. The search encodes the other blocks, whose values are means."""
    values = np.rint(blocks(opacity).astype(np.float32) * 2047 / 255).astype(np.int32)
    chosen = _alone()[values[:, 0]]
    alone = (values == values[:, :1]).all(axis=1)
    rest = ~alone
    if codes:
        wanted = np.rint(np.array(codes) * 2047 / 255).astype(np.int32)
        held = _holding(tuple(sorted(set(wanted.tolist()))))
        if held is None:
            raise ValueError(f"no block of EAC holds the opacities {codes} together")
        coded = rest & np.isin(values, wanted).all(axis=1)
        chosen[coded] = held
        rest &= ~coded
    out = finish(values, chosen)
    if rest.any():
        out[rest] = encode(values[rest])
    return out.tobytes()


# Pixels along a block of ASTC. 6 x 6 is 0.44 bytes a pixel and kept 47.8 dB of 200 tiles of the picture; 4 x 4 is
# 1 byte and kept 57.1 dB, ETC2 0.5 bytes and 39.5 dB.
ASTC_BLOCK = 6


def astc(picture: np.ndarray) -> bytes:
    """One level of colours as ASTC, opaque, so that every bit goes to the colours."""
    rgba = np.dstack([picture[..., :3], np.full(picture.shape[:2], 255, np.uint8)])
    config = astc_encoder.ASTCConfig(astc_encoder.ASTCProfile.LDR, ASTC_BLOCK, ASTC_BLOCK, 1, astc_encoder.ASTCQualityPreset.MEDIUM)
    image = astc_encoder.ASTCImage(astc_encoder.ASTCType.U8, rgba.shape[1], rgba.shape[0], 1, rgba.tobytes())
    return astc_encoder.ASTCContext(config).compress(image, astc_encoder.ASTCSwizzle.from_str("RGBA"))


def mipmaps(image: np.ndarray, count: int) -> list[np.ndarray]:
    """The image and its smaller levels, each the mean of 2 x 2 pixels of the one before, as GPUs make them."""
    out = [image]
    for _ in range(count - 1):
        last = out[-1].astype(np.float32)
        height, width = last.shape[0] // 2, last.shape[1] // 2
        mean = last[: 2 * height, : 2 * width].reshape(height, 2, width, 2, *last.shape[2:]).mean(axis=(1, 3))
        out.append(np.rint(mean).astype(image.dtype))
    return out


def picture_tile(cells: np.ndarray, count: int, codes: tuple[int, ...] = ()) -> bytes:
    """A tile of RGBA and its `count` mipmap levels: the colours as ASTC, then the opacity as EAC R11 (opacity_r11),
    gzipped."""
    found = mipmaps(cells, count)
    data = b"".join([*(astc(level) for level in found), *(opacity_r11(level[..., 3], codes) for level in found)])
    return gzip.compress(data, 9, mtime=0)
