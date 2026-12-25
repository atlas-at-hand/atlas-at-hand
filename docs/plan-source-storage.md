# Plan: the source files online

The finished map is online on Cloudflare R2, and code and texts are on GitHub. The source files that the map is made from are only on the owner's computers: 153 sources, 3,005 files, 76.6 GB (2026-12-20). Most can be fetched again from their publishers. 33 may not: Overture deletes its releases after about two months (32 sources, 1.2 GB), and Itiner-e writes its file anew each night (1 source, 0.06 GB).

Since then, on 2026-12-25: 50 more cities have brought more of Overture's files. The server of the satellite tiles (`ghs-built-s-r2023a`) is closed for now, and 220 of its 430 files are only on the other computer. The folder `atlas-cities/traced-sources` on the Mac holds what Corinth and Miami were traced from, 222 MB without a lock file, and goes up too.

The owner chose on 2026-12-20 to store them on GitHub, and starts the upload.

## Where they go

A public repository, `atlas-at-hand/data`, with nothing in it but a README and releases. A release there may hold 1,000 files of less than 2 GiB each, with no limit on total size or downloads (GitHub's documentation, read 2026-12-20).

- **One GitHub release per source,** with the source's id as its tag, such as `itiner-e-2026`. A source's files never change under one id, so neither does its release.
- **Each holds one tar of the source's files,** named by their SHA-256 as in `data/raw/sha256/`, not compressed, and cut into parts of at most 1.9 GB: `itiner-e-2026.tar.000`, `.001` and so on. That covers the four files over 2 GiB (three of GEBCO, one of Colouring London), and keeps 3,005 files to about 200 uploads.
- **`itiner-e-2026.json`** beside it names the parts with their sizes and checksums. It goes up last, so a release without it is unfinished.
- **The release's text** is the source record's citation, licence and address, since the licences ask for credit.
- Only sources whose record says `redistribution: permitted` go up. Today that is all of them.

## What to build

1. **`uv run atlas mirror [source-id ...]`**, in `pipeline/src/atlas/mirror.py`. Without ids it takes every source whose files are all on this computer, the irreplaceable ones first.
   - It skips a source whose release is finished, and carries on with one that is not, so it can be stopped and started again, and run on both computers.
   - It checks each file against the lock before it sends it, and writes one part at a time to disk, so it needs 2 GB of room and not 19.
   - It sends with `gh release`, which is signed in already. No new token.
   - `--list` sends nothing. It prints what is online, what this computer can add, and what is missing from both.
2. **`atlas fetch` falls back to it.** When a source has a lock and the publisher's file is gone or no longer matches, fetch takes the source from `atlas-at-hand/data` and checks every file against the lock. `--mirror` goes there at once. It needs no account, so contributors can use it.
3. **Tests** with a made-up source: cut and joined again, a part that is broken, a run that was stopped, and a fetch whose publisher changed the file.
4. **The skill `source-import`** gets a last step: `atlas mirror <source-id>` after a new source's pull request is merged.

## What to do, in order

1. On the other computer: `git pull`, then ask Claude Code: "Build `docs/plan-source-storage.md` and open a pull request."
2. Create the public repository `atlas-at-hand/data` on GitHub, with a README.
3. On the other computer: `uv run atlas mirror --list`, then `uv run atlas mirror`. It sends up to 76.6 GB, so leave it running.
4. **On the Mac where the Roman roads were made, too:** `uv run atlas mirror`. `itiner-e-2026`, `grip4-2018` and `viabundus-2.1` were fetched there on 2026-12-20, and the file of `itiner-e-2026` may exist nowhere else.
5. `uv run atlas mirror --list` again. Done when nothing is missing.
6. Test it: fetch `itiner-e-2026` and one source of several parts into an empty `ATLAS_DATA_DIR` with `--mirror`.

Until step 4 is done, do not delete `data/raw/` on either computer.

## After that

**Releases that build on the live one.** Sending only what changed works already: `shared.json` lets a release read files from an older one. What is left is that a release still has to be made on a computer that holds the last one. Then a GitHub workflow can fetch a source from `atlas-at-hand/data`, derive it and publish it, and no computer at home is needed. The repository has a Cloudflare token for the site already; check first whether it may write to the bucket.
