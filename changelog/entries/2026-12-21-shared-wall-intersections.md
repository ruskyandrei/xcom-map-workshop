### Use the same line intersection for wall ends and posts

[Wall ends](../../tools/editor/made_edits.py) and [supporting posts](../../tools/editor/wall_posts.py)
now call `wall_posts.meet`. The move check verified both previous calculations and the
callers after the name change. A [mitre test](../../tools/editor/tests/test_compiler_free.py)
checks lines just below and at the existing parallel tolerance. All 32 selected compiler
tests and the Node file covering the shared page cases passed.

Agents still use `mapmaker compile` to check a project's wall joins. Sharing the calculation
changes no project format, command or placement rule. No game run.
