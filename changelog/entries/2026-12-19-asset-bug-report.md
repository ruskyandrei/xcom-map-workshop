### A bug report says which of the user's models a project uses, and offers their files

A bug report from a project that places the user's models now carries what is needed to look into it, and nothing that
names a file of the user's computer (asset library stage L2b, item 6).

- `project/assets.json` in the zip gives, for each model the project places:
  - its id, placements and the revisions the project names;
  - as the library holds it now: its revision, content digest, bytes, file count, triangles, slots and collision mode
    and cell;
  - as the last Build took it: its revision and digest, and whether that is still the library's.
- A record's origin and its kept source files carry names from the user's computer, so neither is in the summary. The
  build's `manifest.json` in the zip names its assets' files by place (`model.glb`, `source/1`).
- **Its models' original files** is a new row in the Save a bug report window, shown when the project places models
  the library holds. It names each file with its size and is off unless ticked. Each file is taken whole or left out
  and named among what was left out; the zip stays under `REPORT_MAX`.
- The code is [`asset_report.py`](../../tools/viewer/asset_report.py),
  [`bug_report.py`](../../tools/viewer/bug_report.py) (`asset_summary`, `originals`, the part `originals`) and
  [`log_rules.js`](../../tools/viewer/web/log_rules.js) `reportRows` (a part offered off). The answers are in
  [research/editor-contracts.md section 27e](../../research/editor-contracts.md).

**Checked:**

- [`test_bug_report_assets.py`](../../tools/viewer/tests/test_bug_report_assets.py) covers:
  - the summary, against the library and the build's table;
  - no name from the user's computer in any file of the zip;
  - the originals offered off;
  - a .glb of about 12 MB of noise left out whole and named, the zip under its limit, and the other model's file
    taken whole.
- `test_bug_report.py` still passes.
- [`log_rules_test.mjs`](../../tools/viewer/tests/log_rules_test.mjs) checks the window's row.

**How a user and an agent find it:**

- A user sees the new row in the ? menu's Save a bug report….
- An agent reads `GET /bug-report.json` and the zip's `project/assets.json`.

**Known gaps:**

- The user guide's list of what a report holds does not name the new row yet; it is not wrong without it.
