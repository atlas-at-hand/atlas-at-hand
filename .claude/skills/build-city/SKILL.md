---
name: build-city
description: How to build a historic city in 3D, from sources to merged pull request, alone or several cities in parallel. Use when adding a city, continuing the great capitals, or checking a city's pictures, speed or texts.
---

# Build a city

Mats chose historic capitals "in depth", each at the level of Rome and Constantinople. `content/` shows which cities exist: 31 by 2026-12-17, when Mats asked to stop adding them. Start a new city only when Mats asks for one. The other capitals stay as names on the map.

## Steps

1. **Read.** The `README.md` of a few cities in `content/`, the skills `source-import` and `uncertainty-display`, the city sections of `docs/plan-webgl-and-world-at-war.md`, `content/paris/`, `content/constantinople/`, `derivations/{city,constantinople,paris}/`. `git show 42d62f9e --stat` lists everything a city touches. A new computer also needs the data that `CLAUDE.md` says the map draws from: copy `data/` from another one, or fetch and derive it.
2. **Sources.** Look first for open local history: old plans as vectors, excavations, building ages. The licence must let us publish what we derive (public domain, CC0, CC BY, CC BY-SA, ODbL, OGL, CDLA Permissive 2.0). Anything unclear stays out and goes in the report. For today's city use OpenStreetMap, or Overture Maps where it has few houses (`importers/overture.py` says how to add a city). Where neither has the houses, look for Microsoft's own files (`importers/microsoft_buildings.py`), whose licence, CDLA Permissive 2.0, wants its text to go along with the data. For the ground use the best open national model, else `copernicus-dem-glo-30` with `city/terrain.py`. For years that nobody recorded use `ghs-built-s-r2023a` with `city/built.py`. It reads each place from its own GHSL tile, so a city across two tiles needs both listed and fetched. Done when each source has a reviewed record and a lock file.
3. **Content** in `content/<city>/`: 100 to 150 landmarks with shape, size, years, phases and article; shores, outlines, walls, streets, bridges, quarters and villages through time; 25 to 31 stages, each with a view; population. Choose the middle so that the 13 km around it hold everything the stages need. A fort of bastions is a `bastions` landmark, a `facade` or `outline` under a hipped or gabled roof takes `roof: {kind: hipped}` or more (`Pitched` in `web/src/city/model.ts`), an earthwork a wall of `surface: bank`, and water narrower than about 20 metres does not show, because the shore masks have pixels of 13 metres. Phones load copies at half size, whose pixels are 26 metres but which keep the water the full size shows (`write_half` in `pipeline/src/atlas/derivations/city/ground.py`). A phase `ruin` or `floor` of a shape that has no such look of its own is drawn as broken walls or foundations (`Remains` in `web/src/city/ruins.ts`); where something else was left, such as one arch or low stumps, give that phase a shape of its own. `ruins.test.ts` fails for a ruin that looks like the whole building. Where fields and woods should follow the real land rather than noise, as in a farmed countryside, give the city its own fields of each age (`pipeline/src/atlas/derivations/city/fields.py` says how).
4. **Derivation** in `derivations/<city>/`, small, with what other cities could use in `derivations/city/`. New landmark KINDS and house STYLES go at the end of their lists, in the same order in Python and TypeScript, because files store their numbers (`tests/test_house_styles.py` checks the styles). Tree kinds too (`TREES` in `city/buildings.py`, `TREE_KINDS` in `web/src/city/tiles.ts`). A northern city takes the mix `NORDIC` or `DANISH` and closed woods (`Woods`) from `city/trees.py`, whose docstrings say how.
5. **Register** it in the places `CLAUDE.md` names, with other names in `web/src/search/landmarks/<city>.ts`, and test what is new.
6. **Look**, fix, derive and look again, until every stage, 8 close-ups in different ages, straight down from 10 to 30 km in several years, a phone, dark mode, the flat map and the compare view all look right. Tests miss an absent quarter, a floating bridge, an empty view, a river cut by dams and lines from streams too narrow to read as water.
7. **Check the facts.** Every claim in the stages and the population against the article it cites, and the dates of at least the 40 best-known landmarks. For Paris one cited article did not exist and several figures were wrong. The pull request says what was not checked.
8. **Document:** `content/<city>/README.md` (how to derive it, its sources, and what each file of its derivation makes), the credits in `NOTICE.md`, quirks of new sources in `source-import`, a section in the plan with what is known, what is estimated, speed and size.
9. **Finish.** Merge `origin/main`, then `uv run pytest`, `npx tsc --noEmit` and `npx vitest run`. Commit, push, open and merge a pull request as far as the user has approved. CI must pass, and someone must have looked at the pictures, before a merge.

## Limits

- 20 MB for a city's folder, 30 at most: simplify suburbs, leave out sheds, thin the points of roads. Deriving takes 5 minutes or less.
- The other cities come out as before. After changing shared Python, derive them into a release of their own and compare checksums with `data/web/dev/`. After changing shared web code, run `node web/scripts/compare-builds.mjs` with views of them, and look at any that differ.
- Streets and roads have no patches missing, at any stage. Where no source gives a street's course or date, estimate it and name it as an estimate.
- A street or road shows for as long as it was used: until it was grown over, given up, or replaced by a larger one.
- Texts are short, plain and even-handed, in the present tense. Estimates are named as such in METHOD, UNCERTAINTY and the notes. Names of authors for the credits are copied from the source itself.
- Shapely's `minimum_rotated_rectangle` is unreliable here: use `lots.box_around`.

## Tools

In `tools/`; each file begins with how to call it. The picture scripts need the web app running on `PORT` with `ATLAS_DATA_DIR` set to the data folder, and open the release in `RELEASE` (`dev` if not set).

| Tool | For |
|---|---|
| `derive_city.py` | deriving one city while working on it |
| `stages.mjs`, `shot.mjs`, `phone.mjs` | pictures of all stages, of chosen views, and on a phone |
| `sheet.py` | joining pictures, to look at them together |
| `speed.mjs` | frames a second, for the plan |
| `facts.py` | checking titles and claims against Wikipedia |
| `worktree.sh`, `heavy.py` | several cities at once |
| `ci-merge.sh` | waiting for CI on a pushed commit and merging when it passes |

## Several cities at once

Only when the user asks for it. One agent builds one city, in its own worktree from `worktree.sh` with its own port. Give each this skill, its city, port, worktree and ideas, and what the user has approved. One agent looks at the pictures and merges. End each agent's brief with these two steps, so that it leaves nothing running and its report arrives once:

1. Stop your web server and every background job you started.
2. Report once, with SendMessage to the agent that started you.

- With 8 GB of memory three at a time is the most, and every derivation, full test run and picture script goes through `heavy.py`, in the background, because waiting counts towards a command's time limit. With hundreds of GB, run them side by side and keep `heavy.py` for `atlas derive <city>`, which rewrites the shared catalogue.
- Shared sources such as `copernicus-dem-glo-30` and the GHSL tiles list each city's tiles. Add and fetch the tiles of all cities once, before the agents start.
- Leave Playwright to CI: its server has one port that all would share.
- Cities collide in the documents and in files they share, such as the channels of a tile (`derivations/city/ground.py` says what each holds). Merge them one by one, keep both sides, and run all tests after each merge.
- Stop each web server by the pid that `lsof -iTCP:<port>` shows, and remove the worktree once the city is merged.
