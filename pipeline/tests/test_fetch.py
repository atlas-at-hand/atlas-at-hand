import datetime as dt
import hashlib

import pytest

from atlas.fetch import ChecksumMismatch, Download, NotTheFile, fetch, load_lock, raw_path

TODAY = dt.date(2026, 11, 26)


@pytest.fixture
def remote(tmp_path):
    folder = tmp_path / "remote"
    folder.mkdir()
    (folder / "a.nc").write_bytes(b"alpha")
    (folder / "b.nc").write_bytes(b"beta")
    return folder


def download(remote, name, md5="auto"):
    content = (remote / name).read_bytes()
    checksum = hashlib.md5(content).hexdigest() if md5 == "auto" else md5
    return Download(name=name, url=(remote / name).as_uri(), md5=checksum)


def run(tmp_path, downloads):
    return fetch("test-source", downloads, data_dir=tmp_path / "data",
                 sources_dir=tmp_path, workers=2, today=TODAY)


def test_fetch_stores_by_sha256_and_writes_lock(tmp_path, remote):
    lock = run(tmp_path, [download(remote, "a.nc"), download(remote, "b.nc", md5=None)])
    a = lock.get("a.nc")
    assert a.sha256 == hashlib.sha256(b"alpha").hexdigest()
    assert a.md5_verified and not lock.get("b.nc").md5_verified
    stored = raw_path(tmp_path / "data", a.sha256)
    assert stored.read_bytes() == b"alpha"
    assert not stored.stat().st_mode & 0o222
    assert load_lock(tmp_path, "test-source") == lock


def test_rerun_skips_stored_files(tmp_path, remote):
    run(tmp_path, [download(remote, "a.nc")])
    (remote / "a.nc").write_bytes(b"changed upstream")
    lock = run(tmp_path, [download(remote, "a.nc", md5=None)])
    assert lock.get("a.nc").sha256 == hashlib.sha256(b"alpha").hexdigest()


def test_a_source_can_write_its_own_file(tmp_path):
    part = Download("part.parquet", "s3://bucket/world?bbox=1,2,3,4", None, lambda target: target.write_bytes(b"a part of the world"))
    lock = run(tmp_path, [part])
    assert lock.get("part.parquet").url == "s3://bucket/world?bbox=1,2,3,4"
    assert raw_path(tmp_path / "data", lock.get("part.parquet").sha256).read_bytes() == b"a part of the world"


def test_a_web_page_is_not_the_file(tmp_path, remote):
    lock = run(tmp_path, [download(remote, "a.nc", md5=None)])
    raw_path(tmp_path / "data", lock.get("a.nc").sha256).unlink()
    (remote / "a.nc").write_bytes(b"\n<!DOCTYPE html>\n<title>Temporary unavailability of services</title>")
    with pytest.raises(NotTheFile):
        run(tmp_path, [download(remote, "a.nc", md5=None)])
    assert load_lock(tmp_path, "test-source") == lock


def test_retries_transient_errors(tmp_path, remote, monkeypatch):
    import urllib.error

    import atlas.fetch as fetch_module

    real = fetch_module._download_once
    calls = []

    def flaky(download, data_dir, today):
        calls.append(download.name)
        if len(calls) < 3:
            raise urllib.error.URLError("connection refused")
        return real(download, data_dir, today)

    monkeypatch.setattr(fetch_module, "_download_once", flaky)
    monkeypatch.setattr(fetch_module, "BACKOFF_SECONDS", 0)
    lock = run(tmp_path, [download(remote, "a.nc")])
    assert calls == ["a.nc"] * 3 and lock.get("a.nc").size == 5


def test_a_rate_limit_sets_the_pause():
    import email.message
    import urllib.error

    from atlas.fetch import _pause

    def limited(**headers):
        message = email.message.Message()
        for name, value in headers.items():
            message[name.replace("_", "-")] = value
        return urllib.error.HTTPError("https://example.org", 429, "slow down", message, None)

    assert _pause(limited(Retry_After="7"), 0) == 7
    assert _pause(limited(Retry_After="99999"), 0) == 600
    assert _pause(limited(), 1) == 120
    assert _pause(ConnectionError(), 1) == 4


def test_md5_mismatch_raises_and_keeps_good_files(tmp_path, remote):
    with pytest.raises(ChecksumMismatch):
        run(tmp_path, [download(remote, "a.nc"), download(remote, "b.nc", md5="0" * 32)])
    lock = load_lock(tmp_path, "test-source")
    assert [f.name for f in lock.files] == ["a.nc"]
    assert not list((tmp_path / "data" / "raw" / "tmp").iterdir())


def test_a_part_of_a_file_is_asked_for_and_nothing_else_is_kept(tmp_path, monkeypatch):
    import io

    import atlas.fetch as fetch_module

    class Answer(io.BytesIO):
        status = 206

    asked = []

    def opened(request, timeout):
        asked.append(request.get_header("Range"))
        return Answer(b"lph")

    monkeypatch.setattr(fetch_module.urllib.request, "urlopen", opened)
    part = Download(name="part", url="https://example.org/a.nc#bytes=1-3", md5=None)
    lock = run(tmp_path, [part])
    assert asked == ["bytes=1-3"] and lock.get("part").sha256 == hashlib.sha256(b"lph").hexdigest()
    # A server that sends the whole file instead is refused.
    Answer.status = 200
    with pytest.raises(RuntimeError, match="parts"):
        fetch_module._download_once(part, tmp_path / "data", TODAY)
