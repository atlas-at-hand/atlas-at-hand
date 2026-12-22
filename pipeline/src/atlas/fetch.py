"""Download source files, verify them, and store them by SHA-256.

Originals are immutable and live at <data>/raw/sha256/<aa>/<hash>.
sources/<id>.lock.json records what was downloaded and when, so a rerun skips
files it already has.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import os
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

CHUNK = 1 << 20
USER_AGENT = "atlas-pipeline"
RETRIES = 5
BACKOFF_SECONDS = 2.0
RATE_LIMIT_SECONDS = 60.0
MAX_PAUSE_SECONDS = 600.0


@dataclass(frozen=True)
class Download:
    name: str
    # "#bytes=0-99" at its end asks for a part of a file alone.
    url: str
    # The provider's checksum. None when the provider publishes none.
    md5: str | None
    # Writes the file itself, for a source that is asked for a part of a larger dataset. `url` then says what was asked.
    write: Callable[[Path], None] | None = None


class LockedFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    url: str
    md5: str | None
    md5_verified: bool
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size: int
    retrieved_on: dt.date


class SourceLock(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str
    files: tuple[LockedFile, ...]

    def get(self, name: str) -> LockedFile:
        for file in self.files:
            if file.name == name:
                return file
        raise KeyError(f"{self.source_id} has no fetched file {name!r}")


class ChecksumMismatch(RuntimeError):
    pass


class NotTheFile(RuntimeError):
    """The server sent something else than the file."""


def raw_path(data_dir: Path, sha256: str) -> Path:
    return data_dir / "raw" / "sha256" / sha256[:2] / sha256


def lock_path(sources_dir: Path, source_id: str) -> Path:
    return sources_dir / f"{source_id}.lock.json"


def load_lock(sources_dir: Path, source_id: str) -> SourceLock | None:
    path = lock_path(sources_dir, source_id)
    return SourceLock.model_validate_json(path.read_text()) if path.exists() else None


def fetch(
    source_id: str,
    downloads: list[Download],
    *,
    data_dir: Path,
    sources_dir: Path,
    workers: int = 4,
    today: dt.date | None = None,
) -> SourceLock:
    """Download every file not already stored, then rewrite the lock file.

    Files that downloaded before a failure stay recorded, so a rerun resumes.
    """
    today = today or dt.date.today()
    existing = load_lock(sources_dir, source_id)
    have = {f.name: f for f in existing.files} if existing else {}
    todo = [
        d for d in downloads
        if not (d.name in have and have[d.name].url == d.url
                and raw_path(data_dir, have[d.name].sha256).exists())
    ]

    results: dict[str, LockedFile] = dict(have)
    errors: list[BaseException] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_download, d, data_dir, today): d for d in todo}
        for future, download in futures.items():
            try:
                results[download.name] = future.result()
                print(f"fetched {download.name}")
            except Exception as error:  # noqa: BLE001 - reported after the lock is saved
                errors.append(error)

    lock = SourceLock(source_id=source_id, files=tuple(sorted(results.values(), key=lambda f: f.name)))
    lock_path(sources_dir, source_id).write_text(lock.model_dump_json(indent=2) + "\n")
    if errors:
        raise errors[0]
    return lock


def _download(download: Download, data_dir: Path, today: dt.date) -> LockedFile:
    """Download with retries. Refused connections and server errors back off and retry."""
    for attempt in range(RETRIES):
        try:
            return _download_once(download, data_dir, today)
        except (urllib.error.URLError, ConnectionError, TimeoutError) as error:
            permanent = isinstance(error, urllib.error.HTTPError) and error.code < 500 and error.code != 429
            if permanent or attempt == RETRIES - 1:
                raise
            time.sleep(_pause(error, attempt))
    raise AssertionError("unreachable")


def _pause(error: Exception, attempt: int) -> float:
    """Seconds before the next try. A server that limits the rate says how long, or gets a minute per try."""
    if isinstance(error, urllib.error.HTTPError) and error.code == 429:
        stated = error.headers.get("Retry-After", "")
        return min(float(stated), MAX_PAUSE_SECONDS) if stated.isdigit() else RATE_LIMIT_SECONDS * (attempt + 1)
    return BACKOFF_SECONDS * 2**attempt


def _chunks(download: Download, target: Path) -> Iterator[bytes]:
    """The bytes of the file, from the provider or from what `download.write` has put at `target`.

    A URL that ends in `#bytes=a-b` asks for that part of a large file only.
    """
    if download.write is not None:
        download.write(target)
        source = target.open("rb")
    else:
        request = urllib.request.Request(download.url, headers={"User-Agent": USER_AGENT})
        part = request.fragment if (request.fragment or "").startswith("bytes=") else None
        if part:
            request.add_header("Range", part)
        source = urllib.request.urlopen(request, timeout=120)
        if part and source.status != 206:
            source.close()
            raise RuntimeError(f"{download.name}: the server does not give parts of a file")
    with source:
        while chunk := source.read(CHUNK):
            yield chunk


def _refuse_page(download: Download, start: bytes) -> None:
    """Some servers answer with a web page and no error when they are closed or have moved. That page is not the file."""
    page = start.lstrip().lower().startswith((b"<!doctype html", b"<html"))
    if page and not download.name.endswith((".html", ".htm")):
        raise NotTheFile(f"{download.name}: the server sent a web page instead of the file")


def _download_once(download: Download, data_dir: Path, today: dt.date) -> LockedFile:
    tmp_dir = data_dir / "raw" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    md5, sha256, size = hashlib.md5(), hashlib.sha256(), 0
    with tempfile.NamedTemporaryFile(dir=tmp_dir, delete=False) as tmp:
        try:
            for chunk in _chunks(download, Path(tmp.name)):
                if size == 0:
                    _refuse_page(download, chunk)
                if download.write is None:
                    tmp.write(chunk)
                md5.update(chunk)
                sha256.update(chunk)
                size += len(chunk)
            if download.md5 is not None and md5.hexdigest() != download.md5:
                raise ChecksumMismatch(
                    f"{download.name}: md5 {md5.hexdigest()} does not match the provider's {download.md5}"
                )
        except BaseException:
            os.unlink(tmp.name)
            raise
    target = raw_path(data_dir, sha256.hexdigest())
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp.name, target)
    target.chmod(0o444)
    return LockedFile(
        name=download.name,
        url=download.url,
        md5=md5.hexdigest(),
        md5_verified=download.md5 is not None,
        sha256=sha256.hexdigest(),
        size=size,
        retrieved_on=today,
    )
