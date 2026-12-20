"""Command line entry point. Run `atlas --help` for the commands."""

from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atlas")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply database migrations to ATLAS_DATABASE_URL")
    commands.add_parser("sources", help="validate sources/*.yaml and list publication blockers")
    fetch = commands.add_parser("fetch", help="download and verify a source's files")
    fetch.add_argument("source_id")
    derive = commands.add_parser("derive", help="build atlas products from a source")
    derive.add_argument("source_id")
    derive.add_argument("--release", default="dev")
    derive.add_argument("--step", action="append", help="run only this step (repeatable); default all")
    release = commands.add_parser("release", help="check a derived release and write its manifest")
    release.add_argument("release")
    release.add_argument("--previous", help="the release it follows, for the manifest")
    publish = commands.add_parser("publish", help="upload a checked release to R2 (needs the token's variables)")
    publish.add_argument("release")
    publish.add_argument("--bucket", default="atlas-at-hand")
    thin = commands.add_parser("thin", help="take out of a published release the files that an earlier one holds")
    thin.add_argument("release")
    thin.add_argument("--delete", action="store_true", help="delete them, a day or more after the first run")
    thin.add_argument("--bucket", default="atlas-at-hand")
    args = parser.parse_args(argv)

    if args.command == "migrate":
        return _migrate()
    if args.command == "sources":
        return _sources()
    if args.command == "fetch":
        return _fetch(args.source_id)
    if args.command == "release":
        return _release(args.release, args.previous)
    if args.command == "publish":
        return _publish(args.release, args.bucket)
    if args.command == "thin":
        return _thin(args.release, args.bucket, args.delete)
    return _derive(args.source_id, args.release, args.step)


def _release(release: str, previous: str | None) -> int:
    from atlas.paths import data_dir
    from atlas.release import check, write_manifest

    release_dir = data_dir() / "web" / release
    problems = check(release_dir)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"{len(problems)} problems: {release} may not be published", file=sys.stderr)
        return 1
    manifest = write_manifest(release_dir, previous)
    size = sum(f["size"] for f in manifest["files"].values())
    print(f"{release}: {len(manifest['files'])} files, {size / 1e9:.2f} GB, from {len(manifest['sources'])} sources, "
          f"code {manifest['commit'][:8]}")
    return 0


def _publish(release: str, bucket: str) -> int:
    from atlas.paths import data_dir
    from atlas.release import check, publish

    release_dir = data_dir() / "web" / release
    if problems := check(release_dir):
        print("\n".join(problems), file=sys.stderr)
        return 1
    if not (release_dir / "manifest.json").is_file():
        print(f"run `atlas release {release}` first", file=sys.stderr)
        return 2
    sent = publish(release_dir, bucket)
    print(f"{release}: {sent / 1e9:.2f} GB sent to {bucket}/releases/{release}/")
    return 0


def _thin(release: str, bucket: str, delete: bool) -> int:
    import json

    from atlas.paths import REPO
    from atlas.release import thin

    live = json.loads((REPO / "web" / "published.json").read_text())["release"]
    count, size, done = thin(release, live, bucket, delete)
    print(f"{release}: {count} files, {size / 1e9:.2f} GB, that an earlier release holds. " + {
        "indexed": "It now says where they lie. Run it again with --delete after a day.",
        "found": "Nothing was deleted; --delete does that.",
        "deleted": "They are deleted.",
    }[done])
    return 0


def _migrate() -> int:
    import psycopg

    from atlas.db import migrate

    url = os.environ.get("ATLAS_DATABASE_URL")
    if not url:
        print("set ATLAS_DATABASE_URL", file=sys.stderr)
        return 2
    with psycopg.connect(url) as conn:
        ran = migrate(conn)
    print("\n".join(ran) if ran else "database is up to date")
    return 0


def _sources() -> int:
    from atlas.sources import load_sources, publication_blockers

    # An invalid record raises and exits non-zero. Blockers are decisions
    # waiting on the owner, so they are reported without failing.
    records = load_sources()
    for record in records:
        blockers = publication_blockers(record)
        status = "publication blocked: " + "; ".join(blockers) if blockers else "publishable"
        print(f"{record.id}: {status}")
    if not records:
        print("no source records in sources/")
    return 0


def _fetch(source_id: str) -> int:
    from atlas.fetch import fetch
    from atlas.importers import DOWNLOADS, WORKERS
    from atlas.paths import SOURCES_DIR, data_dir
    from atlas.sources import get_source

    get_source(source_id)  # The source must have a valid review record.
    if source_id not in DOWNLOADS:
        print(f"no importer defines downloads for {source_id}", file=sys.stderr)
        return 2
    lock = fetch(source_id, DOWNLOADS[source_id], data_dir=data_dir(), sources_dir=SOURCES_DIR,
                 workers=WORKERS.get(source_id, 4))
    print(f"{len(lock.files)} files recorded in sources/{source_id}.lock.json")
    return 0


def _derive(source_id: str, release: str, steps: list[str] | None) -> int:
    from atlas.derive import DERIVATIONS
    from atlas.fetch import load_lock
    from atlas.importers import IN_REPOSITORY
    from atlas.paths import SOURCES_DIR, data_dir
    from atlas.sources import get_source

    if source_id not in DERIVATIONS:
        print(f"no derivation defined for {source_id}", file=sys.stderr)
        return 2
    available = DERIVATIONS[source_id]
    unknown = sorted(set(steps or ()) - set(available))
    if unknown:
        print(f"unknown step {', '.join(unknown)}; {source_id} has {', '.join(available)}", file=sys.stderr)
        return 2
    record = get_source(source_id)
    files = IN_REPOSITORY[source_id]() if source_id in IN_REPOSITORY else load_lock(SOURCES_DIR, source_id)
    if files is None:
        print(f"run `atlas fetch {source_id}` first", file=sys.stderr)
        return 2
    for name, step in available.items():
        if steps and name not in steps:
            continue
        products = step(record, files, data_dir(), release)
        print(f"{name}: wrote {', '.join(p.id for p in products)} to the {release} catalogue")
    return 0


if __name__ == "__main__":
    sys.exit(main())
