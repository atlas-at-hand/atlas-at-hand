---
name: build-city
description: How to build a historic city in 3D, from sources to merged pull request, alone or several cities in parallel. Use when adding a city, continuing the great capitals, or checking a city's pictures, speed or texts.
---

# Build a city

Mats chose about ten historic capitals "in depth", each at the level of Rome and Constantinople. Paris, London, Athens and Cairo are done. The other capitals stay as names on the map. `content/` shows which cities exist; branches and open pull requests show which are under way. Still to come, with ideas to check, not facts to trust:

- **Beijing:** Ji and Zhongdu, Khanbaliq, the Ming walls and Forbidden City, hutongs of courtyard houses, the walls torn down, the ring roads.
- **Baghdad:** the round city of al-Mansur (its place is debated), Rusafa, 1258, the Ottoman town, the moving Tigris. Ctesiphon only if it fits.
- **Moscow:** the wooden, white and brick Kremlins, the rings of walls, the fire of 1812, the avenues and towers of the 1930s.
- **Delhi:** its many cities one after another: Lal Kot, Siri, Tughlaqabad, Firozabad, Purana Qila, Shahjahanabad, New Delhi.
- **Mexico City:** Tenochtitlan on its island in the lake, with causeways and chinampas, the city of 1521 on top, the draining of the lake.
- **Tokyo:** Edo castle and its moats, the districts of warriors and townspeople, the fires of 1657, 1923 and 1945, land won from the bay.

## Steps

1. **Read.** The city paragraphs of `CLAUDE.md`, the skills `source-import` and `uncertainty-display`, the city sections of `docs/plan-webgl-and-world-at-war.md`, `content/paris/`, `content/constantinople/`, `derivations/{city,constantinople,paris}/`. `git show 42d62f9e --stat` lists everything a city touches. A new computer also needs the data that `CLAUDE.md` says the map draws from: copy `data/` from another one, or fetch and derive it.
2. **Sources.** Look first for open local history: old plans as vectors, excavations, building ages. The licence must let us publish what we derive (public domain, CC0, CC BY, CC BY-SA, ODbL, OGL). Anything unclear stays out and goes in the report. For today's city use OpenStreetMap, or Overture Maps where it has few houses (`importers/overture.py` says how to add a city). For the ground use the best open national model, else `copernicus-dem-glo-30` with `city/terrain.py`. For years that nobody recorded use `ghs-built-s-r2023a` with `city/built.py`. Done when each source has a reviewed record and a lock file.
3. **Content** in `content/<city>/`: 100 to 150 landmarks with shape, size, years, phases and article; shores, outlines, walls, streets, bridges, quarters and villages through time; 25 to 31 stages, each with a view; population. Choose the middle so that the 13 km around it hold everything the stages need.
4. **Derivation** in `derivations/<city>/`, small, with what other cities could use in `derivations/city/`. New landmark KINDS and house STYLES go at the end of their lists, in the same order in Python and TypeScript, because files store their numbers.
5. **Register** it in the places `CLAUDE.md` names, with other names in `search.ts`, and test what is new.
6. **Look**, fix, derive and look again, until every stage, 8 close-ups in different ages, straight down from 10 to 30 km in several years, a phone, dark mode, the flat map and the compare view all look right. Tests miss an absent quarter, a floating bridge, an empty view, a river cut by dams and lines from streams too narrow to read as water.
7. **Check the facts.** Every claim in the stages and the population against the article it cites, and the dates of at least the 40 best-known landmarks. For Paris one cited article did not exist and several figures were wrong. The pull request says what was not checked.
8. **Document:** a paragraph in `CLAUDE.md`, the credits in `NOTICE.md`, quirks of new sources in `source-import`, a section in the plan with what is known, what is estimated, speed and size. Take it off the list above.
9. **Finish.** Merge `origin/main`, then `uv run pytest`, `npx tsc --noEmit` and `npx vitest run`. Commit, push, open and merge a pull request as far as the user has approved. CI must pass, and someone must have looked at the pictures, before a merge.

## Limits

- 20 MB for a city's folder, 30 at most: simplify suburbs, leave out sheds, thin the points of roads. Deriving takes 5 minutes or less.
- The other cities come out as before. After changing shared Python, derive them into a release of their own and compare checksums with `data/web/dev/`. After changing shared web code, look at them.
- Texts are short, plain and even-handed, in the present tense. Estimates are named as such in METHOD, UNCERTAINTY and the notes. Names of authors for the credits are copied from the source itself.
- Shapely's `minimum_rotated_rectangle` is unreliable here: use `lots.box_around`.

## Tools

In `tools/`; each file begins with how to call it. The picture scripts need the web app running on `PORT` with `ATLAS_DATA_DIR` set to the data folder.

| Tool | For |
|---|---|
| `derive_city.py` | deriving one city while working on it |
| `stages.mjs`, `shot.mjs`, `phone.mjs` | pictures of all stages, of chosen views, and on a phone |
| `sheet.py` | joining pictures, to look at them together |
| `speed.mjs` | frames a second, for the plan |
| `facts.py` | checking titles and claims against Wikipedia |
| `worktree.sh`, `heavy.py` | several cities at once |

## Several cities at once

Only when the user asks for it. One agent builds one city, in its own worktree from `worktree.sh` with its own port. Give each this skill, its city, port, worktree and ideas, and what the user has approved. One agent looks at the pictures and merges.

- With 8 GB of memory three at a time is the most, and every derivation, full test run and picture script goes through `heavy.py`, in the background, because waiting counts towards a command's time limit. With hundreds of GB, run them side by side and keep `heavy.py` for `atlas derive <city>`, which rewrites the shared catalogue.
- Shared sources such as `copernicus-dem-glo-30` and the GHSL tiles list each city's tiles. Add and fetch the tiles of all cities once, before the agents start.
- Leave Playwright to CI: its server has one port that all would share.
- Cities collide in the lists of step 5 and in the documents. Merge them one by one, and keep both sides.
- Stop each web server by the pid that `lsof -iTCP:<port>` shows, and remove the worktree once the city is merged.
