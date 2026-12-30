# London

The city of London: `uv run atlas derive london` (6 minutes), after fetching `openstreetmap-greater-london-2026`, `colouring-london-2026`, `voa-build-period-2026` and `os-terrain-50-2026`. `content/london/` is like the others', with `burned` and `bombed` outlines, `dug` docks, and the `river` before its embankments. In `derivations/london/`, `waters.py` makes the Thames and the docks of each time, `modern.py` gives today's houses their years, `streets.py` makes the streets before today's (those that still run where they did, the lost ones drawn by hand in `gone`, and streets by rule in the blocks that slum clearance, bombs and estates left without any), `fabric.py` lays out the rows of houses along them and ends them in the fire of 1666 and the Blitz, and `trees.py` plants the parks and squares. The Thames is tidal and its model has no river walls, so `tide` in the index lets the shader lower old banks. `web/src/city/london.ts` holds the shapes that London brought, such as `steeple`, `shed` and `skyscraper`.

## The palaces of Westminster and Whitehall, and the Tower

Every building of these three is a landmark of its own, so `squares` in `geography.yaml` keep the houses by rule off their ground. A square with `paved: false` leaves the grass as it was and keeps streets off too.

- Westminster stands on the plan that Britton and Brayley published in 1836 and on William Capon's of the 1790s, which Samuel Gardiner printed in 1897. Both are tied to Westminster Hall. In 1605 and 1649 the Lords met in the Old House of Lords, over the vault. The Lesser Hall (White Hall) became their chamber only in 1801.
- Whitehall stands on George Vertue's engraving of the survey of 1670 (Survey of London, volume 13), tied to the Banqueting House. The bank of the river on it agrees with the bank drawn here.
- The Tower's walls and towers have today's places from OpenStreetMap, and phases for 1097, 1190, 1238 and 1285.

Heights, the years of single wings, the place of Cotton House, the line of King Street, and which house Percy rented in 1605 are estimates.

## Changes without the sources

London's sources are not on every computer. `uv run python -m atlas.derivations.london.amend <release> --from <older release> [--new <name>...]` puts today's landmarks, squares, walls, waters, streets drawn by hand and texts into a London that was derived before (6 minutes). Its docstring says what waits for a full derivation. The change of 2026-12-30 needs `--new Hoxton "The Privy Garden" "The bowling green by the river" "Cotton Garden"`, once, on a London without them.
