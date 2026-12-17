### Measure opening an existing saved map

[The performance probe](../../tools/viewer/perf_probe.py) now takes `--project <saved file.json>`
with `--map <map id>` and an optional `--repeat`. It copies the original bytes to its temporary
store. [The browser sample](../../tools/viewer/tests/perf_project.js) records the project read,
readiness, first frame, pick, asset transfers, memory and scene counts. It hashes the editable
state and visible placements, checks the revision and source, and catches a repeat that differs.

Checked [the fixture tests](../../tools/viewer/tests/test_perf_probe.py), the repository suite
and two pairs of opens of a previously saved map with 752 overrides and 2,052 additions.
The existing page read the project once after assembling the base. State and placement digests
matched on repeat. The first run also prepared missing donor assets. Compare timings only with
matching cache conditions. This development probe changes no installed editor or agent behaviour.
