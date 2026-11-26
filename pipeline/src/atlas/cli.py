"""Command line entry point: `atlas migrate` and `atlas sources`."""

from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atlas")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply database migrations to ATLAS_DATABASE_URL")
    commands.add_parser("sources", help="validate sources/*.yaml and list import blockers")
    args = parser.parse_args(argv)

    if args.command == "migrate":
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

    from atlas.sources import import_blockers, load_sources

    records = load_sources()
    blocked = 0
    for record in records:
        blockers = import_blockers(record)
        blocked += bool(blockers)
        print(f"{record.id}: {'; '.join(blockers) if blockers else 'ready to import'}")
    if not records:
        print("no source records in sources/")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
