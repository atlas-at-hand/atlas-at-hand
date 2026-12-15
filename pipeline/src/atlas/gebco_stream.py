"""Average GEBCO's 15 arc-second grids while downloading them, without storing the 7.5 GB files.

`python -m atlas.gebco_stream` reads each grid once from the provider, checks it
against the locked MD5 and SHA-256, and only then writes:

- the 2 arc-minute mean that `terrain.gebco_bases` caches, so terrain steps run
  without the raw file;
- the 30 arc-second mean in whole metres that `atlas.terrain_tiles` cuts into tiles.
"""

from __future__ import annotations

import hashlib
import time
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
from affine import Affine

from atlas.fetch import USER_AGENT, LockedFile, load_lock
from atlas.grids import mean_blocks
from atlas.paths import SOURCES_DIR, data_dir
from atlas.terrain import GEBCO_FACTOR, GEBCO_GRIDS, GEBCO_SOURCE_ID, write_float_cog

HEIGHT, WIDTH = 43200, 86400
# Both netCDF files hold `elevation` as one uncompressed little-endian int16
# block at the end of the file, south row first. The locked checksum pins this layout.
DATA_OFFSET = 1_058_396
HALF_MINUTE = 2
STRIP_ROWS = 480
CHUNK = 1 << 20
RETRIES = 8


def half_minute_path(root: Path, key: str) -> Path:
    return root / "derived" / GEBCO_SOURCE_ID / f"{key}.30arcsec.npy"


def http_chunks(file: LockedFile) -> Iterator[bytes]:
    """The file's bytes in order, resuming with a range request after a dropped connection."""
    done, failures = 0, 0
    while done < file.size:
        request = urllib.request.Request(file.url, headers={"User-Agent": USER_AGENT, "Range": f"bytes={done}-"})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                if response.status != 206:
                    raise RuntimeError(f"{file.name}: the server ignored the range request")
                while chunk := response.read(CHUNK):
                    done += len(chunk)
                    failures = 0
                    yield chunk
        except OSError:
            failures += 1
            if failures > RETRIES:
                raise
            time.sleep(2.0 * failures)


def stream_strips(chunks: Iterator[bytes], file: LockedFile, on_strip: Callable[[int, np.ndarray], None],
                  *, height: int = HEIGHT, width: int = WIDTH, offset: int = DATA_OFFSET,
                  strip_rows: int = STRIP_ROWS) -> None:
    """Call on_strip(north_row, strip) for each north-up strip, then verify the whole file.

    Strips arrive from south to north. Raises if the checksums differ, so the
    caller must not keep anything it made from the strips until this returns.
    """
    strip_bytes = strip_rows * width * 2
    if file.size != offset + height * width * 2:
        raise ValueError(f"{file.name} is not the expected size")
    md5, sha256 = hashlib.md5(), hashlib.sha256()
    buffer, skip, south = bytearray(), offset, 0
    for chunk in chunks:
        md5.update(chunk)
        sha256.update(chunk)
        if skip:
            dropped = min(skip, len(chunk))
            skip -= dropped
            chunk = chunk[dropped:]
        buffer += chunk
        while len(buffer) >= strip_bytes:
            strip = np.frombuffer(bytes(buffer[:strip_bytes]), dtype="<i2").reshape(strip_rows, width)
            del buffer[:strip_bytes]
            south += strip_rows
            on_strip(height - south, strip[::-1])
    if md5.hexdigest() != file.md5 or sha256.hexdigest() != file.sha256:
        raise RuntimeError(f"{file.name}: checksum mismatch")
    if south != height:
        raise RuntimeError(f"{file.name}: read {south} of {height} rows")


def build(key: str, file: LockedFile, root: Path) -> None:
    two = np.empty((HEIGHT // GEBCO_FACTOR, WIDTH // GEBCO_FACTOR), np.float32)
    fine_path = half_minute_path(root, key)
    fine_path.parent.mkdir(parents=True, exist_ok=True)
    partial = fine_path.with_suffix(".partial.npy")
    fine = np.lib.format.open_memmap(partial, "w+", np.int16, (HEIGHT // HALF_MINUTE, WIDTH // HALF_MINUTE))
    started = time.monotonic()

    def on_strip(row: int, strip: np.ndarray) -> None:
        two[row // GEBCO_FACTOR:(row + STRIP_ROWS) // GEBCO_FACTOR] = mean_blocks(strip, GEBCO_FACTOR)
        fine[row // HALF_MINUTE:(row + STRIP_ROWS) // HALF_MINUTE] = np.rint(mean_blocks(strip, HALF_MINUTE))
        if row // STRIP_ROWS % 10 == 0:
            print(f"{key}: {1 - row / HEIGHT:.0%} after {time.monotonic() - started:.0f} s", flush=True)

    stream_strips(http_chunks(file), file, on_strip)

    fine.flush()
    partial.rename(fine_path)
    tags = {"source_id": GEBCO_SOURCE_ID, "source_file": file.name, "source_sha256": file.sha256,
            "units": "m above mean sea level", "method": f"mean of {GEBCO_FACTOR}x{GEBCO_FACTOR} cells"}
    transform = Affine(GEBCO_FACTOR / 240, 0, -180, 0, -GEBCO_FACTOR / 240, 90)
    write_float_cog(root / "derived" / GEBCO_SOURCE_ID / f"{key}.2arcmin.tif", two, transform, tags, "float32")


def main() -> None:
    root = data_dir()
    lock = load_lock(SOURCES_DIR, GEBCO_SOURCE_ID)
    if lock is None:
        raise SystemExit(f"sources/{GEBCO_SOURCE_ID}.lock.json is missing")
    for key, name in GEBCO_GRIDS.items():
        if half_minute_path(root, key).exists():
            print(f"{key}: already built")
            continue
        build(key, lock.get(name), root)


if __name__ == "__main__":
    main()
