import hashlib

import numpy as np
import pytest

from atlas.fetch import LockedFile
from atlas.gebco_stream import stream_strips

HEADER = b"header bytes"


def _file(grid: np.ndarray, **changes) -> tuple[bytes, LockedFile]:
    body = HEADER + grid[::-1].astype("<i2").tobytes()
    fields = {
        "name": "g.nc", "url": "https://example.org/g.nc", "md5": hashlib.md5(body).hexdigest(),
        "md5_verified": True, "sha256": hashlib.sha256(body).hexdigest(), "size": len(body),
        "retrieved_on": "2026-12-14",
    }
    return body, LockedFile(**(fields | changes))


def _read(body: bytes, file: LockedFile, shape, chunk: int) -> np.ndarray:
    out = np.zeros(shape, np.int16)

    def keep(row, strip):
        out[row:row + len(strip)] = strip

    stream_strips((body[i:i + chunk] for i in range(0, len(body), chunk)), file, keep,
                  height=shape[0], width=shape[1], offset=len(HEADER), strip_rows=2)
    return out


@pytest.mark.parametrize("chunk", [5, 64, 10_000])
def test_strips_rebuild_the_north_up_grid_whatever_the_chunk_size(chunk):
    grid = np.arange(8 * 6, dtype=np.int16).reshape(8, 6) - 20
    body, file = _file(grid)
    np.testing.assert_array_equal(_read(body, file, grid.shape, chunk), grid)


def test_a_changed_byte_fails_the_checksum():
    grid = np.zeros((4, 4), np.int16)
    body, file = _file(grid)
    with pytest.raises(RuntimeError, match="checksum"):
        _read(body[:-1] + b"\x01", file, grid.shape, 7)
