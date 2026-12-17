import io
import zipfile
import zlib

import numpy as np
import pytest

from atlas.fetch import load_lock, raw_path
from atlas.importers import paleomist
from atlas.paths import SOURCES_DIR, data_dir


def remote_zip(entries: dict[str, bytes]) -> tuple[bytes, dict[str, paleomist.Entry]]:
    """A deflated zip and its entries, as the central directory gives them."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in entries.items():
            archive.writestr(name, body)
    with zipfile.ZipFile(buffer) as archive:
        found = {i.filename: paleomist.Entry(i.filename, i.header_offset, i.compress_size, i.file_size, i.CRC)
                 for i in archive.infolist()}
    return buffer.getvalue(), found


def ranged(data: bytes, asked: list):
    def read(start: int, end: int) -> bytes:
        asked.append((start, end))
        return data[start:end + 1]
    return read


def test_extract_takes_one_entry_from_its_bytes(tmp_path):
    body = bytes(range(256)) * 4000
    data, entries = remote_zip({"a/readme.txt": b"first", "a/grid.nc": body, "a/last.txt": b"last"})
    asked = []
    target = tmp_path / "grid.nc"
    paleomist.extract(entries["a/grid.nc"], target, ranged(data, asked), piece=1000)
    assert target.read_bytes() == body
    entry = entries["a/grid.nc"]
    # Only the entry's own bytes were asked for.
    assert min(a for a, _ in asked) == entry.offset
    assert max(b for _, b in asked) < entries["a/last.txt"].offset


def test_extract_checks_the_crc_and_the_name(tmp_path):
    data, entries = remote_zip({"a/grid.nc": b"x" * 5000, "b.txt": b"b"})
    entry = entries["a/grid.nc"]
    with pytest.raises(ValueError, match="CRC-32"):
        paleomist.extract(paleomist.Entry(entry.name, entry.offset, entry.compressed, entry.size, entry.crc32 ^ 1),
                          tmp_path / "x", ranged(data, []))
    with pytest.raises(ValueError, match="expected"):
        paleomist.extract(paleomist.Entry("other.nc", entry.offset, entry.compressed, entry.size, entry.crc32),
                          tmp_path / "x", ranged(data, []))


def test_pinned_entries_are_the_published_zip():
    assert paleomist.GRID.size == 554_267_505 and paleomist.GRID.crc32 == 0x94A7900B
    assert paleomist.AGES_KA[0] == 0 and paleomist.AGES_KA[-1] == 27.5 and len(paleomist.AGES_KA) == 12
    assert zlib.MAX_WBITS == 15


def test_the_fetched_file_has_every_slice_and_consistent_heights():
    lock = load_lock(SOURCES_DIR, paleomist.SOURCE_ID)
    path = raw_path(data_dir(), lock.get(paleomist.GRID_FILE).sha256)
    if not path.exists():
        pytest.skip(f"{paleomist.SOURCE_ID} is not fetched")
    ages = paleomist.ages(path)
    assert ages == sorted(ages, reverse=True) and ages[0] == 80 and ages[-1] == 0
    assert set(paleomist.AGES_KA) <= set(ages)
    for age in (0.0, 20.0):
        data = paleomist.read_slice(path, age)
        assert data.paleo_topography.shape == (721, 1440)
        assert data.lon[0] == -180 and data.lon[-1] == 179.75 and data.lat[0] == 90 and data.lat[-1] == -90
        # paleo_topography is the ground plus grounded ice, and the ground is today's minus the change in sea level.
        assert np.allclose(data.paleo_topography, data.base_topography + data.ice_thickness, atol=0.01)
    present = paleomist.read_slice(path, 0.0)
    assert np.all(present.sea_level == 0)
    lgm = paleomist.read_slice(path, 20.0)
    assert np.allclose(lgm.base_topography, present.base_topography - lgm.sea_level, atol=0.01)
    assert -125 < np.median(lgm.sea_level) < -105
