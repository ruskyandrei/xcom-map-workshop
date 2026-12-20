### Keep Codex and Claude folders local

[Git ignores](../../.gitignore) local agent directories at any depth, including attachments.
The [repository checks](../../tools/repo/tests/test_repo.py) also flag files added there by force.
[Contributor guidance](../../AGENTS.md) calls for portable paths and paraphrased decisions.
Reviewers still need to check for direct quotes.

The shared [game test](../../tools/skills/game-test/SKILL.md), [setup](../../tools/skills/game-test/SETUP.md),
[release](../../tools/skills/release/SKILL.md) and [guide](../../tools/skills/update-guide/SKILL.md)
instructions moved to `tools/skills`. Existing links and the [lab diagnostic](../../tools/lab/labpaths.py)
point there. These are developer instructions only, so the installed editor and its agent interface are unchanged.

Checked root and nested paths with `git check-ignore`, the tracked list with `git ls-files`, the `repo` suite
and the lab test for a missing lab copy.
