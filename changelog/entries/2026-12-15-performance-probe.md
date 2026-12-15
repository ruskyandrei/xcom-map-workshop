### Measure delivered frames, edits and retained objects

The [probe](../../tools/viewer/perf_probe.py) and [browser observer](../../tools/viewer/tests/perf_watch.js)
separate live frame gaps and callbacks from forced renders. Use `--report <scratch>/run.json`,
`--cpu 4`, `--repeat`, `--control` or a separate `--memory` run. On Bar at 1600 × 1000,
30 visible frames showed three Game world traversals, 535 selected for 500 IDs, and 453 DDS
requests to 366 paths. The transform and history checks restored the project key. The retention
run reproduced all three lighting failures from [EXP-164](../../research/experiments/EXP-164-editor-performance.md).
[Accounting tests](../../tools/viewer/tests/test_perf_probe.py) cover late tasks and incomplete
samples. Timings include browser scheduling and do not measure presentation by the display.
This diagnostic runs only from the source tree. Installed commands and authored data are unchanged.
