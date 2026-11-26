# Atlas at hand

A public atlas of Earth's physical geography from 20,000 BCE to today. The full product and engineering spec is `docs/spec.md`.

The project skills in `.claude/skills/` hold the rules from the spec that are easy to get wrong. Once code implements a rule, the code becomes the source of truth, and the skill should point to it instead of restating it.

## Installed skills to use

- `anthropic-skills:deep-research` when reviewing a data source's coverage, methods and licence before import.
- `run` to start the frontend and check a change in the real app.
- `claude-in-chrome` for visual checks that Playwright misses, such as polar tiles, ice symbols and the compare view.
- `dataviz` for coverage maps, uncertainty legends and evidence-class legends.
- `artifact-diagramming` for pipeline and release diagrams meant for contributors.
- `code-review` and `security-review` before merging. Security review matters most for the feature API and export endpoints.
- `init` to expand this file once the repo has code.
