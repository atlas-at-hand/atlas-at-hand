# Contributing to Atlas at hand

Thank you for helping. The atlas covers 20,000 years, and much of it is estimated, so the main rule is simple: **bring a source.**

## Reporting an error

You need a free GitHub account, nothing more.

1. On the map, go to the place and date that are wrong.
2. Open **About the atlas** at the foot of the side panel and click **Suggest a correction**. A form opens with the place on the map filled in.
3. Say what is wrong, what it should be, and give a source a reader can open. Then click **Create**. You get an email when someone replies.

- **Coasts, ice, landscape, a city, a text or a figure:** open a [correction](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=correction.yml).
- **States, borders, peoples, wars or place names:** these come from World at War. Open a [correction there](https://github.com/atlas-at-hand/world-at-war/issues/new?template=correction.yml).
- **Something on the site is broken:** open a [bug report](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=bug.yml).
- **A data source the atlas should use:** [suggest it](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=source.yml). Its licence must let the atlas publish what it makes from it: public domain, CC0, CC BY, CC BY-SA, ODbL, OGL or CDLA Permissive 2.0.
- **A question or an idea:** start a [discussion](https://github.com/atlas-at-hand/atlas-at-hand/discussions).

## Changing the code or the content

`CLAUDE.md` describes the layout and the commands, and `.claude/skills/` hold the rules that are easy to get wrong, such as dates before year 1, uncertainty and how to review a source. They are written for AI agents and are just as useful to people. Each city's `content/<city>/README.md` says how that city is built.

1. Fork the repository and make a branch.
2. For the pipeline, install [uv](https://docs.astral.sh/uv/) and run `uv run pytest` in `pipeline/`. For the site, install Node 24 and pnpm, then run `pnpm install` and `pnpm dev` in `web/`. The map needs data: `CLAUDE.md` says which sources to fetch and derive.
3. Make your change and run the tests: `uv run pytest`, then `pnpm typecheck` and `pnpm test` in `web/`.
4. Open a pull request. Keep it to one change, and say what you based it on. If it changes what the map shows, add pictures from before and after.

Write in your own words. Don't copy text from books, websites or Wikipedia; summarise and cite them.

## What happens to a pull request

- CI runs the pipeline's tests, the site's tests in a browser, and World at War's checks. A pull request can be merged only once they pass.
- The maintainer reviews the sources first, then the code and the pictures. Expect questions about sources; that is the review, not a judgement of you.
- A pull request from a branch of this repository gets a preview address, in a comment, once CI passes. Pull requests from forks get none, since building them would hand them the deploy token.
- Once merged, a change to the site goes live within minutes. A change to the data goes live with the next release of the data.

## Conduct

Argue with evidence. The [code of conduct](CODE_OF_CONDUCT.md) says what is not accepted and how to report it.

## Licence

By submitting a contribution you agree that it is licensed under the project's terms: code under GPL-3.0 or later with the terms in [NOTICE.md](NOTICE.md), and written content under CC BY-SA 4.0.
