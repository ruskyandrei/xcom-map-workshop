### Read each project once for Project Manager

The [project store](../../tools/viewer/projects.py) now passes newly read documents from the
scan to the current manager listing. The cache keeps metadata and error details without
tracebacks that could retain whole documents. The manager checks each file stamp after reading
and asks for a refresh if the file changed. A listing checks drafts or the
[prefab picture](../../tools/viewer/prefabs.py) once per returned row.

Measured 25 synthetic projects over 15 runs. Cold means a new store, warm means the next
call, and changed means one file was edited before the next call. Times are medians in
milliseconds with no drafts. Counts are JSON reads and draft queries.

| Listing | Before | After | Time before | Time after |
| --- | --- | --- | ---: | ---: |
| Manager, cold | 50 / 75 | 25 / 25 | 7.33 | 3.58 |
| Manager, warm | 25 / 50 | 25 / 25 | 3.97 | 3.84 |
| Manager, changed | 26 / 51 | 25 / 25 | 9.25 | 4.52 |
| Summaries, cold | 25 / 50 | 25 / 25 | 4.35 | 3.47 |
| Summaries, warm | 0 / 25 | 0 / 25 | 1.05 | 1.05 |
| Summaries, changed | 1 / 26 | 1 / 25 | 5.62 | 1.74 |

With drafts for 13 projects the counts matched, and cold manager time went from 8.62 to
3.90 ms. The checks cover local file work only.

Passed 133 viewer tests covering [projects](../../tools/viewer/tests/test_projects.py),
[prefabs](../../tools/viewer/tests/test_prefabs.py), folders, names and the manager.
Agents still use [`mapmaker projects`](../../tools/mapmaking/skill/references/published-projects.md).
The 25 [selection](../../tools/mapmaking/tests/test_fetch_selection.py) and
[transfer](../../tools/mapmaking/tests/test_project_patch.py) tests passed against scratch editors.
