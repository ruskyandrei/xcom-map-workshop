### Planned the editor performance fixes and code quality work

Prepared two private implementation plans from [EXP-164](../../research/experiments/EXP-164-editor-performance.md).
The performance plan starts with [measurement](../../tools/viewer/perf_probe.py), discarded copies,
light guides, shared texture reads and selection costs. The code quality plan covers the
[page name check](../../tools/viewer/tests/web_names.py), the short-window pack result,
page and server responsibilities, and [browser test coverage](../../tools/viewer/tests/browser_smoke.py).
Each stage identifies the affected code, checks and conditions for accepting the change.

Checked links, stage references and browser check names. The runner omits `find-defaults` from
its groups, blocking `--all`. It passed directly, and adding it to the documents group in memory
cleared the missing list. The plans cover that test fix. Ran the repository and release suites.
[KB-98 through KB-101](../../KNOWN-BUGS.md) remain open. Planning changes
no installed behaviour, commands or agent guidance. Hardware trials and implementation checks
belong to the individual stages.
