### Compared a reusable stage with a stock recipe and a cleared campaign map

Added an [offline comparison](../../research/evidence/new-map-comparison.py) for the game's
blank stage and a campaign control. [EXP-170](../../research/experiments/EXP-170-reusable-stage.md)
and [F-416](../../research/findings-register.md) record the live actors, remaining dependencies,
regeneration, first building and opening costs.

Verified temporary [Quick Builds](../../tools/editor/build.py), [import](../../tools/viewer/map_import.py),
fresh scene exports, repeatable package digests, floor membership and tile references. Used the
[mapmaker page session](../../tools/mapmaking/page_runner.py) on an isolated test server and
[its Clear map step](../../tools/mapmaking/page_steps.py) for the campaign control. Ran targeted
shell and stage checks and the repository suite. The study changes no installed agent commands,
help or editor behaviour. Plain EW, baked lighting, deployment and campaign play remain unverified.
