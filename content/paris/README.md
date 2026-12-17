# Paris

The city of Paris: `uv run atlas derive paris` (5 minutes), after fetching `openstreetmap-ile-de-france-2026`, `alpage-2026`, `apur-emprise-batie-2025` and `ign-rge-alti-paris`. `content/paris/` is like the others', with `early` quarters before 1200, `villages`, and streets `opened` through old houses. In `derivations/paris/`, `survey.py` reads the old maps, `fabric.py` puts houses on the plots of 1810 to 1836 from the year the mapped city reached them, and `modern.py` gives today's buildings their years and roofs.
