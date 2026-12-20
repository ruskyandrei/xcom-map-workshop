### Pass quoted arguments intact in Git Bash

The [workspace manager](../../tools/mapmaking/workspace.py) now creates and updates `mapmaker.sh` alongside
`mapmaker.cmd`. This removes KB-126 from [Known bugs](../../KNOWN-BUGS.md). The failure occurs before the
batch file runs, so Git Bash has its own launcher. It passes the workspace path as a Windows path to the
editor's Python, preserves the caller's directory and forwards every argument and the exit status.

Agents can find `bash ./mapmaker.sh --help` in the workspace [README](../../tools/mapmaking/templates/README.md),
[agent instructions](../../tools/mapmaking/templates/AGENTS.md) and [skill](../../tools/mapmaking/skill/SKILL.md).
On an existing workspace, use `mapmaker skill update --apply` through PowerShell to install it.

Reproduced [F-655](../../research/findings-register.md) with Git Bash. The
[launcher test](../../tools/mapmaking/tests/test_workspace.py) uses a different working directory, paths with
spaces and apostrophes, a two-word name, a literal shell expression, an empty argument and a nonzero exit.
