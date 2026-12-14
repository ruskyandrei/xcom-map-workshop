### Map-making skill: its main page, and a test that holds it to the command

- [SKILL.md](../../tools/mapmaking/skill/SKILL.md): what a map is here, the three places (the workspace, the user's
  editor, the game) and which commands reach which, the order of work with each step's command, the generator's
  interface, what every map needs, working on a map the user already has, the report, and lessons. With
  [checklist.md](../../tools/mapmaking/skill/references/checklist.md) and
  [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) from the pages commit.
- [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py): every `mapmaker ...` line the skill, the
  workspace's starter texts and the examples show is a line the command's parser takes (alternatives and optional
  parts spelled out; a command only named needs to exist); every code sample marked `api` asks only for methods and
  keywords the generator's document, prefab, context and the shape tools really have; the pages are plain ASCII with
  LF, and the main page names every reference.
- The pages' examples were brought to the commands as built (arguments of `patch`, `prefab`, `publish`, `put`,
  `diff`, the prefab forms of the checks).
- [cover_checks.py](../../tools/mapmaking/cover_checks.py): `check cover --prefab <name>` audits a prefab's newest
  test build.
- [map_generator.py](../../tools/mapmaking/map_generator.py): `ctx.prefab(name, tiles)` starts a prefab of the
  generator's own; a generator can import the shape tools; an intent's `start` is one place.

Checked: the `mapmaking` suite (three longer classes on the game skipped) and `release`.

Known gap: `check cover --prefab` has no test of its own yet and was not run on a real prefab test.
